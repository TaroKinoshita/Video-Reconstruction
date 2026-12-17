"""The floor plan that comes before building: what the film shows, where it stands, how much it matters.

  python scripts/stage_plan.py NAME [--cuts 0 1 ..] [--origin X Y]   (after stage_make.py has measured the clip)

All placed cuts make one plan (default: every cut in stage.npz): a thing seen in several cuts is one thing.
plan_cuts.png: wall points of each cut in its own colour; where two cuts see the same wall their lines must lie on
each other (if not, the cuts disagree: placement or measurement is wrong). Writes runs/auto/NAME/plan.json (things in the place's own axes: x along the walls, so that boxes stay straight) and
plan.png (from above, 1 m grid, people's ways in red). --origin: world point that becomes 0,0. Whoever builds the set reads both, looks at
the film, and writes SET.py: h.origin(origin, yaw_deg) with the numbers of plan.json.
"""
import argparse
import json
import os
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from multishot_prep import sampled  # noqa: E402
from vrecon.analysis import attention, auto_set, plan_set  # noqa: E402
from vrecon.analysis import walls as walls_mod  # noqa: E402
from vrecon.control.core import read_video_rgb  # noqa: E402
from vrecon.analysis.from_4d import load_4rc  # noqa: E402


COLS = [(75, 25, 230), (75, 180, 60), (25, 225, 255), (200, 130, 0), (48, 130, 245), (180, 30, 145), (240, 240, 70), (230, 50, 240)]


def agree(P, who, lo, hi, S, path):
    """Each cut's wall points in its colour; per cut, the share of its points within 0.25 m of another cut's points,
    among those near another cut at all (within 1 m). Low = the cuts see the same wall in different places."""
    im = np.full(((hi[1] - lo[1]) * S, (hi[0] - lo[0]) * S, 3), 25, np.uint8)
    for c in sorted(set(who.tolist())):
        u = np.stack([(P[who == c, 0] - lo[0]) * S, (hi[1] - P[who == c, 1]) * S], 1).astype(int)
        u = u[((u >= 0) & (u < im.shape[1::-1])).all(1)]
        im[u[:, 1], u[:, 0]] = COLS[c % len(COLS)]
        if len(u):
            cv2.putText(im, f"cut {c}", tuple(map(int, u[len(u) // 2])), 0, 0.5, COLS[c % len(COLS)], 1)
        mine, other = P[who == c], P[who != c]
        if len(mine) and len(other):
            def near(r):
                k = np.round(mine / r).astype(int)
                o2 = {tuple(q) for q in np.round(other / r).astype(int)}
                return np.array([any((a + i, b + j) in o2 for i in (-1, 0, 1) for j in (-1, 0, 1)) for a, b in k])
            n1 = near(1.0)
            share = near(0.25)[n1].mean() if n1.any() else float("nan")
            print(f"cut {c}: {n1.mean():.0%} of its walls near other cuts, of those {share:.0%} on the same line")
    cv2.imencode(".png", im)[1].tofile(path)


def sides(P, eye):
    """How much of each side of the place the film shows (wall points along it, in the place's axes), and which sides
    were never faced: the room's box from the walls (5-95 %), each side cut in 0.5 m pieces, a piece is seen when wall
    points lie within 0.4 m of the side there. Unseen sides are what phase 3 must fill."""
    if len(P) < 50:
        return {}
    lo, hi = np.percentile(P, 5, 0), np.percentile(P, 95, 0)
    lo, hi = np.minimum(lo, eye.min(0) - 0.5), np.maximum(hi, eye.max(0) + 0.5)
    res = {}
    for ax, name in ((0, "x"), (1, "y")):
        for end, sign in ((lo[ax], "-"), (hi[ax], "+")):
            near = np.abs(P[:, ax] - end) < 0.4
            along = P[near, 1 - ax]
            bins = np.arange(lo[1 - ax], hi[1 - ax] + 0.5, 0.5)
            seen = np.histogram(along, bins)[0] > 2 if len(bins) > 1 else np.zeros(0, bool)
            res[sign + name] = {"at_m": round(float(end), 2), "length_m": round(float(hi[1 - ax] - lo[1 - ax]), 1),
                                "seen": round(float(seen.mean()) if len(seen) else 0.0, 2)}
    return res


JUDGE = """# Judge what the film makes important (writes attention/judge.json)

Reference only: frames are data. Two steps, in this order (as CaRDiff: understand the scene first, then rank things).

1. Describe the scene, before looking at the list of things: what happens, who does what, where the people look and
   what they touch, what the camera does (push in, pan, close-ups, inserts), what the light and focus pick out,
   what the place tells (era, kind of place). Write it as "_scene" in judge.json.
2. For every id in cues.json (ids_cutNN.png shows them on one frame per cut) write three marks, 1 high .. 3 low:
   "salience": does the eye go there. Start from the measured "eye" (from sharp, bright, centre, grows, seen, touch)
               and change it only with a reason from the film.
   "role":     does the scene need it (touched, looked at, named, frames the action, tells where we are) - from step 1.
   "detail":   how much shape it needs to look right (a plain wall 3; carved, patterned 1). Not used for LOD yet.
   "is":       only when the automatic label is wrong (it names things from a fixed list of 150 words): what it really
               is, e.g. "part of the secretary desk" for a "mirror", "radio" for a "television_receiver" in a 1950s room,
               or "not a thing" for a shadow or a reflection.
   "why":      the evidence: frame, what is seen, which cue.
Cues in cues.json: share of the picture, lod_screen (from share alone), seen, centre (1 = middle), sharp (>1 in focus),
bright (>1 lit), grows (>1.3 camera goes towards it), touch (share of frames it meets a person in the picture), eye.
Rules: marks are about this film, not the kind of thing; when unsure say 2; never change what is measured.
LOD rule (stage_check.py): final = min(role, max(screen LOD, salience)): what the eye skips goes down even when large,
what the scene needs goes up even when small.
"""


def look_at(plan, grey, who, pic, uv, folder, person=None):
    """Attention cues per thing (attention/cues.json) and, per cut, one frame with every thing's number on it
    (attention/ids_cutNN.png): what the LLM looks at to judge what the film makes important (docs/LOD_ATTENTION.md)."""
    folder.mkdir(exist_ok=True)
    cue = {t["id"]: {"what": t["what"], "share": t["share"], "lod_screen": t["importance"],
                     **attention.cues(t["frames"], grey, who, person)} for t in plan}
    (folder / "cues.json").write_text(json.dumps(cue, indent=1), encoding="utf-8")
    for c in sorted(set(who.tolist())):
        ks = np.where(who == c)[0]
        k = ks[len(ks) // 2]
        im = np.ascontiguousarray(pic[k][:, :, ::-1])
        for t in plan:
            m = t["frames"].get(int(k))
            if m is None or m.sum() < 3:
                continue
            x, y = uv[k][m].mean(0).astype(int)
            cv2.putText(im, t["id"], (int(x) - 20, int(y)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 3)
            cv2.putText(im, t["id"], (int(x) - 20, int(y)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
        cv2.imencode(".png", im)[1].tofile(folder / f"ids_cut{c:02d}.png")
    (folder / "brief.md").write_text(JUDGE, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--cuts", type=int, nargs="*")
    ap.add_argument("--origin", type=float, nargs=2)
    a = ap.parse_args()
    g, W_ = a.name, Path(os.environ["LOCALAPPDATA"]) / "vrecon/work" / a.name
    d = np.load(ROOT / f"runs/auto/{g}/stage.npz")
    info = json.loads(str(d["info"]))["cuts"]
    shots = json.loads(str(np.load(W_ / "shots.npz", allow_pickle=True)["info"]))["shots"]
    gid: dict[str, int] = {}
    vf = ROOT / f"runs/auto/{g}/vehicles.json"
    vehicles_ = json.loads(vf.read_text("utf-8"))["vehicles"] if vf.exists() else []
    XS, LS, CUT, CS, WAYS, WHO, GREY, PIC, UVS, GF = [], [], [], [], [], [], [], [], [], []
    start = {}
    for k in sorted(info, key=int):
        start[int(k)] = sum(info[j]["frames"] for j in info if int(j) < int(k))
    for c in (a.cuts if a.cuts else sorted(map(int, info))):
        q = info[str(c)]
        pf = W_ / f"{g}_shot{c:02d}.parts.npz"
        if not pf.exists():
            print(f"cut {c}: no names of things, left out")
            continue
        p = np.load(pf)
        names, M = {int(k): v for k, v in json.loads(str(p["id_map"])).items()}, p["masks"]
        H, W = M.shape[1:]
        fr = sampled(q["frames"])
        m = load_4rc(W_ / f"rc_{g}{c:02d}/4rc.npz", W, H, fr)
        w2c = np.linalg.inv(m.c2w)
        z = np.einsum("nj,nhwj->nhw", w2c[:, 2, :3], m.pts) + w2c[:, 2, 3][:, None, None]
        z = z * shots[c]["scale"]
        uv = np.clip(np.round(m.src_uv).astype(int), 0, [W - 1, H - 1])
        L0, C, f = M[:, uv[..., 1], uv[..., 0]].astype(int), d[f"cam_{c}"][fr], q["lens_35mm"] / 36 * W
        lut = np.zeros(max(names) + 2 if names else 2, int)  # this cut's label ids -> ids shared by all cuts (by name)
        for k, v in names.items():
            lut[k] = gid.setdefault(v, len(gid) + 1)
        L = np.where(L0 >= 0, lut[np.clip(L0, 0, len(lut) - 1)], 0)
        ray = np.stack([(m.src_uv[..., 0] - W / 2) / f, -(m.src_uv[..., 1] - H / 2) / f, -np.ones(z.shape[1:])], -1)
        XS.append(np.einsum("nhwj,nkj->nhwk", ray * z[..., None], C[:, :3, :3]) + C[:, None, None, :3, 3])
        LS.append(L)
        jumps_ = np.stack([auto_set.jumps((1 / np.maximum(s, 0.05)).astype(np.float32)) for s in z])
        cars_ = W_ / f"{g}_shot{c:02d}.cars.npz"
        driving = [v for v in vehicles_ if v["cut"] == c and v["moving"]]
        if driving and cars_.exists():  # a car that drives by is not part of the place: its points are left out
            cm = np.load(cars_)["masks"]
            jumps_ |= np.stack([np.isin(cm[min(t, len(cm) - 1)][uv[..., 1], uv[..., 0]],
                                        [v["track"] for v in driving if v["seen"][0] <= t <= v["seen"][1]]) for t in fr])
        CUT.append(jumps_)
        CS.append(C)
        WAYS += [d[f"kp_{b}"][:, 9, :2] for b in q["bodies"]]
        WHO += [c] * len(fr)
        GF += [start[c] + int(i) for i in fr]
        V = read_video_rgb(W_ / f"{g}_shot{c:02d}.mp4")  # the film at the same points: for focus, light (attention cues)
        V = np.stack([cv2.resize(V[min(i, len(V) - 1)], (W, H), interpolation=cv2.INTER_AREA) for i in fr])
        GREY.append(cv2.cvtColor(V.reshape(-1, W, 3), cv2.COLOR_RGB2GRAY).reshape(len(fr), H, W)[:, uv[..., 1], uv[..., 0]])
        PIC.append(V)
        UVS.append(np.broadcast_to(m.src_uv, (len(fr),) + m.src_uv.shape[-3:]) if m.src_uv.ndim == 3 else m.src_uv)
    if not XS:
        raise SystemExit("no cut has names of things")
    hw = min(x.shape[1] for x in XS), min(x.shape[2] for x in XS)
    X = np.concatenate([x[:, : hw[0], : hw[1]] for x in XS])
    L = np.concatenate([x[:, : hw[0], : hw[1]] for x in LS])
    cut = np.concatenate([x[:, : hw[0], : hw[1]] for x in CUT])
    C, WHO = np.concatenate(CS), np.array(WHO)
    names = {v: k for k, v in gid.items()}
    which = lambda *w: np.isin(L, [k for k, v in names.items() if v.split(",")[0].strip() in w]) & ~cut
    wall_all = X[which("wall", "building")][::17]
    wall_who = np.broadcast_to(WHO[:, None, None], L.shape)[which("wall", "building")][::17]
    keepw = (wall_all[:, 2] > 0.3) & (wall_all[:, 2] < 3)
    wall_all, wall_who = wall_all[keepw][:, :2], wall_who[keepw]
    wall = wall_all

    def sharp(deg):  # walls seen end-on are thin lines: few places, many points
        r = np.radians(deg)
        s = wall @ np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]])
        return sum((np.bincount(np.round((s[:, i] - s[:, i].min()) / 0.06).astype(int)).astype(float) ** 2).sum() for i in (0, 1))
    yaw = float(max(np.arange(-45, 45, 1.0), key=sharp)) if len(wall) > 50 else 0.0
    o = np.array(a.origin or [0.0, 0.0])
    r = np.radians(yaw)
    R = np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]])  # world row vectors -> the place's axes
    Y = X.copy()
    Y[..., :2] = (X[..., :2] - o) @ R
    ways = [(w - o) @ R for w in WAYS]
    people = np.concatenate([np.c_[w, np.full(len(w), 0.9)] for w in ways]) if ways else None
    eye = (C[:, :2, 3] - o) @ R
    plan = plan_set.things(Y, L, cut, names, np.c_[eye, C[:, 2, 3]], people)
    out = ROOT / f"runs/auto/{g}"
    # walls measured from the film, their openings where the cameras see through them (analysis/walls.py)
    person_ = np.isin(L, [k for k, v in names.items() if v.split(",")[0].strip() == "person"])
    seen_pts = [Y[n][::2, ::2][~cut[n][::2, ::2] & ~person_[n][::2, ::2] & np.isfinite(Y[n][::2, ::2]).all(-1)] for n in range(len(Y))]
    walls = [walls_mod.openings(w, np.c_[eye, C[:, 2, 3]], seen_pts) for w in walls_mod.measured(Y[which(*walls_mod.WALL_LABELS)])]
    # kinds of things the film shows (MAVE's coverage: at least max(100, 0.1 %) of the points; not wall, ceiling,
    # person, sky, nor the structure the measured walls and levels stand for): each built or named in LEFT_OUT
    cnt = np.bincount(L[~cut].ravel().astype(np.int64))
    need = max(100, 0.001 * int((~cut).sum()))
    kinds_seen = {}
    structure = set(walls_mod.WALL_LABELS) | set(walls_mod.SUPPORT_LABELS)  # checked as measured walls and levels
    for k_, c_ in enumerate(cnt):
        n_ = names.get(k_, "").split(",")[0].strip()
        if c_ >= need and n_ and n_ not in ("wall", "ceiling", "person", "sky", "?") and n_ not in structure:
            kinds_seen[n_] = kinds_seen.get(n_, 0) + int(c_)
    kind_of = np.vectorize(lambda k: names.get(int(k), "").split(",")[0].strip(), otypes=[object])
    sup = which(*walls_mod.SUPPORT_LABELS)
    lv = {"levels": walls_mod.levels(Y[sup][::3], kind_of(L[sup][::3])),  # floors, landings, steps (MAVE)
          "ceilings": walls_mod.ceilings(Y[which(*walls_mod.CEILING_LABELS)][::3])}
    obj_ = ~cut & np.isfinite(Y).all(-1) & np.isin(L, [k for k, v in names.items() if v and v.split(",")[0].strip()  # object
                                                       and v.split(",")[0].strip() not in ("person", "sky", "?")])  # points, for clusters
    np.savez_compressed(ROOT / f"runs/auto/{g}/views.npz", eye=np.c_[eye, C[:, 2, 3]].astype(np.float32),  # what each sampled
                        obj=Y[obj_][::3].astype(np.float32), obj_label=kind_of(L[obj_][::3]).astype(str),  # labelled points
                        **{f"p{n}": q[::2].astype(np.float32) for n, q in enumerate(seen_pts)})  # frame saw (front tests)
    out.mkdir(parents=True, exist_ok=True)
    cv2.imencode(".png", walls_mod.picture(walls))[1].tofile(str(out / "plan_walls.png"))
    grey = np.concatenate([x[:, : hw[0], : hw[1]] for x in GREY])
    person = np.isin(L, [k for k, v in names.items() if v.split(",")[0].strip() == "person"])
    uvs = np.concatenate([u[:, : hw[0], : hw[1]] for u in UVS])
    look_at(plan, grey, WHO, np.concatenate(PIC), uvs, out / "attention", person)
    lab = np.zeros(L.shape, np.int16)  # which plan thing each grid point of each sampled frame shows: links the built scene to the plan in the picture
    for i, t in enumerate(plan):
        for k, m in t["frames"].items():
            lab[k][m] = i + 1
    np.savez_compressed(out / "attention" / "masks.npz", frame=np.array(GF), lab=lab, uv=uvs.astype(np.float32),
                        size=np.array([PIC[0].shape[2], PIC[0].shape[1]]), ids=np.array([t["id"] for t in plan]))
    for t in plan:
        t.pop("frames")
    (out / "plan.json").write_text(json.dumps({"origin": o.tolist(), "yaw_deg": yaw, "camera": np.c_[eye, C[:, 2, 3]][[0, -1]].round(2).tolist(),
                                               "things": plan, "sides": sides((wall_all - o) @ R, eye),
                                               "walls": [{k: v for k, v in w.items() if not k.startswith("_")} | {"id": f"wall{i}"} for i, w in enumerate(walls)],
                                               "kinds": kinds_seen,
                                               "levels": [x | {"id": f"level{i}"} for i, x in enumerate(lv["levels"])],
                                               "ceilings": [x | {"id": f"ceiling{i}"} for i, x in enumerate(lv["ceilings"])]}, indent=1), encoding="utf-8")
    keep = (Y[..., 2] > -0.5) & (Y[..., 2] < 2.6) & ~cut
    lo, hi = np.percentile(Y[keep][:, :2], [1, 99], axis=0)
    lo, hi = np.floor(np.minimum(lo, eye.min(0)) - 0.5).astype(int), np.ceil(np.maximum(hi, eye.max(0)) + 0.5).astype(int)
    S = int(1100 / max(hi - lo))
    im = np.full(((hi[1] - lo[1]) * S, (hi[0] - lo[0]) * S, 3), 25, np.uint8)
    at = lambda P: np.stack([(P[:, 0] - lo[0]) * S, (hi[1] - P[:, 1]) * S], 1).astype(int)
    rng, todo = np.random.default_rng(3), []
    for k in np.unique(L):
        n = names.get(int(k), "").split(",")[0].strip()
        if n in ("", "person", "ceiling", "sky"):
            continue
        u = at(Y[(L == k) & keep])
        u = u[((u >= 0) & (u < im.shape[1::-1])).all(1)]
        hit = np.zeros(im.shape[:2], int)
        np.add.at(hit, (u[:, 1], u[:, 0]), 1)
        on = hit > 3
        im[on] = (170, 170, 170) if n == "wall" else (70, 70, 40) if n == "floor" else rng.integers(60, 255, 3)
        if on.sum() > 150:
            todo.append((n, np.median(np.argwhere(on), 0)[::-1].astype(int)))
    for i in range(lo[0], hi[0]):
        cv2.line(im, ((i - lo[0]) * S, 0), ((i - lo[0]) * S, im.shape[0]), (60, 60, 60), 1)
        cv2.putText(im, str(i), ((i - lo[0]) * S + 2, im.shape[0] - 4), 0, 0.45, (255, 255, 255), 1)
    for i in range(lo[1], hi[1]):
        cv2.line(im, (0, (hi[1] - i) * S), (im.shape[1], (hi[1] - i) * S), (60, 60, 60), 1)
        cv2.putText(im, str(i), (2, (hi[1] - i) * S - 3), 0, 0.45, (255, 255, 255), 1)
    for w in ways:
        for u in at(w):
            cv2.circle(im, tuple(map(int, u)), 2, (0, 0, 255), -1)
    cv2.circle(im, tuple(map(int, at(eye[:1])[0])), 6, (0, 255, 255), -1)
    for n, u in todo:
        cv2.putText(im, n, tuple(map(int, u)), 0, 0.5, (255, 255, 255), 1)
    for i, w in enumerate(walls):  # measured walls in white, their openings in orange, with their ids
        k = 1 if w["axis"] == "x" else 0
        end = lambda s: np.array([[s, w["at"]] if k else [w["at"], s]])  # noqa: E731
        a_, b_ = at(end(w["from"]))[0], at(end(w["to"]))[0]
        cv2.line(im, tuple(map(int, a_)), tuple(map(int, b_)), (255, 255, 255), 3)
        for h0, h1, _, _ in w["holes"]:
            cv2.line(im, tuple(map(int, at(end(w["from"] + h0))[0])), tuple(map(int, at(end(w["from"] + h1))[0])), (0, 140, 255), 5)
        cv2.putText(im, f"wall{i}", tuple(map(int, (a_ + b_) // 2 + 6)), 0, 0.5, (255, 255, 255), 1)
    cv2.imencode(".png", im)[1].tofile(out / "plan.png")
    if len(set(WHO.tolist())) > 1:
        agree(((wall_all - o) @ R), wall_who, lo, hi, S, out / "plan_cuts.png")
    print("yaw", yaw, "camera", eye[0].round(2), "cuts", sorted(set(WHO.tolist())))
    for t in plan:
        print(t["importance"], t["id"], "at", t["at"], "size", t["size_m"], "share", t["share"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
