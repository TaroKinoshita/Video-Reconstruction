"""S3: move whole cuts (one similarity each: scale, rotation, translation) so their static points agree with a
reference cut, from projective correspondences (a point of cut A and the point cut B sees at the same pixel).

  python scripts/multicut_align.py RUN_DIR SHOT_PREFIX OUT_RUN_DIR --ref 4 --move 1 [--move 7 ...]

Writes OUT_RUN_DIR/4rc.npz (same layout; points and camera-to-world of the moved cuts transformed) and
frames.json, plus align.json with the transform and the share of agreeing points before/after.
Each iteration: project the moving cut's static points into the reference frames (and the reference's into the
moving frames), keep pairs where both are static and the depths differ by < 30 %, fit a similarity by Umeyama on
the closest 70 % of pairs, apply. Stops when the change is small. Never moves the reference.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import cv2
import numpy as np


def umeyama(A: np.ndarray, B: np.ndarray):
    """s, R, t with B ~ s R A + t."""
    ma, mb = A.mean(0), B.mean(0)
    a, b = A - ma, B - mb
    U, S, Vt = np.linalg.svd(b.T @ a / len(A))
    D = np.eye(3)
    D[2, 2] = np.sign(np.linalg.det(U @ Vt))
    R = U @ D @ Vt
    s = float(np.trace(np.diag(S) @ D) / (a ** 2).sum(1).mean())
    return s, R, mb - s * R @ ma


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run", type=Path)
    ap.add_argument("prefix")
    ap.add_argument("out", type=Path)
    ap.add_argument("--ref", type=int, required=True)
    ap.add_argument("--move", type=int, action="append", required=True)
    ap.add_argument("--iters", type=int, default=15)
    a = ap.parse_args()
    z = dict(np.load(a.run / "4rc.npz"))
    fr = json.loads((a.run / "frames.json").read_text(encoding="utf-8"))
    n = len(fr)
    h, w = z["pred_0_pts"].shape[1:3]
    masks = {c: np.load(f"{a.prefix}{c:02d}.masks.npz")["masks"] for c in sorted({c for c, _ in fr})}
    static = []
    for i, (c, t) in enumerate(fr):
        m = cv2.resize((masks[c][min(t, len(masks[c]) - 1)] > 0).astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
        cf = z[f"pred_{i}_conf"][0]
        static.append(~(cv2.dilate(m, np.ones((9, 9), np.uint8)) > 0) & (cf > np.percentile(cf, 30)))
    K = [z[f"pred_{i}_intrinsic"].astype(np.float64) for i in range(n)]

    def P(i):
        return z[f"pred_{i}_pts"][0].astype(np.float64)

    def c2w(i):
        return z[f"pred_{i}_extrinsic"].reshape(4, 4).astype(np.float64)

    def pairs(src, dst):
        """(points of src frames, points dst frames see at the same pixels), both static, depth within 30 %."""
        A, B = [], []
        for i in src:
            Pa = P(i)[static[i]][::3]
            for j in dst:
                w2c = np.linalg.inv(c2w(j))
                c = Pa @ w2c[:3, :3].T + w2c[:3, 3]
                ok = c[:, 2] > 0.05
                u = np.zeros(len(Pa), int)
                v = np.zeros(len(Pa), int)
                u[ok] = np.round(K[j][0, 0] * c[ok, 0] / c[ok, 2] + K[j][0, 2]).astype(int)
                v[ok] = np.round(K[j][1, 1] * c[ok, 1] / c[ok, 2] + K[j][1, 2]).astype(int)
                ok &= (u >= 0) & (u < w) & (v >= 0) & (v < h)
                ok[ok] &= static[j][v[ok], u[ok]]
                Pb = P(j)[v[ok], u[ok]]
                zb = (Pb @ w2c[:3, :3].T + w2c[:3, 3])[:, 2]
                near = np.abs(c[ok, 2] - zb) < 0.3 * zb
                A.append(Pa[ok][near])
                B.append(Pb[near])
        return (np.concatenate(A), np.concatenate(B)) if A else (np.zeros((0, 3)), np.zeros((0, 3)))

    def agree(src, dst):
        A, B = pairs(src, dst)
        if not len(A):
            return 0.0, 0
        return float((np.linalg.norm(A - B, axis=1) < 0.1 * np.linalg.norm(B - c2w(dst[0])[:3, 3], axis=1)).mean()), len(A)

    ref = [i for i in range(n) if fr[i][0] == a.ref]
    report = {}
    for cut in a.move:
        mv = [i for i in range(n) if fr[i][0] == cut]
        before = agree(mv, ref)
        S_tot = np.eye(4)
        for it in range(a.iters):
            A1, B1 = pairs(mv, ref)
            B2, A2 = pairs(ref, mv)  # reference points and the moving cut's points at their pixels
            A, B = np.concatenate([A1, A2]), np.concatenate([B1, B2])
            if len(A) < 200:
                break
            for _ in range(3):  # trimmed fit
                s, R, t = umeyama(A, B)
                r = np.linalg.norm(s * A @ R.T + t - B, axis=1)
                keep = r <= np.percentile(r, 70)
                A, B = A[keep], B[keep]
            s, R, t = umeyama(A, B)
            T = np.eye(4)
            T[:3, :3] = s * R
            T[:3, 3] = t
            for i in mv:
                z[f"pred_{i}_pts"] = (P(i) @ (s * R).T + t)[None].astype(np.float32)
                m = c2w(i)
                m2 = np.eye(4)
                m2[:3, :3] = R @ m[:3, :3]
                m2[:3, 3] = s * R @ m[:3, 3] + t
                z[f"pred_{i}_extrinsic"] = m2.astype(np.float32)
            S_tot = T @ S_tot
            if abs(s - 1) < 1e-3 and np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))) < 0.05 and np.linalg.norm(t) < 1e-3:
                break
        after = agree(mv, ref)
        sc = float(np.cbrt(np.linalg.det(S_tot[:3, :3])))
        report[str(cut)] = {"agree_before": round(before[0], 3), "pairs_before": before[1],
                            "agree_after": round(after[0], 3), "pairs_after": after[1], "iterations": it + 1,
                            "scale": round(sc, 4),
                            "rotation_deg": round(float(np.degrees(np.arccos(np.clip((np.trace(S_tot[:3, :3] / sc) - 1) / 2, -1, 1)))), 2),
                            "translation": np.round(S_tot[:3, 3], 3).tolist()}
    a.out.mkdir(parents=True, exist_ok=True)
    np.savez(a.out / "4rc.npz", **z)
    shutil.copy(a.run / "frames.json", a.out / "frames.json")
    (a.out / "align.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
