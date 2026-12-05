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


def cues(frames: dict, grey: np.ndarray, who: np.ndarray, person: np.ndarray | None = None) -> dict:
    """frames {k: mask [h,w]}, grey [n,h,w] 0-255, who [n] cut of each frame. Returns, rounded:
    seen   share of all frames where the thing is visible
    centre how close it comes to the middle of the picture (1 = middle, 0 = corner), best frame
    sharp  detail inside it against the whole frame (>1 = sharper than average: in focus), median
    bright brightness inside it against the frame (>1 = lit more than the rest), median
    grows  how much bigger it gets from the start to the end of a cut (>1.3 = the camera goes towards it), largest
    touch  share of its frames where it meets a person in the picture (within 4 % of the width): held, beside, or behind;
           measured in the picture, not in depth, because people's depth is the least sure measurement
    eye    a measured salience suggestion 1-3 from the cues above (see salience_hint), for the LLM to start from
    cuts   cuts it appears in"""
    n, h, w = grey.shape
    yy, xx = np.mgrid[:h, :w]
    cen, shp, brt, tch, by_cut = [], [], [], [], {}
    near = None
    if person is not None:
        r = max(1, int(0.04 * w))
        near = np.stack([cv2.dilate(q.astype(np.uint8), np.ones((2 * r + 1, 2 * r + 1), np.uint8)) > 0 for q in person])
    for k, m in frames.items():
        if m.sum() < 3:
            continue
        cy, cx = yy[m].mean() / h - 0.5, xx[m].mean() / w - 0.5
        cen.append(1 - min(1.0, np.hypot(cx, cy) / np.hypot(0.5, 0.5)))
        s = sharpness(grey[k])
        shp.append(s[m].mean() / max(s.mean(), 1e-6))
        brt.append(grey[k][m].mean() / max(grey[k].mean(), 1e-6))
        by_cut.setdefault(int(who[k]), []).append((k, m.mean()))
        if near is not None:
            tch.append(bool((m & near[k]).any()))
    grows = 1.0
    for v in by_cut.values():
        if len(v) >= 3:
            v.sort()
            a = np.mean([x for _, x in v[: max(1, len(v) // 3)]])
            b = np.mean([x for _, x in v[-max(1, len(v) // 3):]])
            grows = max(grows, b / max(a, 1e-6))
    out = {"seen": round(len(cen) / max(n, 1), 2), "centre": round(float(max(cen, default=0)), 2),
            "sharp": round(float(np.median(shp)) if shp else 0.0, 2), "bright": round(float(np.median(brt)) if brt else 0.0, 2),
            "grows": round(float(grows), 2),
           "touch": round(float(np.mean(tch)) if tch else 0.0, 2), "cuts": sorted(by_cut)}
    out["eye"] = salience_hint(out)
    return out


def salience_hint(c: dict) -> int:
    """1-3 from the measured cues: one point each for in focus (sharp > 1.2), lit (bright > 1.1), near the middle
    (centre > 0.7), the camera going towards it (grows > 1.3), seen most of the time (seen > 0.5), beside people
    (touch > 0.5). 3+ points: 1, 1-2 points: 2, none: 3. Dark (bright < 0.5) and soft (sharp < 0.7) together: 3.
    Seen in under a tenth of the frames: at best 2 (a glimpse is not where the film looks).
    touch counts things behind a person in the picture too: it says "where the action is", not "held"."""
    if c["bright"] < 0.5 and c["sharp"] < 0.7:
        return 3
    pts = (c["sharp"] > 1.2) + (c["bright"] > 1.1) + (c["centre"] > 0.7) + (c["grows"] > 1.3) + (c["seen"] > 0.5) + (c.get("touch", 0) > 0.5)
    best = 1 if c["seen"] >= 0.1 else 2
    return max(best, 1 if pts >= 3 else 2 if pts else 3)
