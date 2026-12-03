"""Per-cut cameras in metres with the floor at z = 0, from 4RC + people masks + SAM 3D Body (no WSL, no joint run).

  python scripts/stage_shots.py DIR TAG BODY_DIR_PREFIX OUT.npz

Reads DIR/shots_TAG.json, TAG_shotNN.mp4, TAG_shotNN.masks.npz, rc_TAGNN/4rc.npz; BODY_DIR_PREFIX + "00" ... (may be missing).
  up     the floor: the best plane below the camera whose normal is within 30 degrees of the camera's own up
         (no such plane with 10 % of the points: the first camera's up, floor under the first body's ankles, or 1.5 m
         below the camera without a body; info says "floor": null)
  scale  metres per 4RC unit: body depth / 4RC depth on that person's mask, median over frames
Writes the format scripts/stage_prep.py reads. Prints per cut the walls' direction (yaw, mod 90), to place cuts by.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from multishot_prep import CAM_CV_TO_BL, interp_c2w, sampled  # noqa: E402
from vrecon.analysis.from_4d import labels_at_model_pixels, load_4rc  # noqa: E402
from vrecon.control.core import read_video_rgb  # noqa: E402
from vrecon.video import frame_rate, probe  # noqa: E402


def floor_plane(p: np.ndarray, up: np.ndarray, eye: np.ndarray, seed: int = 0):
    """(unit normal up, level along it, inlier share) of the plane below the eye with the most points."""
    rng = np.random.default_rng(seed)
    p = p[rng.permutation(len(p))[:40000]]
    q = p[(p - eye) @ up < 0]
    best = (up, None, 0.0)
    if len(q) < 500:
        return best
    tol = 0.01 * np.median(np.linalg.norm(p - eye, axis=1))
    for _ in range(1500):
        a, b, c = q[rng.choice(len(q), 3, replace=False)]
        n = np.cross(b - a, c - a)
        L = np.linalg.norm(n)
        if L < 1e-12:
            continue
        n = n / L * np.sign(n @ up)
        if n @ up < np.cos(np.radians(30)) or (eye - a) @ n <= 0:
            continue
        s = (np.abs((q - a) @ n) < tol).sum() / len(p)
        if s > best[2]:
            best = (n, float(a @ n), float(s))
    n, lev, s = best
    if lev is None:
        return best
    r = q[np.abs(q @ n - lev) < tol]
    n2 = np.linalg.svd(r - r.mean(0), full_matrices=False)[2][-1]
    n2 *= np.sign(n2 @ up)
    return n2, float(np.median(r @ n2)), s


def wall_yaw(p: np.ndarray) -> float:
    """Direction (degrees, mod 90) in which the points' plan view is sharpest."""
    q = p[(p[:, 2] > 0.3)][:, :2]
    if len(q) < 500:
        return float("nan")
    c = np.median(q, 0)
    r = np.percentile(np.abs(q - c), 90)
    best = []
    for a in np.arange(0, 90, 1.0):
        t = np.radians(a)
        h = [np.histogram((q - c) @ v, 200, (-r, r))[0] for v in (np.array([np.cos(t), np.sin(t)]), np.array([-np.sin(t), np.cos(t)]))]
        best.append(sum(float((x.astype(float) ** 2).sum()) for x in h))
    return float(np.argmax(best))


def main() -> int:
    d, tag, bodies, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3], Path(sys.argv[4])
    data, infos = {}, []
    for k in range(len(json.loads((d / f"shots_{tag}.json").read_text("utf-8"))["shots"])):
        rgb = read_video_rgb(d / f"{tag}_shot{k:02d}.mp4")
        n, H, W = rgb.shape[:3]
        fr = sampled(n)
        m = load_4rc(d / f"rc_{tag}{k:02d}" / "4rc.npz", W, H, fr)
        mp = d / f"{tag}_shot{k:02d}.masks.npz"
        z = np.load(mp) if mp.exists() else None
        masks = z["masks"] if z is not None else np.zeros((n, H, W), np.uint8)
        ids = {v: int(i) for i, v in json.loads(str(z["id_map"])).items()} if z is not None else {}
        if masks.shape[1:] != (H, W):
            masks = masks[:, np.arange(H) * masks.shape[1] // H][:, :, np.arange(W) * masks.shape[2] // W]
        lab = labels_at_model_pixels(m, masks)
        ratio = []
        for f in sorted(Path(f"{bodies}{k:02d}").glob("f*.json")):
            t, who = int(f.name[1:5]), f.stem[6:]
            i = int(np.argmin(np.abs(np.array(fr) - t)))
            sel = lab[i] == ids.get(who, -1)
            if abs(fr[i] - t) > 2 or sel.sum() < 60:
                continue
            w2c = np.linalg.inv(m.c2w[i])
            zc = np.median((m.pts[i][sel] @ w2c[:3, :3].T + w2c[:3, 3])[:, 2])
            zb = np.median(np.array(json.loads(f.read_text("utf-8"))["metadata"]["people"][0]["keypoints_3d"])[:, 2])
            ratio.append(zb / max(zc, 1e-6))
        scale = float(np.median(ratio)) if ratio else 1.0
        P, C = [], []
        for i, f in enumerate(fr):
            sel = (lab[i] == 0) & (m.conf[i] >= np.quantile(m.conf[i], 0.4))
            uv = np.rint(m.src_uv[sel]).astype(int)
            P.append(m.pts[i][sel] * scale)
            C.append(rgb[f][np.clip(uv[:, 1], 0, H - 1), np.clip(uv[:, 0], 0, W - 1)] / 255.0)
        P, C = np.concatenate(P), np.concatenate(C)
        c2w = interp_c2w(fr, m.c2w, n)
        c2w[:, :3, 3] *= scale
        up = -c2w[:, :3, 1].mean(0)
        up /= np.linalg.norm(up)
        eye = c2w[0, :3, 3]
        nrm, lev, share = floor_plane(P, up, eye)
        found = lev is not None and share > 0.1 and eye @ nrm - lev > 0.25  # a camera does not lie in the floor
        if not found:
            up = -c2w[0, :3, 1]  # the camera may tilt away later
            first = sorted(Path(f"{bodies}{k:02d}").glob("f*.json"))[:1]
            drop = 1.5
            if first:
                K = np.array(json.loads(first[0].read_text("utf-8"))["metadata"]["people"][0]["keypoints_3d"])
                drop = 0.08 + float(max(K[13, 1], K[14, 1]))  # OpenCV camera axes: y down
                drop = drop if drop > 0.25 else 1.5  # the person stands higher than the camera
            nrm, lev = up, float(eye @ up) - drop
        y = c2w[0, :3, 2] - (c2w[0, :3, 2] @ nrm) * nrm  # first camera looks along +y
        y /= np.linalg.norm(y)
        R = np.stack([np.cross(y, nrm), y, nrm])
        org = eye - (eye @ nrm - lev) * nrm
        cam = np.tile(np.eye(4), (n, 1, 1))
        cam[:, :3, :3] = R @ c2w[:, :3, :3] @ CAM_CV_TO_BL
        cam[:, :3, 3] = (c2w[:, :3, 3] - org) @ R.T
        P = (P - org) @ R.T
        vox = np.median(np.linalg.norm(P - cam[0, :3, 3], axis=1)) / 250
        _, first = np.unique(np.floor(P / vox).astype(np.int64), axis=0, return_index=True)
        first = np.random.default_rng(0).permutation(first)[:250000]
        data[f"s{k}_cam"], data[f"s{k}_pts"], data[f"s{k}_col"] = cam, P[first], C[first]
        info = {"shot": k, "frames": n, "lens_35mm": 36 * float(np.median(m.K[:, 0, 0])) / W, "scale": scale,
                "scale_spread": float(np.std(ratio) / scale) if ratio else None, "floor": round(share, 3) if found else None,
                "cam_height": round(float(cam[0, 2, 3]), 2), "wall_yaw": wall_yaw(P[first]),
                "travel_m": round(float(np.linalg.norm(np.diff(cam[:, :3, 3], axis=0), axis=1).sum()), 2)}
        infos.append(info)
        print(json.dumps(info), flush=True)
    data["W"], data["H"], data["fps"] = W, H, float(frame_rate(probe(d / f"{tag}.mp4")))
    data["info"] = np.array(json.dumps({"shots": infos}))
    np.savez_compressed(out, **data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
