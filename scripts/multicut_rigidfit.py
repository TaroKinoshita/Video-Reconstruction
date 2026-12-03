"""S3: re-place each cut as a whole (6 DoF) so that its depth agrees with the other cuts' points (10.3).

  python scripts/multicut_rigidfit.py RUN_DIR SHOT_PREFIX OUT_RUN_DIR [--cuts 0,1,2] [--exclude EXCL.masks.npz]

The cut with most frames stays fixed. For each other cut, a pattern search over a rigid move (3 rotations, 3
shifts) of that cut's frames (points and cameras together) maximises the agreement (share of overlap pixels within
15 %) between the cut's own depth and the other cuts' points z-buffered into its EVEN frames; the move is judged on
the ODD frames and kept only when it raises their agreement. Writes the moved run and rigidfit.json.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from s4_fill_test import STEP, cam, splat, static  # noqa: E402

import cv2  # noqa: E402


def rotm(r):
    ax = np.radians(r)
    cx, sx, cy, sy, cz, sz = np.cos(ax[0]), np.sin(ax[0]), np.cos(ax[1]), np.sin(ax[1]), np.cos(ax[2]), np.sin(ax[2])
    return (np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
            @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("prefix")
    ap.add_argument("out")
    ap.add_argument("--exclude")
    ap.add_argument("--cuts")
    a = ap.parse_args()
    run, out = Path(a.run), Path(a.out)
    z = dict(np.load(run / "4rc.npz"))
    fr = json.loads((run / "frames.json").read_text(encoding="utf-8"))
    excl = np.load(a.exclude)["masks"] if a.exclude else None
    h, w = z["pred_0_pts"].shape[1:3]
    hs, ws = h // STEP, w // STEP
    cuts = [int(c) for c in a.cuts.split(",")] if a.cuts else sorted({c for c, _ in fr})
    st = {i: static(fr, a.prefix, excl, i, w, h) for i, (c, _) in enumerate(fr) if c in cuts}

    def pts(c):
        return np.concatenate([z[f"pred_{i}_pts"][0].astype(np.float64)[st[i]][::3]
                               for i, (cc, _) in enumerate(fr) if cc == c])

    nfr = {c: sum(1 for cc, _ in fr if cc == c) for c in cuts}
    ref = max(cuts, key=lambda c: nfr[c])
    rep = {"reference": ref}
    for c in cuts:
        if c == ref:
            continue
        idx = [i for i, (cc, _) in enumerate(fr) if cc == c]
        even, odd = idx[0::2], idx[1::2] or idx[:1]
        others = np.concatenate([pts(o) for o in cuts if o != c])
        own = {}
        for i in idx:
            w2c, K = cam(z, i)
            P = z[f"pred_{i}_pts"][0].astype(np.float64)
            zo = (P @ w2c[:3, :3].T + w2c[:3, 3])[..., 2]
            own[i] = (w2c, K, cv2.resize(zo.astype(np.float32), (ws, hs), interpolation=cv2.INTER_NEAREST),
                      cv2.resize(st[i].astype(np.uint8), (ws, hs), interpolation=cv2.INTER_NEAREST) > 0)
        piv = np.median(pts(c), 0)

        def agree(x, frames):
            # moving the cut by T is the same as moving the other cuts' points by T^-1 in the cut's view
            R = rotm(x[:3])
            Q = (others - piv - x[3:]) @ R + piv  # T^-1: rotate back about the pivot
            ok = tot = 0
            for i in frames:
                w2c, K, zo, m = own[i]
                d = splat(Q, w2c, K, w, h)
                k = m & np.isfinite(d) & (zo > 0) & (d > 0)
                ok += int((np.abs(d[k] - zo[k]) < 0.15 * d[k]).sum())
                tot += int(k.sum())
            return ok / max(tot, 1), tot

        scale = float(np.median(np.linalg.norm(pts(c) - piv, axis=1)))
        x = np.zeros(6)
        best, _ = agree(x, even)
        steps = np.array([4.0, 4.0, 4.0] + [0.1 * scale] * 3)
        for _ in range(6):
            improved = True
            while improved:
                improved = False
                for k in range(6):
                    for sgn in (1, -1):
                        y = x.copy()
                        y[k] += sgn * steps[k]
                        s, n = agree(y, even)
                        if n > 500 and s > best + 1e-4:
                            x, best, improved = y, s, True
            steps /= 2
        before, n_b = agree(np.zeros(6), odd)
        after, n_a = agree(x, odd)
        rec = {"move_rot_deg": x[:3].round(2).tolist(), "move_shift": x[3:].round(3).tolist(),
               "scene_scale": round(scale, 3), "fit_agree_before": round(agree(np.zeros(6), even)[0], 3),
               "fit_agree_after": round(best, 3), "judge_agree_before": round(before, 3),
               "judge_agree_after": round(after, 3), "judge_pixels": [n_b, n_a]}
        if after > before:
            R = rotm(x[:3])
            for i in idx:
                P = z[f"pred_{i}_pts"][0].astype(np.float64)
                z[f"pred_{i}_pts"] = (((P - piv) @ R.T + piv + x[3:])[None]).astype(z[f"pred_{i}_pts"].dtype)
                E = z[f"pred_{i}_extrinsic"].astype(np.float64)  # c2w
                E0 = E.reshape(-1, 4, 4) if E.shape[-2:] == (4, 4) else None
                if E0 is None:
                    E3 = E.reshape(-1, 3, 4)
                    E3[:, :, :3] = R @ E3[:, :, :3]
                    E3[:, :, 3] = (E3[:, :, 3] - piv) @ R.T + piv + x[3:]
                    z[f"pred_{i}_extrinsic"] = E3.reshape(E.shape).astype(z[f"pred_{i}_extrinsic"].dtype)
                else:
                    E0[:, :3, :3] = R @ E0[:, :3, :3]
                    E0[:, :3, 3] = (E0[:, :3, 3] - piv) @ R.T + piv + x[3:]
                    z[f"pred_{i}_extrinsic"] = E0.reshape(E.shape).astype(z[f"pred_{i}_extrinsic"].dtype)
            rec["applied"] = True
        else:
            rec["kept"] = "no change"
        rep[str(c)] = rec
        print(c, rec, flush=True)
    out.mkdir(parents=True, exist_ok=True)
    np.savez(out / "4rc.npz", **z)
    shutil.copy(run / "frames.json", out / "frames.json")
    (out / "rigidfit.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
