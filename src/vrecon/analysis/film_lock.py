"""Hold cameras and people to the film, frame by frame.

Body estimates and camera estimates are right on average but shake by some pixels, and smoothing takes away real small
motion (the bob of a step, a hand-held camera). Optical flow sees exactly that small motion but drifts. So: slow part from
the estimates, fast part from the flow. All images: grey uint8, cv2 pixel coordinates.
"""
from __future__ import annotations

import cv2
import numpy as np

LK = dict(winSize=(21, 21), maxLevel=4)


def flow(a, b, p):
    """Points p [N,2] of picture a found in picture b, and which are sure (the way back ends where it began)."""
    p = p.astype(np.float32).reshape(-1, 1, 2)
    q, s, _ = cv2.calcOpticalFlowPyrLK(a, b, p, None, **LK)
    r, s2, _ = cv2.calcOpticalFlowPyrLK(b, a, q, None, **LK)
    return q[:, 0], (s[:, 0] > 0) & (s2[:, 0] > 0) & (np.linalg.norm(r - p, axis=2)[:, 0] < 0.5)


def follow(grey, mask, ts, trunk):
    """Picture path of the hips at the samples ts. trunk [n,4,2]: shoulders, then hips, as estimated at those frames.
    mask(t) -> [H,W] bool, the person. Returns [n,2]: estimates' slow path + the flow's motion of the trunk."""
    ts, trunk = np.asarray(ts), np.asarray(trunk, float)
    hip = trunk[:, 2:].mean(1)
    every = np.arange(ts[0], ts[-1] + 1)
    J = np.stack([np.interp(every, ts, trunk.reshape(len(ts), 8)[:, i]) for i in range(8)], 1).reshape(-1, 4, 2)
    at, go, whole = np.zeros((len(every), 2)), np.zeros(len(every), int), 0
    for i in range(len(every) - 1):
        t, c = every[i], J[i]
        lo, hi = c.min(0), c.max(0)
        pad = 0.25 * max(hi - lo) + 2
        box = np.zeros(grey[t].shape, np.uint8)
        x0, y0, x1, y1 = np.r_[lo - pad, hi + pad].round().astype(int)
        box[max(y0, 0):max(y1, 0), max(x0, 0):max(x1, 0)] = 1
        box = cv2.erode((box & mask(t)).astype(np.uint8), np.ones((3, 3)))
        p = cv2.goodFeaturesToTrack(grey[t], 150, 0.01, 3, mask=box) if box.sum() > 40 else None
        move = None
        if p is not None and len(p) >= 8:
            q, ok = flow(grey[t], grey[t + 1], p[:, 0])
            if ok.sum() >= 6:
                A, _ = cv2.estimateAffinePartial2D(p[ok, 0], q[ok], ransacReprojThreshold=1.5)
                h = c[2:].mean(0)
                if A is not None and abs(np.hypot(A[0, 0], A[1, 0]) - 1) < 0.2:
                    move = A[:, :2] @ h + A[:, 2] - h
        whole += move is None
        go[i + 1] = whole
        at[i + 1] = at[i] + (move if move is not None else 0)
    s, piece, out = at[ts - ts[0]], go[ts - ts[0]], hip.copy()
    for k in np.unique(piece):
        i = np.flatnonzero(piece == k)
        if len(i) < 5:
            continue
        r = hip[i] - s[i]  # drift of the flow + noise of the estimates: keep only what is slow
        m = np.array([np.median(r[max(0, j - 2):j + 3], 0) for j in range(len(i))])
        w = np.exp(-0.5 * ((ts[i][:, None] - ts[i][None]) / (2.0 * np.median(np.diff(ts)))) ** 2)
        fit = []  # a local line, so that a steady drift is kept at the ends too
        for j in range(len(i)):
            X = np.c_[np.ones(len(i)), ts[i] - ts[i][j]]
            fit.append(np.linalg.solve(X.T @ (w[j][:, None] * X) + 1e-9 * np.eye(2), X.T @ (w[j][:, None] * m))[0])
        out[i] = s[i] + np.array(fit)
    return out


def background(grey, people, step=12, half=12):
    """Tracks of the standing world: [(middle frame, points [2 half + 1, N, 2])]."""
    n, out = len(grey), []
    half = min(half, (n - 1) // 2)
    for t0 in sorted(set(range(half, n - half, step)) | {half, n - half - 1}):
        free = cv2.erode((~people(t0)).astype(np.uint8), np.ones((15, 15)))
        p = cv2.goodFeaturesToTrack(grey[t0], 400, 0.005, 12, mask=free)
        if p is None:
            continue
        T = np.full((2 * half + 1, len(p), 2), np.nan)
        T[half] = p[:, 0]
        for way in (1, -1):
            q, ok = p[:, 0], np.ones(len(p), bool)
            for k in range(1, half + 1):
                q, o = flow(grey[t0 + way * (k - 1)], grey[t0 + way * k], q)
                ok &= o
                T[half + way * k, ok] = q[ok]
        T = T[:, np.isfinite(T).all((0, 2))]
        if T.shape[1] >= 20:
            out.append((t0, T))
    return out


def misses(C, f, size, tracks):
    """Per frame, how far the standing world is from where the cameras C put it: [N,2] pixels (nan = not seen)."""
    W, H = size
    res = [[] for _ in C]
    for t0, T in tracks:
        half = len(T) // 2
        idx, A = np.arange(t0 - half, t0 + half + 1), []
        for t, x in zip(idx, T):
            R = C[t, :3, :3].T
            P = np.c_[R, -R @ C[t, :3, 3]]
            A += [(x[:, 0] - W / 2)[:, None] / f * P[2] + P[0], -(x[:, 1] - H / 2)[:, None] / f * P[2] + P[1]]
        A = np.stack(A, 1)
        A /= np.linalg.norm(A, axis=2, keepdims=True)
        X = np.linalg.svd(A)[2][:, -1]
        X = X[:, :3] / np.where(np.abs(X[:, 3:]) < 1e-9, 1e-9, X[:, 3:])
        for t, x in zip(idx, T):
            q = (X - C[t, :3, 3]) @ C[t, :3, :3]
            e = x - np.c_[-q[:, 0] / q[:, 2] * f + W / 2, q[:, 1] / q[:, 2] * f + H / 2]
            e = e[np.isfinite(e).all(1)]
            if len(e) >= 12:
                res[t].append(np.median(e, 0))
    return np.array([np.mean(r, 0) if r else [np.nan] * 2 for r in res])


def lock_camera(C, f, size, tracks, rounds=4):
    """Turn every camera by the few pixels it misses the standing world. Returns cameras, typical miss before and after."""
    C = C.copy()
    size_of = lambda e: float(np.nanmean(np.linalg.norm(e, axis=1)))  # noqa: E731
    e = misses(C, f, size, tracks) if tracks else np.full((len(C), 2), np.nan)
    if not np.isfinite(e).any():
        return C, None, None
    first = best = size_of(e)
    for _ in range(rounds):
        D = C.copy()
        for t in np.flatnonzero(np.isfinite(e[:, 0])):
            a, b = 0.8 * np.clip(e[t] / f, -0.03, 0.03)  # the world should be more to the right: turn left
            R, _ = cv2.Rodrigues(np.array([b, a, 0.0]))
            D[t, :3, :3] = C[t, :3, :3] @ R
        e2 = misses(D, f, size, tracks)
        if size_of(e2) > 0.98 * best:
            break
        C, e, best = D, e2, size_of(e2)
    return C, first, best
