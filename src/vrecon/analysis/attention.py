"""What the film makes people look at, per thing: measured cues for LOD beside the screen share (docs/LOD_ATTENTION.md).

Pure numpy/cv2. Input: each thing's masks per sampled frame (from plan_set.things), the film's grey image at the same
grid, and which cut each frame belongs to. The cues are evidence, not a verdict: the LOD rule and the LLM's judgement
use them together.
"""
import cv2
import numpy as np


def sharpness(grey):
    """Local detail per pixel (absolute Laplacian, lightly smoothed): high where the picture is in focus."""
    return cv2.GaussianBlur(np.abs(cv2.Laplacian(grey.astype(np.float32), cv2.CV_32F)), (0, 0), 1.5)


def cues(frames: dict, grey: np.ndarray, who: np.ndarray) -> dict:
    """frames {k: mask [h,w]}, grey [n,h,w] 0-255, who [n] cut of each frame. Returns, rounded:
    seen   share of all frames where the thing is visible
    centre how close it comes to the middle of the picture (1 = middle, 0 = corner), best frame
    sharp  detail inside it against the whole frame (>1 = sharper than average: in focus), median
    bright brightness inside it against the frame (>1 = lit more than the rest), median
    grows  how much bigger it gets from the start to the end of a cut (>1.3 = the camera goes towards it), largest
    cuts   cuts it appears in"""
    n, h, w = grey.shape
    yy, xx = np.mgrid[:h, :w]
    cen, shp, brt, by_cut = [], [], [], {}
    for k, m in frames.items():
        if m.sum() < 3:
            continue
        cy, cx = yy[m].mean() / h - 0.5, xx[m].mean() / w - 0.5
        cen.append(1 - min(1.0, np.hypot(cx, cy) / np.hypot(0.5, 0.5)))
        s = sharpness(grey[k])
        shp.append(s[m].mean() / max(s.mean(), 1e-6))
        brt.append(grey[k][m].mean() / max(grey[k].mean(), 1e-6))
        by_cut.setdefault(int(who[k]), []).append((k, m.mean()))
    grows = 1.0
    for v in by_cut.values():
        if len(v) >= 3:
            v.sort()
            a = np.mean([x for _, x in v[: max(1, len(v) // 3)]])
            b = np.mean([x for _, x in v[-max(1, len(v) // 3):]])
            grows = max(grows, b / max(a, 1e-6))
    return {"seen": round(len(cen) / max(n, 1), 2), "centre": round(float(max(cen, default=0)), 2),
            "sharp": round(float(np.median(shp)) if shp else 0.0, 2), "bright": round(float(np.median(brt)) if brt else 0.0, 2),
            "grows": round(float(grows), 2), "cuts": sorted(by_cut)}
