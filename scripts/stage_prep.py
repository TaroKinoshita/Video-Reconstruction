"""Measured stage for a set built freely by an LLM: every placed cut's cameras, bodies and film points in ONE world.

  python scripts/stage_prep.py SHOTS.npz PLACE.json BODY_DIR_PREFIX VIDEO_PREFIX OUT.npz

SHOTS.npz   (scripts/stage_shots.py) per-cut cameras (Blender axes, metres, floor at z = 0): s{c}_cam [N,4,4], s{c}_pts, s{c}_col, info.shots
PLACE.json  {"cuts": {"0": {"yaw_deg": .., "xy": [..], "why": "..", "people": {"obs_0": "neo"},
            "scale": 1.1 (by shared columns), "continues": 6,
            "airborne": true, "touching": true, "slow": 4}}, "people": {...}}: where each cut's own world sits in the
            common one (turn about z, then shift). Measured or assumed, "why" says which.
VIDEO_PREFIX + "00.mp4", "00.masks.npz" ...: the film and its people masks; cameras and people are then held to the picture
            frame by frame (analysis/film_lock.py). "x": do without.
BODY_DIR_PREFIX + "00" ...: gpu/body/run_sam3dbody.py output (OpenGL camera axes).
Bodies are scaled about the camera so that the lowest point rests on the floor (the picture does not change), with
the scale smoothed over time; frames whose feet are outside the picture take their neighbours' scale.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vrecon.analysis import campath, contact, film_lock, garment, skirt_fit, tailor  # noqa: E402
from vrecon.control.core import read_video_rgb  # noqa: E402
from vrecon.analysis.steady import carry_on, smooth_parts, steady  # noqa: E402
from vrecon.analysis.body_check import boxes as mask_boxes, wrong_bodies  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BLENDER = os.environ.get("VRECON_BLENDER", r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe")


def read_ply(p: Path):
    b = p.read_bytes()
    i = b.index(b"end_header\n") + 11
    head = b[:i].decode()
    nv, nf = (int(re.search(rf"element {k} (\d+)", head)[1]) for k in ("vertex", "face"))
    v = np.frombuffer(b, np.dtype([("p", "<f4", 3), ("c", "u1", 4)]), nv, i)["p"]
    f = np.frombuffer(b, np.dtype([("n", "u1"), ("i", "<i4", 3)]), nf, i + nv * 16)["i"]
    return v.astype(np.float64), f


def place(p: dict) -> np.ndarray:
    a = np.radians(p.get("yaw_deg", 0.0))
    M = np.eye(4)
    M[:2, :2] = [[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]
    M[:2, 3] = p.get("xy", [0, 0])
    M[2, 3] = p.get("z", 0.0)
    return M


def cloth(V, F, G, GF, ts, pin, slow=1.0) -> np.ndarray:
    """Cloth simulation in Blender (cached by its inputs)."""
    h = hashlib.sha256(b"".join(np.ascontiguousarray(x).tobytes() for x in (V.astype(np.float32), G, GF, ts))
                       + (ROOT / "src/vrecon/scene/cloth_sim.py").read_bytes() + str(slow).encode()).hexdigest()[:16]
    cache = Path(tempfile.gettempdir()) / f"vrecon_cloth_{h}.npz"
    if not cache.exists():
        src = cache.with_suffix(".in.npz")
        np.savez(src, body_v=V.astype(np.float32), body_f=F, cloth_v=G, cloth_f=GF, t=ts, pin=pin, slow=slow)
        r = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", str(ROOT / "src/vrecon/scene/cloth_sim.py"), "--",
                            str(src), str(cache)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        src.unlink()
        if not cache.exists():
            raise RuntimeError((r.stdout + r.stderr)[-1500:])
    return np.load(cache)["v"]


class Film:
    """A cut's pictures (grey) and people masks; None where there are none."""

    def __init__(self, prefix: str, c: int, frames: int):
        v, m = Path(f"{prefix}{c:02d}.mp4"), Path(f"{prefix}{c:02d}.masks.npz")
        self.ok = v.exists() and m.exists()
        if not self.ok:
            return
        rgb = read_video_rgb(v)[:frames]
        self.ok = len(rgb) == frames
        self.grey = [(0.3 * x[..., 0] + 0.59 * x[..., 1] + 0.11 * x[..., 2]).astype(np.uint8) for x in rgb]
        self.H, self.W = self.grey[0].shape
        z = np.load(m)
        self.masks, self.ids = z["masks"], {v: int(k) for k, v in json.loads(str(z["id_map"])).items()}
        self.ok &= self.masks.shape[1:] == (self.H, self.W) and len(self.masks) >= frames

    def sight(self, label: str, ts, trunk, C, lens35: float):
        """Directions (world) in which the film shows this person's hips at the samples."""
        n = self.ids.get(label, -1)
        uv = film_lock.follow(self.grey, lambda t: self.masks[t] == n, ts, trunk)
        f = lens35 / 36 * self.W
        d = np.c_[(uv[:, 0] - self.W / 2) / f, -(uv[:, 1] - self.H / 2) / f, -np.ones(len(uv))]
        d = np.einsum("nj,nkj->nk", d, C[ts, :3, :3])
        return d / np.linalg.norm(d, axis=1, keepdims=True)


GONE = 6  # frames without a person's mask, inside the span the film shows them, from which their body is hidden (MAVE)
ADULT = (1.45, 2.0)  # outside it MAVE's report asks (a child, or the surface they stand on)
TALL = (0.8, 2.2)  # a person's height (children allowed, MAVE): outside it the floor put them at a wrong distance
PULL = 0.25  # moving a body more than this share of its distance to reach the floor is flagged


def body(folder: str, label: str, C, lens35: float, aspect: float, p: dict):
    """One person's samples in a cut: times, scale about the camera per sample, (vertices - camera, camera, faces),
    keypoints - camera. Feet on the floor unless place.json says "airborne"."""
    ts, Vs, ks, Ks, seen, trunk, necks = [], [], [], [], [], [], []
    for f in sorted(Path(folder).glob(f"f*_{label}_0.ply")):
        t = int(f.name[1:5])
        v, F = read_ply(f)
        R, T = C[t, :3, :3], C[t, :3, 3]
        d = v @ R.T
        kp = json.loads((f.parent / (f.name[:-6] + ".json")).read_text("utf-8"))["metadata"]["people"][0]
        Ks.append(np.array(kp["keypoints_3d"]) * [1, -1, -1] @ R.T)
        trunk.append(np.array(kp["keypoints_2d"])[[5, 6, 9, 10]])
        necks.append(np.array(kp["keypoints_2d"])[69][:2] if len(kp["keypoints_2d"]) > 69 else np.full(2, np.nan))
        q2, b = np.array(kp["keypoints_2d"])[:15], np.array(kp["bbox"]).ravel()  # how much of the body the mask's box covers
        lo, hi = q2.min(0), q2.max(0)
        seen.append(float(np.prod(np.clip(np.minimum(hi, b[2:]) - np.maximum(lo, b[:2]), 0, None) / np.maximum(hi - lo, 1))))
        low = np.percentile(d[:, 2], 0.5)
        lens = lens35 / 36
        q = v[v[:, 1] < np.percentile(v[:, 1], 3)]  # lowest in the picture: are the feet inside the frame?
        inside = (np.abs(lens * q[:, 1] / q[:, 2]) < 0.5 * aspect).mean() > 0.5
        k = -T[2] / low if low < -0.05 and inside and not p.get("airborne") else np.nan
        if np.isfinite(k) and -low < 0.08 * np.linalg.norm(np.median(d, 0)[:2]):
            k = float(np.clip(k, 0.9, 1.1))  # seen flat from afar, the floor says little about distance: the body's own size
        ts.append(t)
        Vs.append((d, T, F))
        ks.append(k if 0.5 < k < 2.0 else np.nan)
    if not ts:
        return None
    k = np.array(ks)
    ok = np.isfinite(k)
    if ok.mean() < 0.5 and not p.get("airborne"):  # feet mostly below the picture: the estimated legs still reach the floor
        low = np.array([np.percentile(d[:, 2], 0.5) for d, _, _ in Vs])
        need = np.array([-T[2] for _, T, _ in Vs]) / np.minimum(low, -0.05)
        near = np.array([np.linalg.norm(np.median(d, 0)[:2]) for d, _, _ in Vs])
        if np.median(-low / near) > 0.12 and 0.5 < np.median(need) < 2:
            k = np.clip(need, 0.9 * np.median(need), 1.1 * np.median(need))
            ok[:] = True
    if ok.any():
        med = np.median(k[ok])
        k = np.interp(ts, np.array(ts)[ok], np.clip(k[ok], 0.8 * med, 1.25 * med))
        k = np.array([np.median(k[max(0, i - 3):i + 4]) for i in range(len(k))])
    else:
        k = np.full(len(ts), p.get("scale", 1.0))
    seen = np.array(seen)
    return ts, k, Vs, Ks, np.clip(seen / max(np.percentile(seen, 75), 0.05), 0, 1), np.array(trunk), np.array(necks)


def meet(a, b) -> np.ndarray:
    """Factor per sample of b so that the wrists of two people holding each other are equally far from the camera."""
    ta, ka, _, Ka = a
    tb, kb, _, Kb = b
    out = []
    for t, k, q in zip(tb, kb, Kb):
        i = int(np.argmin(np.abs(np.array(ta) - t)))
        pairs = [(ka[i] * Ka[i][m], k * q[n]) for m in (41, 62) for n in (41, 62)]
        x, y = min(pairs, key=lambda w: np.linalg.norm(w[0] / np.linalg.norm(w[0]) - w[1] / np.linalg.norm(w[1])))
        out.append(np.linalg.norm(x) / np.linalg.norm(y))
    out = np.array(out)
    return np.array([np.median(out[max(0, i - 2):i + 3]) for i in range(len(out))])


def planted(C, V, K, ts):
    """The feet stay where they are: the rest is camera drift (slow) and depth noise (fast). C, V, K, largest shift."""
    cam = C[ts, :3, 3].copy()
    feet = (K[:, 13] + K[:, 14]) / 2
    anchor = np.median(feet[:max(3, len(feet) // 8)], 0)
    off = np.zeros_like(feet)
    off[:, :2] = anchor[:2] - feet[:, :2]
    g = np.exp(-0.5 * (np.arange(-12, 13) / 4.0) ** 2)
    pad = np.pad(off, ((12, 12), (0, 0)), mode="edge")
    off = np.stack([np.convolve(pad[:, i], g / g.sum(), "valid") for i in range(3)], 1)
    full = np.stack([np.interp(np.arange(len(C)), ts, off[:, i]) for i in range(3)], 1)
    C = C.copy()
    C[:, :3, 3] += full
    cam, V, K = cam + off, V + off[:, None], K + off[:, None]
    d_ = (K[:, 13] + K[:, 14]) / 2 - cam
    s_ = ((anchor - cam)[:, :2] * d_[:, :2]).sum(1) / (d_[:, :2] ** 2).sum(1)
    s_ = np.clip(s_, 0.75, 1.3)[:, None, None]
    V, K = cam[:, None] + s_ * (V - cam[:, None]), cam[:, None] + s_ * (K - cam[:, None])
    lift = np.percentile(V[:, :, 2], 0.3, axis=1)  # and they stay on the floor
    V[:, :, 2] -= lift[:, None]
    K[:, :, 2] -= lift[:, None]
    return C, V, K, round(float(np.abs(full).max()), 2)


def main() -> int:
    shots, pl, bodies, out = np.load(sys.argv[1], allow_pickle=True), json.loads(Path(sys.argv[2]).read_text("utf-8")), \
        sys.argv[3], Path(sys.argv[5])
    info = json.loads(str(shots["info"]))["shots"]
    size = [int(shots["W"]), int(shots["H"])] if "W" in shots.files else [1280, 534]
    fps = float(shots["fps"]) if "fps" in shots.files else 24.0
    hold = {}
    data, meta = {}, {"cuts": {}, "people": pl["people"], "size": size, "fps": fps}
    for key, p in pl["cuts"].items():
        c = int(key)
        s = p.get("scale", 1.0)
        C0 = campath.smooth(shots[f"s{c}_cam"])
        film = Film(sys.argv[4], c, len(C0))
        miss = None
        if film.ok and film.W:
            f_ = info[c]["lens_35mm"] / 36 * film.W
            tr = film_lock.background(film.grey, lambda t: film.masks[t] > 0)
            C0, *miss = film_lock.lock_camera(C0, f_, (film.W, film.H), tr)
            miss = [round(x * 1280 / film.W, 2) if x is not None else None for x in miss]
        C0[:, :3, 3] *= s
        if "continues" in p:  # the same take goes on: first camera = the other cut's last one, level and turned only
            E = data[f"cam_{p['continues']}"][-1]
            a, b = -E[:2, 2], -C0[0, :2, 2]
            P = place({"yaw_deg": np.degrees(np.arctan2(a[1], a[0]) - np.arctan2(b[1], b[0]))})
            P[:2, 3] = (E[:3, 3] - P[:3, :3] @ C0[0, :3, 3])[:2]  # the height stays with this cut's own floor
        else:
            P = place(p)
        C = P @ C0
        data[f"cam_{c}"] = C
        data[f"pts_{c}"] = (s * shots[f"s{c}_pts"] @ P[:3, :3].T + P[:3, 3]).astype(np.float32)
        data[f"col_{c}"] = shots[f"s{c}_col"]
        who = p.get("people") or {"obs_0": p.get("person", f"person_{c}")}  # mask label -> person
        meta["cuts"][key] = {"frames": len(C), "lens_35mm": info[c]["lens_35mm"], "why": p.get("why", ""),
                             "person": next(iter(who.values()), None), "bodies": {}, "camera_miss_px": miss}
        first = None
        boxes = mask_boxes(film.masks[:len(C)], film.ids) if film.ok else {}  # each person's mask box per frame
        for j, (label, name) in enumerate(who.items()):
            pid = key if j == 0 else f"{key}p{j}"
            got = body(f"{bodies}{c:02d}", label, C, info[c]["lens_35mm"], size[1] / size[0], p)
            if got is None:
                continue
            ts, k, Vs, Ks, trust, trunk, necks = got
            F = Vs[0][2]
            V = np.stack([T + s * d for s, (d, T, _) in zip(k, Vs)])
            K = np.stack([T + s * q for s, q, (_, T, _) in zip(k, Ks, Vs)])
            eye, low = C[ts, :3, 3], np.percentile(V[:, :, 2], 0.3, axis=1)
            wrong, rep_w = wrong_bodies(ts, necks, label, boxes, K[:, 69], eye) if boxes else (None, {})  # bodies fitted to someone else
            V, K, rep = steady(V, K, eye, ts, fps, p.get("slow", 1.0), trust,
                              film.sight(label, np.array(ts), trunk, C, info[c]["lens_35mm"]) if film.ok and len(ts) > 4 else None,
                              wrong=wrong)
            rep["wrong_body"] = rep_w
            # floor contact as a check (after MAVE): how far the body was moved along the camera ray to stand on the
            # floor, against its own measured size. Far off: it may stand on something (stairs, a stage, a bed) or
            # jump; "airborne" in place.json keeps the measured depth, and the set builds the support.
            rep["floor_pull"] = round(float(np.median(k)), 3)
            tall = float(np.median(K[:, list(range(5)), 2].max(1) - K[:, [13, 14], 2].min(1))) + 0.15  # eyes to ankles, + head and soles
            rep["height_m"] = round(tall, 2)
            rep["height_note"] = "" if ADULT[0] <= tall <= ADULT[1] else "check: a child, or the floor under them is wrong"
            rep["floor_pull_note"] = ("measured depth kept (airborne)" if p.get("airborne") else
                                      "check the support" if abs(rep["floor_pull"] - 1) > PULL or not TALL[0] <= tall <= TALL[1] else "")
            meta["cuts"][key].setdefault("steady", {})[pid] = rep

            def inside(q, t, lens=info[c]["lens_35mm"] / 36, tall=size[1] / size[0]):  # where the body is in the picture
                q = (q[:15] - C[t, :3, 3]) @ C[t, :3, :3]
                if (q[:, 2] > -0.2).any():
                    return "out"
                u = np.abs(lens * q[:, :2] / -q[:, 2:]) / [0.5, 0.5 * tall]
                return "out" if u.min(0).max() > 1.25 else "edge" if (u[:, 0] > 0.85).any() else "in"
            V, K, ts = carry_on(V, K, ts, len(C), inside, trust)
            eye = C[ts, :3, 3]
            if first is not None and p.get("touching"):  # two people holding each other: the second moves to the first
                f = meet(first, (ts, np.ones(len(ts)), None, K - eye[:, None]))
                off = (f - 1)[:, None] * ((K[:, 9] + K[:, 10]) / 2 - eye)
                V, K = V + off[:, None], K + off[:, None]
            first = first or (ts, np.ones(len(ts)), None, K - eye[:, None])
            if not p.get("airborne") and np.median(np.abs(low)) < 0.05:  # was standing on the floor: still does
                drop = np.percentile(V[:, :, 2], 0.3, axis=1)
                V[:, :, 2] -= drop[:, None]
                K[:, :, 2] -= drop[:, None]
            if not p.get("airborne") and np.linalg.norm(np.median(V[:, :, :2], (0, 1)) - C[0, :2, 3]) > 12:
                drop = np.percentile(V[:, :, 2], 0.3, axis=1)  # far away: stand on the floor
                V[:, :, 2] -= drop[:, None]
                K[:, :, 2] -= drop[:, None]
            if p.get("planted"):
                C, V, K, meta["cuts"][key]["planted_shift_m"] = planted(C, V, K, ts)
                data[f"cam_{c}"] = C
            V, K, rep_p = smooth_parts(V, K, np.asarray(ts))  # torso and head turns smoothed harder than the limbs
            meta["cuts"][key]["steady"][pid]["parts"] = rep_p
            if len(V) > 4:  # shake of single samples; a local parabola, so fast hands keep their reach
                root = ((K[:, 9] + K[:, 10]) / 2)[:, None].copy()  # the hips' path is smooth already, and a step's bob is real
                for x in (V, K):
                    x -= root
                    y = x.copy()
                    x[2:-2] = (-3 * y[:-4] + 12 * y[1:-3] + 17 * y[2:-2] + 12 * y[3:-1] - 3 * y[4:]) / 35
                    for i, w in enumerate(((31, 9, -3, -5, 3), (9, 13, 12, 6, -5))):  # the same parabola at the ends
                        x[i] = np.tensordot(w, y[:5], 1) / 35
                        x[-1 - i] = np.tensordot(w, y[::-1][:5], 1) / 35
                    x += root
            data[f"body_{pid}_t"], data[f"body_{pid}_f"] = np.array(ts), F
            if film.ok and label in film.ids:
                there = np.flatnonzero((film.masks[:len(C)] == film.ids[label]).mean((1, 2)) > 1e-4)
                if len(there):  # before and after that the film does not show this person
                    meta["cuts"][key].setdefault("seen", {})[pid] = [int(there[0]), int(there[-1])]
                    jump = np.flatnonzero(np.diff(there) > GONE)  # the film loses them for a while (off the picture, behind a wall)
                    meta["cuts"][key].setdefault("gone", {})[pid] = [[int(there[j]) + 1, int(there[j + 1]) - 1] for j in jump]
                w = pl["people"][name]
                if "coat" not in w and "dress" not in w:
                    m = film.masks[np.array(ts)]
                    got = skirt_fit.fit(K, C[ts], m == film.ids[label], (m > 0) & (m != film.ids[label]),
                                        info[c]["lens_35mm"] / 36 * film.W, sure=w.get("skirt"))
                    if got:
                        data[f"skirt_{pid}_v"], data[f"skirt_{pid}_f"] = got
                        print(f"{name}: a skirt or long coat, {len(got[0][0]) // skirt_fit.AROUND} rows")
            data[f"body_{pid}_v"], data[f"kp_{pid}"] = V.astype(np.float32), K.astype(np.float32)
            meta["cuts"][key]["bodies"][pid] = name
            hold[pid] = (V, K, F, pl["people"][name], np.array(ts))
    best = max(((c, garment.label_pose(h[1])) for c, h in hold.items()),
               key=lambda q: min(np.linalg.norm(hold[q[0]][1][q[1]][i] - hold[q[0]][1][q[1]][j]) for i in (41, 62)
                                 for j in (0, 9, 10, 69, 11, 12)))
    V0, K0 = hold[best[0]][0][best[1]], hold[best[0]][1][best[1]]
    lab = garment.tidy(garment.part_labels(V0, K0), hold[best[0]][2])  # same topology in every cut
    sewn = {c: tailor.sew(V, K, F, lab, w) for c, (V, K, F, w, _) in hold.items()}
    for key in pl["cuts"]:  # arms and hands stay outside of bodies and what they wear
        ids = [c for c in hold if c.split("p")[0] == key]
        group = []
        for c in ids:
            V, K, F, w, ts = hold[c]
            thick = contact.thickness(sewn[c][0], F, [g[0] for g in sewn[c][2].values()])
            if f"skirt_{c}_v" in data:
                thick = np.where(np.isin(lab, ["hips", "lthigh", "rthigh"]), np.maximum(thick, 0.022), thick)
            group.append((V, K, data[f"cam_{key}"][ts, :3, 3], ts, thick))
        if not ids:
            continue
        got, rep = contact.part(group, hold[ids[0]][2], lab)
        for c, (V, K), r in zip(ids, got, rep):
            hold[c] = (V, K, *hold[c][2:])
            ts_ = np.asarray(hold[c][4])
            data[f"body_{c}_v"], data[f"kp_{c}"] = V.astype(np.float32), K.astype(np.float32)
            print(f"{hold[c][3].get('name', c)}: hands and forearms in something in {(r[0] > 0.01).sum()} of {len(V)} samples, at most {r[0].max():.3f} m; now {(r[1] > 0.01).sum()}, {r[1].max():.3f} m (frames {ts_[r[1] > 0.01].tolist()[:12]})")
    for c, (V, K, F, w, ts) in hold.items():
        skin = w.get("skin", [0.55, 0.33, 0.24])
        data[f"body_{c}_col"] = garment.colours(V[0], K[0], lab, {"skin": skin, "top": skin, "legs": skin, "shoes": skin, "hair": w.get("hair", [0.015, 0.01, 0.008]),
                                                                  "bald": w.get("hair_style") in ("short", "curls")})
        pose = garment.label_pose(K)
        wear, hidden = tailor.outfit(V, K, F, lab, w, sewn[c])
        data[f"body_{c}_hidden"] = hidden  # the skin under the clothes
        bare, V = V, garment.loosen(V, F, lab, shoes=not w.get("barefoot"), off=0.008, rounds=4)
        shoes = garment.outfit(bare, V, F, lab, V0, K0, {**w, "top": None, "shirt": None, "legs": None, "belt": None, "extras": []}, K)
        V = shoes.pop("")
        for item, got in {**wear, **shoes}.items():
            for k, x in zip(("v", "f", "rgb", "up", "hidden"), got):
                data[f"wear_{c}_{item}_{k}"] = x
        if f"skirt_{c}_v" in data:
            data[f"skirt_{c}_v"] = garment.cover(data[f"skirt_{c}_v"], V, lab, others=[
                np.concatenate([np.zeros((0, 3))] + [h[0][np.argmin(np.abs(h[4] - t))][::4] for q, h in hold.items() if q != c and q.split("p")[0] == c.split("p")[0]
                                                     and np.abs(h[4] - t).min() < 4]) for t in ts])
            if w.get("sash"):  # a band over the seam of skirt and bodice
                S = data[f"skirt_{c}_v"].reshape(len(V), -1, 48, 3)
                mid = S[:, :3].mean(2, keepdims=True)
                R = mid + 1.025 * (S[:, :3] - mid)
                band = np.concatenate([1.25 * R[:, :1] - 0.25 * R[:, 1:2], R[:, :1], 0.55 * R[:, :1] + 0.45 * R[:, 1:2]], 1)
                data[f"wear_{c}_sash_v"], data[f"wear_{c}_sash_f"] = band.reshape(len(V), -1, 3).astype(np.float32), garment.tube_faces(3, 48)
                data[f"wear_{c}_sash_rgb"] = np.array(w["sash"], np.float32)
        if w.get("hair_style") in ("short", "curls"):
            P, data[f"hair_{c}_f"] = tailor.locks(bare[pose], K[pose], F, lab, w["hair_style"])
            data[f"hair_{c}_v"] = garment.ride(P, bare[pose], bare, lab == "head")
        elif w.get("hair_style") != "none":
            data[f"hair_{c}_v"], data[f"hair_{c}_f"] = garment.hair(V, K, F, lab, w.get("hair_style", "down"), w.get("hair_length", 0.05))
        if w.get("face", True):
            data[f"face_{c}_v"], data[f"face_{c}_f"], data[f"face_{c}_col"] = garment.face(V, K, lab, w)
        if not w.get("coat"):
            continue
        G, GF = garment.skirt(V, K, w["coat"])
        data[f"skirt_{c}_v"], data[f"skirt_{c}_f"] = cloth(V, F, G, GF, ts, 56, pl["cuts"][c.split("p")[0]].get("slow", 1.0)), GF
    for key, e in pl.get("closeups", {}).items():  # a close-up of a pose another cut shows: camera in front of the hand
        c, src = int(key), str(e["from"])
        V, K = hold[src][0][e.get("sample", -1)], hold[src][1][e.get("sample", -1)]
        if "part" in e:  # a close-up of the clothes: a point of the body, seen from a direction
            at = K[garment.KP[e["part"]]]
            eye = at + e["dist"] * garment.unit(np.array(e["from_dir"], float))
            z = garment.unit(eye - at)
        else:
            hand, face = K[garment.KP[e["hand"]]], K[0]
            out_ = garment.unit(hand - face)
            hand = hand + [0, 0, e.get("raise", 0.0)]  # what the hand holds sits above it
            eye = hand + e["dist"] * out_
            z = -garment.unit(hand + 0.15 * (face - hand) - eye)
        x = garment.unit(np.cross([0, 0, 1.0], z))
        M = np.eye(4)
        M[:3, :3], M[:3, 3] = np.stack([x, np.cross(z, x), z], 1), eye
        data[f"cam_{c}"] = np.repeat(M[None], e["frames"], 0)
        data[f"body_{c}_t"], data[f"body_{c}_v"], data[f"body_{c}_f"] = np.array([0]), V[None].astype(np.float32), hold[src][2]
        for k in [k for k in data if k.startswith(f"wear_{src}_")]:
            data[k.replace(f"wear_{src}_", f"wear_{c}_")] = data[k][e.get("sample", -1)][None] if k.endswith("_v") else data[k]
        for g in ("hair", "face"):
            if f"{g}_{src}_v" in data:
                data[f"{g}_{c}_v"], data[f"{g}_{c}_f"] = data[f"{g}_{src}_v"][e.get("sample", -1)][None], data[f"{g}_{src}_f"]
        if f"face_{src}_col" in data:
            data[f"face_{c}_col"] = data[f"face_{src}_col"]
        data[f"body_{c}_col"], data[f"kp_{c}"] = data[f"body_{src}_col"], K[None].astype(np.float32)
        meta["cuts"][key] = {"frames": e["frames"], "lens_35mm": e["lens_35mm"], "why": e["why"], "person": e["person"],
                             "bodies": {key: e["person"]}}
    for e in pl.get("extras", []):  # a person another cut shows, standing in this cut on one pose, feet on the floor
        V, K, F, w, ts = hold[str(e["from"])]
        v = V[e.get("sample", -1)]
        down, a, m, to = [0, 0, v[:, 2].min()], 0.0, np.zeros(3), np.zeros(3)
        if "to" in e:  # somewhere else, turned
            a, m, to = np.radians(e.get("turn_deg", 0)), np.median(v, 0) * [1, 1, 0], np.array([*e["to"], 0])
        turn = np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]])
        v = (v - down - m) @ turn + to
        n = f"extra{e['cut']}_{e['from']}"
        data[n + "_v"], data[n + "_f"], data[n + "_col"] = v[None].astype(np.float32), F, data[f"body_{e['from']}_col"]
        for k in [k for k in data if k.startswith(f"wear_{e['from']}_")]:
            x = data[k]
            data[k.replace(f"wear_{e['from']}_", f"wear_{n}_")] = \
                ((x[e.get("sample", -1)] - down - m) @ turn + to)[None].astype(np.float32) if k.endswith("_v") else x
    meta["extras"] = pl.get("extras", [])
    data["info"] = np.array(json.dumps(meta))
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, **data)
    print(json.dumps(meta, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
