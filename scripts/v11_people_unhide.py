"""People that the film shows must not be behind the observed background: pull such bodies toward the camera.

  python scripts/v11_people_unhide.py PREP.npz PEOPLE.npz OUT.npz [--report OUT.json]

PREP.npz (scripts/v11_mave_prep.py): cam_R / cam_T camera-to-world per frame (OpenCV), bg_v background vertices,
info (size, f_img). PEOPLE.npz (scripts/v11_people_anim.py): per person obs_*_t frames, obs_*_v [S, V, 3] world.
For each sample: the background is splatted into that frame (nearest depth per pixel, quarter size); a body vertex
is "behind" when the background at its pixel is nearer by more than 5 %. A real occluder (a counter in front of the
legs) hides part of a body; a body the film shows that is mostly behind the background is placed wrong (the track's
depth drifts through a wall). When more than HIDDEN_MAX of the body is behind, the sample is scaled about the camera
centre (the picture stays exact) by the largest factor < 1 that leaves at most HIDDEN_MAX behind. Factors are
median-filtered over 3 samples so the motion stays smooth. Writes the same layout; other keys copied.
"""
from __future__ import annotations

import argparse
import json

import numpy as np

HIDDEN_MAX = 0.3  # share of a body that may be behind the background (real occluders); above that it is moved
DOWN = 4  # splat resolution divisor


def zbuf(X, R, T, f, W, H):
    c = (X - T) @ R  # world -> camera (R is camera-to-world)
    ok = c[:, 2] > 0.05
    u = np.floor((f * c[ok, 0] / c[ok, 2] + W / 2) / DOWN).astype(int)
    v = np.floor((f * c[ok, 1] / c[ok, 2] + H / 2) / DOWN).astype(int)
    w, h = W // DOWN + 1, H // DOWN + 1
    ins = (u >= 0) & (u < w) & (v >= 0) & (v < h)
    zb = np.full((h, w), np.inf)
    np.minimum.at(zb, (v[ins], u[ins]), c[ok, 2][ins])
    return zb


def behind_share(V, zb, R, T, f, W, H, k=1.0):
    Vk = T + k * (V - T)
    c = (Vk - T) @ R
    ok = c[:, 2] > 0.05
    u = np.floor((f * c[ok, 0] / c[ok, 2] + W / 2) / DOWN).astype(int)
    v = np.floor((f * c[ok, 1] / c[ok, 2] + H / 2) / DOWN).astype(int)
    ins = (u >= 0) & (v >= 0) & (u < zb.shape[1]) & (v < zb.shape[0])
    if not ins.any():
        return 0.0
    return float((zb[v[ins], u[ins]] < 0.95 * c[ok, 2][ins]).mean())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("prep")
    ap.add_argument("people")
    ap.add_argument("out")
    ap.add_argument("--report")
    a = ap.parse_args()
    d = np.load(a.prep, allow_pickle=True)
    info = json.loads(str(d["info"]))
    W, H = info["size"]
    f = info["f_img"]
    bg = d["bg_v"].astype(np.float64)
    pz = dict(np.load(a.people, allow_pickle=True))
    rep = {}
    zcache = {}
    for key in [k for k in pz if k.endswith("_v") and k.startswith("obs_")]:
        lab = key[:-2]
        ts = pz[f"{lab}_t"].astype(int)
        V = pz[key].astype(np.float64)
        ks, before, after = [], [], []
        for s, t in enumerate(ts):
            R, T = d["cam_R"][t].astype(np.float64), d["cam_T"][t].astype(np.float64)
            if t not in zcache:
                zcache[t] = zbuf(bg, R, T, f, W, H)
            zb = zcache[t]
            Vs = V[s][::4]
            b0 = behind_share(Vs, zb, R, T, f, W, H)
            k = 1.0
            if b0 > HIDDEN_MAX:
                for kk in np.arange(0.98, 0.3, -0.02):
                    if behind_share(Vs, zb, R, T, f, W, H, kk) <= HIDDEN_MAX:
                        k = float(kk)
                        break
                else:
                    k = 0.3
            ks.append(k)
            before.append(b0)
        ks = np.array(ks)
        if len(ks) >= 3:  # 3-sample median, keeping 1 where no sample needed a move
            km = np.array([np.median(ks[max(0, i - 1):i + 2]) for i in range(len(ks))])
            ks = np.where((ks < 1) | (km < 1), np.minimum(ks, km), 1.0)
        for s, t in enumerate(ts):
            T = d["cam_T"][t].astype(np.float64)
            V[s] = T + ks[s] * (V[s] - T)
            after.append(behind_share(V[s][::4], zcache[t], d["cam_R"][t].astype(np.float64), T, f, W, H))
        pz[key] = V.astype(np.float32)
        rep[lab] = {"samples": len(ts), "moved": int((ks < 1).sum()), "min_factor": round(float(ks.min()), 3),
                    "behind_mean_before": round(float(np.mean(before)), 3),
                    "behind_mean_after": round(float(np.mean(after)), 3),
                    "samples_mostly_behind_before": int((np.array(before) > HIDDEN_MAX).sum()),
                    "samples_mostly_behind_after": int((np.array(after) > HIDDEN_MAX).sum())}
    np.savez_compressed(a.out, **pz)
    if a.report:
        with open(a.report, "w", encoding="utf-8") as fh:
            json.dump(rep, fh, indent=1)
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
