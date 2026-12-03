"""Does a camera path agree with the still background of the film? (no model, no ground truth)

  python scripts/stage_camcheck.py VIDEO.mp4 MASKS.npz LENS_35MM name=FILE.npz:KEY [name=FILE.npz:KEY ...]

Corners outside the people are tracked for 24 frames from every 12th frame (LK, forward-backward checked), one 3D point
per track is fitted to each camera path, and the remaining distance in the picture is printed: median pixels at 1280
wide, all tracks and by third of the cut. A path that follows the film better has the smaller number. The last column is
a still reference: the same measure when the camera keeps its measured turn but does not move at all.
"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vrecon.control.core import read_video_rgb  # noqa: E402

SPAN, STEP = 24, 12


def tracks(rgb, masks):
    g = [cv2.cvtColor(f, cv2.COLOR_RGB2GRAY) for f in rgb]
    H, W = g[0].shape
    k = np.ones((25, 25), np.uint8)
    out = []
    free = []
    for m in masks:
        m = cv2.resize((m > 0).astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST)
        free.append(cv2.dilate(m, k) == 0)
    for a in range(0, len(g) - SPAN, STEP):
        p0 = cv2.goodFeaturesToTrack(g[a], 250, 0.01, 12, mask=free[a].astype(np.uint8) * 255)
        if p0 is None:
            continue
        path, ok, p = [p0[:, 0]], np.ones(len(p0), bool), p0
        for t in range(a + 1, a + SPAN + 1):
            q, s, _ = cv2.calcOpticalFlowPyrLK(g[t - 1], g[t], p, None, winSize=(21, 21), maxLevel=4)
            b, s2, _ = cv2.calcOpticalFlowPyrLK(g[t], g[t - 1], q, None, winSize=(21, 21), maxLevel=4)
            ij = np.clip(np.rint(q[:, 0]).astype(int), 0, [W - 1, H - 1])
            inside = ((q[:, 0] > 8) & (q[:, 0] < [W - 8, H - 8])).all(1)
            ok &= (s[:, 0] == 1) & (s2[:, 0] == 1) & (np.linalg.norm(b - p, axis=2)[:, 0] < 0.7) & inside & free[t][ij[:, 1], ij[:, 0]]
            path.append(q[:, 0])
            p = q
        out.append((a, np.stack(path)[:, ok]))
    return out, W, H


def residual(tr, C, f, W, H):
    """Per track: RMS pixels at the best depth along the middle frame's ray (a search, so far points are safe)."""
    R, A = [], []
    for a, P in tr:
        fr = np.arange(a, a + SPAN + 1, 4)
        x = P[fr - a]
        m = len(fr) // 2
        d = np.stack([(x[m, :, 0] - W / 2) / f, -(x[m, :, 1] - H / 2) / f, -np.ones(x.shape[1])], -1) @ C[fr[m], :3, :3].T
        best = np.full(x.shape[1], np.inf)
        for z in np.geomspace(0.3, 1000, 160):
            X = C[fr[m], :3, 3] + z * d
            c = np.einsum("tji,tnj->tni", C[fr, :3, :3], X[None] - C[fr, None, :3, 3])
            zz = np.maximum(-c[..., 2], 1e-3)
            e = np.hypot(W / 2 + f * c[..., 0] / zz - x[..., 0], H / 2 - f * c[..., 1] / zz - x[..., 1])
            best = np.minimum(best, np.sqrt(np.mean(e ** 2, 0)))
        R.append(best)
        A.append(np.full(x.shape[1], a))
    return np.concatenate(R) * 1280 / W, np.concatenate(A)


def main() -> int:
    rgb, masks, lens = read_video_rgb(sys.argv[1]), np.load(sys.argv[2])["masks"], float(sys.argv[3])
    tr, W, H = tracks(rgb, masks)
    paths = {}
    for a in sys.argv[4:]:
        n, v = a.split("=", 1)
        f, k = v.rsplit(":", 1)
        paths[n] = np.load(f, allow_pickle=True)[k].astype(np.float64)
    s = next(iter(paths.values())).copy()
    s[:, :3, 3] = s[0, :3, 3]
    paths["(no movement)"] = s
    print("tracks", sum(p.shape[1] for _, p in tr))
    for n, C in paths.items():
        r, at = residual(tr, C, lens / 36 * W, W, H)
        thirds = [float(np.median(r[(at >= i * len(C) / 3) & (at < (i + 1) * len(C) / 3)])) for i in range(3)]
        print(f"{n:16s} median {np.median(r):6.2f} px   by third", " ".join(f"{t:6.2f}" for t in thirds))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
