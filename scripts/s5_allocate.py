"""S5: spend detail where simplifying hurts most. Same budget, greedy-by-measured-gain vs uniform vs by-screen-size.

  python scripts/s5_allocate.py RUN_DIR SHOT_PREFIX OUT_DIR [--exclude EXCL.masks.npz] [--seed 0]

Scene = static points of every frame of a joint 4RC run (people and EXCLUDE left out), split into parts:
  objects  SAM 3 labels ({prefix}NN.objects.npz), one part per name across cuts (door, railing, gun, ...)
  planes   dominant planes of the rest (RANSAC, scripts/s4_fill_test.py)
  chunks   what is left, k-means into 8 pieces
Points (and cells, by their centre) the film sees through in 2+ choose frames are dropped (free-space carving).
Each part has three versions, as point sets (the renderer z-buffers points):
  box     oriented bounding box (PCA axes, 2-98 % extent), cost 1
  coarse  occupied cells in the part's own axes at 1/6 of its longest side, never thicker than the part, cost 4
  fine    occupied voxels at 1/24, cost 16
Rendered exactly (ray / box intersection, every 5th pixel), not as points.
Error of a scene = mean over frames of: share of static pixels whose depth is off by > 15 % (missing counts as off).
Frames are split: even frames choose (greedy), odd frames judge (held out), so the choice cannot fit the judge.
Allocations at the same total cost (= every part coarse):
  uniform  every part coarse
  size     upgrade parts in order of how many pixels they cover (the "screen size" rule), downgrade the smallest
  greedy   start all box; repeatedly take the upgrade with the largest error drop per added cost on choose frames
  greedy_contact  the same, on picture error + contact error (static pixels around the lower quarter of each person:
           where feet and hands meet the set), the "action" axis of DESIGN_MULTICUT 3
Writes result.json and sheet.jpg (film | observed | uniform | greedy, one held-out frame per cut).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from s4_fill_test import cam, ransac_planes, static  # noqa: E402

RSTEP = 5

COST = {"box": 1, "coarse": 4, "fine": 16}
LEVELS = ["box", "coarse", "fine"]


def box_of(P):
    c = np.median(P, 0)
    _, _, Vt = np.linalg.svd(P - c, full_matrices=False)
    a = (P - c) @ Vt.T
    lo, hi = np.percentile(a, 2, 0), np.percentile(a, 98, 0)
    return {"c": c + ((lo + hi) / 2) @ Vt, "R": Vt, "half": np.maximum((hi - lo) / 2, 1e-3)[None], "c0": None} | {"c": c + ((lo + hi) / 2) @ Vt}


def voxels_of(P, div):
    """Occupied cells in the part's own axes (PCA). Cell size along each axis = longest extent / div, but never
    thicker than the part along that axis, so a floor stays as thin as the floor."""
    c = np.median(P, 0)
    _, _, Vt = np.linalg.svd(P - c, full_matrices=False)
    A = (P - c) @ Vt.T
    lo, hi = np.percentile(A, 2, 0), np.percentile(A, 98, 0)
    ext = hi - lo
    size = np.maximum(np.minimum(ext, ext.max() / div), 1e-3)
    A = A[np.all((A >= lo) & (A <= hi), 1)]
    keys, cnt = np.unique(np.floor((A - lo) / size).astype(np.int64), axis=0, return_counts=True)
    keys = keys[cnt >= 2] if (cnt >= 2).sum() > 10 else keys
    return {"centers": lo + (keys + 0.5) * size, "half": size / 2, "c": c, "R": Vt}


def rays(w2c, K, w, h):
    hh, ww = h // RSTEP, w // RSTEP
    v, u = np.mgrid[0:hh, 0:ww]
    r = np.stack([((u + 0.5) * RSTEP - K[0, 2]) / K[0, 0], ((v + 0.5) * RSTEP - K[1, 2]) / K[1, 1],
                  np.ones_like(u, float)], -1).reshape(-1, 3)
    R, t = w2c[:3, :3], w2c[:3, 3]
    return -R.T @ t, r @ R, (hh, ww)  # origin, world dirs with camera z = 1 (so t is view depth)


def hit_boxes(o, d, lo, hi):
    """Nearest entry depth of rays (o, d [N,3]) into axis-aligned boxes lo/hi [M,3]; inf if none. Boxes that
    contain the camera are skipped (same rule as the agent's camera_inside check)."""
    best = np.full(len(d), np.inf)
    inv = 1.0 / np.where(np.abs(d) < 1e-12, 1e-12, d)
    for s in range(0, len(lo), 256):
        L, H = lo[s:s + 256], hi[s:s + 256]
        inside = np.all((L < o) & (o < H), -1)  # a cell around the camera would blank the view: not drawn
        L, H = L[~inside], H[~inside]
        if len(L) == 0:
            continue
        t1 = (L[None] - o) * inv[:, None]
        t2 = (H[None] - o) * inv[:, None]
        tn = np.minimum(t1, t2).max(-1)
        tf = np.maximum(t1, t2).min(-1)
        ok = (tf >= tn) & (tn > 0.05)
        best = np.minimum(best, np.where(ok, tn, np.inf).min(1))
    return best


def render(ver, cams, w, h):
    outs = []
    for w2c, K in cams:
        o, d, shp = rays(w2c, K, w, h)
        ob, db = (o - ver["c"]) @ ver["R"].T, d @ ver["R"].T  # rays into the part's own axes
        if "centers" in ver:
            C = ver["centers"]
            outs.append(hit_boxes(ob, db, C - ver["half"], C + ver["half"]).reshape(shp))
        else:
            outs.append(hit_boxes(ob, db, -ver["half"], ver["half"]).reshape(shp))
    return np.stack(outs)


def kmeans(P, k, rng, it=15):
    C = P[rng.choice(len(P), k, replace=False)]
    for _ in range(it):
        lab = np.argmin(((P[:, None] - C[None]) ** 2).sum(-1), 1)
        C = np.stack([P[lab == j].mean(0) if (lab == j).any() else C[j] for j in range(k)])
    return lab


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("prefix")
    ap.add_argument("out")
    ap.add_argument("--exclude")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--diag", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    run = Path(a.run)
    z = np.load(run / "4rc.npz")
    fr = json.loads((run / "frames.json").read_text(encoding="utf-8"))
    excl = np.load(a.exclude)["masks"] if a.exclude else None
    h, w = z["pred_0_pts"].shape[1:3]
    rng = np.random.default_rng(a.seed)

    # points with an object name (or "")
    P_all, name_all, obs, valid, contact = [], [], [], [], []
    for i, (c, t) in enumerate(fr):
        st = static(fr, a.prefix, excl, i, w, h)
        P = z[f"pred_{i}_pts"][0].astype(np.float64)
        nm = np.full((h, w), "", dtype=object)
        try:
            ob = np.load(f"{a.prefix}{c:02d}.objects.npz")
            ids = json.loads(str(ob["id_map"]))
            m = cv2.resize(ob["masks"][min(t, len(ob["masks"]) - 1)].astype(np.uint16), (w, h),
                           interpolation=cv2.INTER_NEAREST)
            for lab, n in ids.items():
                nm[m == int(lab)] = n
        except FileNotFoundError:
            pass
        sel = st.copy()
        sel[::2, :] = False
        sel[:, ::2] = False
        P_all.append(P[sel])
        name_all.append(nm[sel])
        w2c, _ = cam(z, i)
        cc = P @ w2c[:3, :3].T + w2c[:3, 3]
        obs.append(cv2.resize(cc[..., 2].astype(np.float32), (w // RSTEP, h // RSTEP), interpolation=cv2.INTER_NEAREST))
        valid.append(cv2.resize(st.astype(np.uint8), (w // RSTEP, h // RSTEP), interpolation=cv2.INTER_NEAREST)
                     .astype(bool) & (obs[-1] > 0))
        # contact pixels: the static surface right around the lower quarter of each person (feet, hands on things)
        pm = np.load(f"{a.prefix}{c:02d}.masks.npz")["masks"]
        pm = cv2.resize(pm[min(t, len(pm) - 1)].astype(np.uint16), (w // RSTEP, h // RSTEP),
                        interpolation=cv2.INTER_NEAREST)
        cm = np.zeros(pm.shape, bool)
        for lab in [x for x in np.unique(pm) if x]:
            mk = (pm == lab).astype(np.uint8)
            ys = np.nonzero(mk)[0]
            ring = (cv2.dilate(mk, np.ones((7, 7), np.uint8)) > 0) & (mk == 0)
            ring[: int(ys.max() - 0.25 * (ys.max() - ys.min()))] = False
            cm |= ring
        contact.append(cm & valid[-1])
    P_all, name_all = np.concatenate(P_all), np.concatenate(name_all)

    parts = {}
    for n in sorted(set(name_all) - {""}):
        if (name_all == n).sum() > 300:
            parts[n] = P_all[name_all == n]
    rest = P_all[name_all == ""]
    rest = rest[rng.permutation(len(rest))[:200000]]
    scale = np.median(np.linalg.norm(rest - np.median(rest, 0), axis=1))
    for k, p in enumerate(ransac_planes(rest, rng)):
        inl = np.abs(rest @ p["n"] + p["d"]) < 0.02 * scale
        parts[f"plane{k}"] = rest[inl]
        rest = rest[~inl]
    lab = kmeans(rest[::4], 8, rng)
    C = np.stack([rest[::4][lab == j].mean(0) for j in range(8)])
    lab = np.argmin(((rest[:, None] - C[None]) ** 2).sum(-1), 1)
    for j in range(8):
        if (lab == j).sum() > 300:
            parts[f"chunk{j}"] = rest[lab == j]
    # free-space carving (choose frames only, so the judge frames stay unseen): a point the film sees through
    # (clearly in front of the observed surface) in 2+ frames is noise (smoke, a floating 4RC point)
    O, V = np.stack(obs), np.stack(valid)
    cams0 = [cam(z, i) for i in range(len(fr))]
    cfr = [i for i in range(len(fr)) if i % 2 == 0]

    def seen_through(P):
        through = np.zeros(len(P), int)
        for i in cfr:
            w2c, K = cams0[i]
            cc = P @ w2c[:3, :3].T + w2c[:3, 3]
            with np.errstate(all="ignore"):
                u = np.floor((K[0, 0] * cc[:, 0] / cc[:, 2] + K[0, 2]) / RSTEP).astype(int)
                v = np.floor((K[1, 1] * cc[:, 1] / cc[:, 2] + K[1, 2]) / RSTEP).astype(int)
            ok = (cc[:, 2] > 0.05) & (u >= 0) & (u < O.shape[2]) & (v >= 0) & (v < O.shape[1])
            k = np.flatnonzero(ok)
            seen = V[i][v[k], u[k]]
            through[k[seen & (cc[k, 2] < 0.85 * O[i][v[k], u[k]])]] += 1
        return through >= 2

    for n in list(parts):
        P = parts[n]
        parts[n] = P[~seen_through(P)]
        print("carve", n, len(P), "->", len(parts[n]), flush=True)
        if len(parts[n]) < 300:
            del parts[n]
    names = list(parts)
    vers = {n: {"box": box_of(parts[n]), "coarse": voxels_of(parts[n], 6), "fine": voxels_of(parts[n], 24)}
            for n in names}
    for n in names:  # the same carving for the cells: a cell the film sees through is not part of the version
        for L in ("coarse", "fine"):
            vv = vers[n][L]
            X = vv["centers"] @ vv["R"] + vv["c"]
            keep = ~seen_through(X)
            if keep.sum() >= 1:
                vv["centers"] = vv["centers"][keep]
    print("parts", {n: len(parts[n]) for n in names}, flush=True)

    # per frame, per part, per level depth maps (z-buffer = min over parts)
    cams = [cam(z, i) for i in range(len(fr))]
    D = {}
    for n in names:
        for L in LEVELS:
            D[(n, L)] = render(vers[n][L], cams, w, h)
        print("rendered", n, flush=True)
    obs, valid, contact = np.stack(obs), np.stack(valid), np.stack(contact)
    for n in names:  # how much of the picture each version puts clearly in front of what the film shows
        res_front = {L: round(float(np.mean((D[(n, L)] < 0.85 * obs) & valid)), 3) for L in LEVELS}
        print("front", n, res_front, flush=True)
    choose = np.arange(len(fr)) % 2 == 0
    judge = ~choose

    def err(alloc, frames, mask=None):
        d = np.min(np.stack([D[(n, alloc[n])] for n in names]), 0)[frames]
        o, v = obs[frames], (valid if mask is None else mask)[frames]
        bad = ~np.isfinite(d) | (np.abs(d - o) > 0.15 * o)
        ks = [k for k in range(len(o)) if v[k].sum() > 0]
        return float(np.mean([(bad[k] & v[k]).sum() / v[k].sum() for k in ks])) if ks else 0.0

    def err_both(alloc, frames):  # picture + contact (what people touch counts as much as the whole picture)
        return err(alloc, frames) + err(alloc, frames, contact)

    budget = COST["coarse"] * len(names)
    uniform = {n: "coarse" for n in names}
    # screen size rule: pixels each part covers (coarse version, nearest surface), largest get fine
    dc = np.stack([D[(n, "coarse")] for n in names])
    win = np.argmin(np.where(np.isfinite(dc), dc, np.inf), 0)
    cover = {n: int(((win == k) & np.isfinite(dc.min(0)) & valid).sum()) for k, n in enumerate(names)}
    size = {n: "box" for n in names}
    spent = len(names)
    for n in sorted(names, key=lambda n: -cover[n]):
        for L in ("coarse", "fine"):
            add = COST[L] - COST[size[n]]
            if spent + add <= budget:
                size[n], spent = L, spent + add
    def run_greedy(f):
        al = {n: "box" for n in names}
        spent = len(names)
        cur = f(al, choose)
        while True:
            best = None
            for n in names:
                for L in LEVELS[LEVELS.index(al[n]) + 1:]:
                    add = COST[L] - COST[al[n]]
                    if spent + add > budget:
                        continue
                    e = f({**al, n: L}, choose)
                    if best is None or (cur - e) / add > best[0]:
                        best = ((cur - e) / add, n, L, e, add)
            if best is None or best[0] <= 0:
                return al
            _, n, L, cur, add = best
            al[n], spent = L, spent + add

    greedy = run_greedy(err)
    greedy_contact = run_greedy(err_both)
    res = {"parts": {n: {"points": len(parts[n]), "pixels": cover[n]} for n in names}, "budget": budget}
    for tag, al in (("all_box", {n: "box" for n in names}), ("uniform", uniform), ("size", size),
                    ("greedy", greedy), ("greedy_contact", greedy_contact), ("all_fine", {n: "fine" for n in names})):
        res[tag] = {"cost": sum(COST[v] for v in al.values()), "err_choose": round(err(al, choose), 4),
                    "err_judge": round(err(al, judge), 4), "contact_judge": round(err(al, judge, contact), 4),
                    "levels": al}
        print(tag, res[tag]["cost"], res[tag]["err_judge"], res[tag]["contact_judge"], flush=True)
    (out / "result.json").write_text(json.dumps(res, indent=1), encoding="utf-8")

    # sheet: one held-out frame per cut
    from vrecon.control.core import read_video_rgb
    rows = []
    for c in sorted({c for c, _ in fr}):
        ks = [k for k, (cc, _) in enumerate(fr) if cc == c and judge[k]]
        if not ks:
            continue
        k = ks[len(ks) // 2]
        v = read_video_rgb(f"{a.prefix}{c:02d}.mp4")
        hh, ww = obs.shape[1:]
        film = cv2.resize(v[min(fr[k][1], len(v) - 1)], (ww, hh))
        lo, hi = np.percentile(obs[k][valid[k]], [2, 98])

        def col(d):
            ok = np.isfinite(d) & (d > 0)
            x = np.clip((np.log(np.where(ok, d, hi)) - np.log(lo)) / (np.log(hi) - np.log(lo) + 1e-9), 0, 1)
            im = cv2.applyColorMap((255 * (1 - x)).astype(np.uint8), cv2.COLORMAP_TURBO)[..., ::-1].copy()
            im[~ok] = 0
            return im
        ren = [np.min(np.stack([D[(n, al[n])][k] for n in names]), 0) for al in (uniform, greedy)]
        rows.append(np.concatenate([film, col(np.where(valid[k], obs[k], np.nan))] + [col(r) for r in ren], 1))
    sheet = np.concatenate([cv2.resize(r, (rows[0].shape[1], rows[0].shape[0])) for r in rows], 0)
    _, buf = cv2.imencode(".jpg", cv2.cvtColor(sheet, cv2.COLOR_RGB2BGR))
    (out / "sheet.jpg").write_bytes(buf.tobytes())
    return 0


if __name__ == "__main__":
    sys.exit(main())
