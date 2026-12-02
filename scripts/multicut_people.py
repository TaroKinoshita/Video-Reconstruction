"""S3: what people tell about each cut's place in a joint 4RC run (for cuts that share no background).

  python scripts/multicut_people.py RUN_DIR SHOT_PREFIX GVHMR_PREFIX OUT_DIR

Per cut, from GVHMR (GVHMR_PREFIX + "%02d/gvhmr_skeleton.npz", frame = frame in the cut):
  scale  k = median over joints of (4RC depth at the joint's pixel, on the person mask) / (GVHMR joint depth).
         Cuts in one consistent space should have the same k (GVHMR is metric from the body model).
  up     GVHMR's gravity direction in the 4RC world: per frame the rotation joints_cam -> joints_world (Kabsch),
         its world up axis (z, GVHMR export is z-up) taken back to camera and through 4RC camera-to-world.
         Cuts in one space should give the same up.
Writes people.json: per cut k (and its spread), up; between cuts the k ratio and the up angle.
A person gives scale and up (and floor height), not the turn around up or the place on the floor.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np


def kabsch(A, B):
    """R with B - mean(B) ~ R (A - mean(A))."""
    a, b = A - A.mean(0), B - B.mean(0)
    U, _, Vt = np.linalg.svd(b.T @ a)
    D = np.eye(3)
    D[2, 2] = np.sign(np.linalg.det(U @ Vt))
    return U @ D @ Vt


def main() -> int:
    run, prefix, gprefix, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3], Path(sys.argv[4])
    out.mkdir(parents=True, exist_ok=True)
    z = np.load(run / "4rc.npz")
    fr = json.loads((run / "frames.json").read_text(encoding="utf-8"))
    n = len(fr)
    pts = [z[f"pred_{i}_pts"][0].astype(np.float64) for i in range(n)]
    c2w = [z[f"pred_{i}_extrinsic"].reshape(4, 4).astype(np.float64) for i in range(n)]
    h, w = pts[0].shape[:2]
    cuts = sorted({c for c, _ in fr})
    res, ups, kk = {}, {}, {}
    for c in cuts:
        if not Path(f"{gprefix}{c:02d}/gvhmr_skeleton.npz").exists():
            res[str(c)] = {"gvhmr": "missing"}
            continue
        masks = np.load(f"{prefix}{c:02d}.masks.npz")["masks"]
        g = np.load(f"{gprefix}{c:02d}/gvhmr_skeleton.npz", allow_pickle=True)
        gs = (w / float(g["width"]), h / float(g["height"]))
        ratios, upv = [], []
        for i in [i for i in range(n) if fr[i][0] == c]:
            t = fr[i][1]
            if t >= len(g["joints_cam"]):
                continue
            m = cv2.resize((masks[min(t, len(masks) - 1)] > 0).astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
            m = cv2.erode(m, np.ones((3, 3), np.uint8)) > 0
            w2c = np.linalg.inv(c2w[i])
            Jc = g["joints_cam"][t].astype(np.float64)
            Kg = g["K"][t].astype(np.float64)
            for J in Jc:
                u = int(round((Kg[0, 0] * J[0] / J[2] + Kg[0, 2]) * gs[0]))
                v = int(round((Kg[1, 1] * J[1] / J[2] + Kg[1, 2]) * gs[1]))
                if 0 <= u < w and 0 <= v < h and m[v, u]:
                    zr = (w2c[:3, :3] @ pts[i][v, u] + w2c[:3, 3])[2]
                    ratios.append(zr / J[2])
            R = kabsch(Jc, g["joints_world"][t].astype(np.float64))  # camera -> GVHMR world
            up_cam = R.T @ np.array([0.0, 0.0, 1.0])
            upv.append(c2w[i][:3, :3] @ up_cam)
        if not ratios:
            res[str(c)] = {"joints_on_person": 0}
            continue
        k = float(np.median(ratios))
        up = np.mean(upv, 0)
        up /= np.linalg.norm(up)
        kk[c], ups[c] = k, up
        res[str(c)] = {"joints_on_person": len(ratios), "scale_k": round(k, 4),
                       "k_iqr_share": round(float(np.subtract(*np.percentile(ratios, [75, 25])) / k), 3),
                       "up_spread_deg": round(float(np.degrees(np.mean([np.arccos(np.clip(u @ up / np.linalg.norm(u), -1, 1)) for u in upv]))), 2),
                       "up": np.round(up, 3).tolist()}
    between = {}
    for a in kk:
        for b in kk:
            if a < b:
                between[f"{a}-{b}"] = {"k_ratio": round(kk[a] / kk[b], 3),
                                       "up_angle_deg": round(float(np.degrees(np.arccos(np.clip(ups[a] @ ups[b], -1, 1)))), 2)}
    rep = {"cuts": res, "between": between}
    (out / "people.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
