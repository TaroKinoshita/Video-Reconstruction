"""S3: floor per cut and people's feet on it, in one joint 4RC run.

  python scripts/multicut_floor.py RUN_DIR SHOT_PREFIX GVHMR_PREFIX OUT_DIR [EXCLUDE.masks.npz]

For each cut: a floor plane by RANSAC on the cut's static points (people and EXCLUDE labels left out, as in
multicut_check.py), keeping planes whose normal is within 30 deg of the camera's down axis. GVHMR feet
(GVHMR_PREFIX + "%02d/gvhmr_skeleton.npz", joints_cam, frame = frame in the cut) are put into the 4RC frame:
the foot pixel comes from GVHMR's own K, the depth is GVHMR's depth times one scale k per cut, where k is the
median of (4RC depth of the static floor right below the foot) / (GVHMR foot depth). Reports per cut: k and its
spread, foot-to-floor distance as a share of the camera height above that floor, and between cuts the angle and
offset of the floor planes (same floor in one space should give ~0 deg and ~0 offset).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np

FEET = ["left_ankle", "right_ankle", "left_foot", "right_foot"]


def ransac_plane(P, down, rng, iters=400, tol=None):
    best, bn, bd = 0, None, None
    tol = tol or 0.01 * np.median(np.linalg.norm(P - P.mean(0), axis=1))
    for _ in range(iters):
        a, b, c = P[rng.choice(len(P), 3, replace=False)]
        n = np.cross(b - a, c - a)
        if np.linalg.norm(n) < 1e-12:
            continue
        n /= np.linalg.norm(n)
        if n @ down < 0:
            n = -n
        if n @ down < np.cos(np.radians(30)):
            continue
        d = -n @ a
        inl = np.abs(P @ n + d) < tol
        if inl.sum() > best:
            best, bn, bd = int(inl.sum()), n, d
    if bn is None:
        return None
    inl = np.abs(P @ bn + bd) < tol
    Q = P[inl]
    m = Q.mean(0)
    n = np.linalg.svd(Q - m)[2][2]
    if n @ down < 0:
        n = -n
    return n, -n @ m, float(inl.mean())


def main() -> int:
    run, prefix, gprefix, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3], Path(sys.argv[4])
    out.mkdir(parents=True, exist_ok=True)
    z = np.load(run / "4rc.npz")
    fr = json.loads((run / "frames.json").read_text(encoding="utf-8"))
    n = len(fr)
    pts = [z[f"pred_{i}_pts"][0].astype(np.float64) for i in range(n)]
    conf = [z[f"pred_{i}_conf"][0] for i in range(n)]
    c2w = [z[f"pred_{i}_extrinsic"].reshape(4, 4).astype(np.float64) for i in range(n)]
    K = [z[f"pred_{i}_intrinsic"].astype(np.float64) for i in range(n)]
    h, w = pts[0].shape[:2]
    excl = None
    if len(sys.argv) > 5:
        e = np.load(sys.argv[5])
        ids = json.loads(str(e["id_map"]))
        excl = np.isin(e["masks"], [int(k) for k, v in ids.items() if not str(v).startswith("obs_")])
    cuts = sorted({c for c, _ in fr})
    masks = {c: np.load(f"{prefix}{c:02d}.masks.npz")["masks"] for c in cuts}
    static = []
    for i, (c, t) in enumerate(fr):
        m = cv2.resize((masks[c][min(t, len(masks[c]) - 1)] > 0).astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
        m = cv2.dilate(m, np.ones((9, 9), np.uint8)) > 0
        if excl is not None:
            m |= cv2.dilate(cv2.resize(excl[i].astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST),
                            np.ones((5, 5), np.uint8)) > 0
        static.append(~m & (conf[i] > np.percentile(conf[i], 30)))
    rng = np.random.default_rng(0)
    res, planes = {}, {}
    for c in cuts:
        idx = [i for i in range(n) if fr[i][0] == c]
        P = np.concatenate([pts[i][static[i]] for i in idx])
        P = P[rng.choice(len(P), min(len(P), 30000), replace=False)]
        down = np.mean([c2w[i][:3, 1] for i in idx], 0)  # OpenCV camera y points down
        down /= np.linalg.norm(down)
        pl = ransac_plane(P, down, rng)
        if pl is None:
            res[str(c)] = {"floor": None}
            continue
        nrm, d, share = pl
        planes[c] = (nrm, d)
        g = np.load(f"{gprefix}{c:02d}/gvhmr_skeleton.npz", allow_pickle=True)
        names = [str(s) for s in g["joint_names"]]
        fj = [names.index(s) for s in FEET]
        gs = (w / float(g["width"]), h / float(g["height"]))
        ks, feet = [], []
        for i in idx:
            t = fr[i][1]
            if t >= len(g["joints_cam"]):
                continue
            Jc = g["joints_cam"][t][fj].astype(np.float64)
            Kg = g["K"][t].astype(np.float64)
            for J in Jc:
                u = (Kg[0, 0] * J[0] / J[2] + Kg[0, 2]) * gs[0]
                v = (Kg[1, 1] * J[1] / J[2] + Kg[1, 2]) * gs[1]
                ui, vi = int(round(u)), int(round(v))
                if not (0 <= ui < w and 0 <= vi < h):
                    continue
                w2c = np.linalg.inv(c2w[i])
                win = (slice(vi, min(h, vi + 8)), slice(max(0, ui - 6), min(w, ui + 7)))
                ok = static[i][win]
                if ok.sum() >= 3:
                    zz = (pts[i][win][ok] @ w2c[:3, :3].T + w2c[:3, 3])[:, 2]
                    ks.append(np.median(zz) / J[2])
                feet.append((i, u, v, J[2]))
        if not ks:
            res[str(c)] = {"floor_inlier_share": round(share, 3), "feet": 0}
            continue
        k = float(np.median(ks))
        dist = []
        for i, u, v, zg in feet:
            ray = np.linalg.inv(K[i]) @ np.array([u, v, 1.0])
            pc = ray / ray[2] * k * zg
            pw = c2w[i][:3, :3] @ pc + c2w[i][:3, 3]
            cam_h = abs(nrm @ c2w[i][:3, 3] + d)
            dist.append((nrm @ pw + d) / max(cam_h, 1e-9))
        dist = np.array(dist)
        res[str(c)] = {"floor_inlier_share": round(share, 3), "scale_k": round(k, 4),
                       "k_spread_iqr_share": round(float(np.subtract(*np.percentile(ks, [75, 25])) / k), 3),
                       "feet": len(dist),
                       "foot_to_floor_median_of_cam_height": round(float(np.median(dist)), 3),
                       "foot_to_floor_abs_p80": round(float(np.percentile(np.abs(dist), 80)), 3)}
    between = {}
    for a in planes:
        for b in planes:
            if a < b:
                (na, da), (nb, db) = planes[a], planes[b]
                ang = float(np.degrees(np.arccos(np.clip(na @ nb, -1, 1))))
                cams = [c2w[i][:3, 3] for i in range(n) if fr[i][0] in (a, b)]
                ref = np.mean([abs(na @ p + da) for p in cams])
                between[f"{a}-{b}"] = {"angle_deg": round(ang, 2), "offset_of_cam_height": round(abs(da - db) / max(ref, 1e-9), 3)}
    rep = {"cuts": res, "between": between}
    (out / "floor.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
