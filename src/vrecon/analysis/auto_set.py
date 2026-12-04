"""A set without anyone drawing it: surfaces from the measured depth of a few film frames.

Frames are taken one after the other, each adds only what the ones before did not show. A surface is cut where the depth
jumps; behind every cut a strip of background goes on, so that no hole opens when the camera moves a little. People are
taken out and what is behind them is filled in. Sky is left out (scene/stage_skin.py paints it).
"""
from __future__ import annotations

import cv2
import numpy as np


def fill(d, ok):
    """Values where ok is False from their surroundings (d: 1 / depth, which is straight on flat surfaces)."""
    if ok.all() or not ok.any():
        return d
    a, w = [np.where(ok, d, 0).astype(np.float32)], [ok.astype(np.float32)]
    while min(a[-1].shape) > 4:
        s = (max(1, a[-1].shape[1] // 2), max(1, a[-1].shape[0] // 2))
        a.append(cv2.resize(a[-1], s, interpolation=cv2.INTER_AREA))
        w.append(cv2.resize(w[-1], s, interpolation=cv2.INTER_AREA))
    x = a[-1] / np.maximum(w[-1], 1e-6)
    x[w[-1] < 1e-6] = x[w[-1] >= 1e-6].mean()
    for p, q in zip(a[-2::-1], w[-2::-1]):
        up = cv2.resize(x, p.shape[::-1], interpolation=cv2.INTER_LINEAR)
        x = np.where(q > 0.999, p, p + (1 - q) * up)
    out = np.where(ok, d, x).astype(np.float32)
    for _ in range(60):  # no steps left in what was filled
        out = np.where(ok, d, cv2.blur(out, (5, 5)))
    return out


def jumps(d, slack=0.05):
    """[h, w] bool: the depth jumps next to this pixel, more than the slope around it explains."""
    J = np.zeros(d.shape, bool)
    for ax in (0, 1):
        g = np.abs(np.diff(d, axis=ax, append=np.take(d, [-1], ax)))
        slope = cv2.medianBlur(g.astype(np.float32), 5)
        j = g > 3 * slope + slack * d
        J |= j | np.roll(j, 1, ax)
    return J


def sharpen(d, r=3):
    """Soft steps become sharp ones: every pixel of the ramp goes to the nearer or the farther side."""
    k = np.ones((2 * r + 1,) * 2, np.uint8)
    lo, hi = cv2.erode(d, k), cv2.dilate(d, k)
    bend = np.abs(d - 0.5 * (lo + hi)) < 0.5 * (hi - lo) + 1  # everything inside the range
    mid = cv2.blur(d, (2 * r + 1,) * 2)
    near = np.abs(cv2.Laplacian(mid, cv2.CV_32F, ksize=5)) / 16
    steep = cv2.dilate((near > 0.012 * d).astype(np.uint8), k) > 0
    return np.where(steep & bend & (hi > 1.1 * lo), np.where(d - lo < hi - d, lo, hi), d).astype(np.float32)


def mesh(d, use, uv, cam, f, size):
    """Vertices (world), quads and map positions of the cells in use; uv [h, w, 2] film pixels."""
    h, w = d.shape
    ray = np.stack([(uv[..., 0] - size[0] / 2) / f, -(uv[..., 1] - size[1] / 2) / f, -np.ones((h, w))], -1)
    X = (ray / np.maximum(d, 1e-5)[..., None]) @ cam[:3, :3].T + cam[:3, 3]
    i = np.arange(h * w).reshape(h, w)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1)[use]
    at, q = np.unique(q, return_inverse=True)
    gx, gy = np.meshgrid(np.arange(w) / (w - 1), 1 - np.arange(h) / (h - 1))
    return X.reshape(-1, 3)[at].astype(np.float32), q.reshape(-1, 4), np.stack([gx, gy], -1).reshape(-1, 2)[at].astype(np.float32)


def build(depth, uv, people, sky, cams, f, size, most=8, reach=14):
    """depth [n,h,w] along the camera, uv [h,w,2] film pixels, people/sky [n,h,w] bool, cams [n,4,4] of those frames.
    Returns [(vertices, quads, map)] (the surfaces, and after each its strips of background), and the frame of each."""
    n, h, w = depth.shape
    D, J, free = [], [], []
    for z, p, s in zip(depth, people, sky):
        p = cv2.dilate(p.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
        s = s & ~p
        d = (1 / np.maximum(z, 0.05)).astype(np.float32)
        d = sharpen(fill(d, ~p & ~s))
        D.append(d), J.append(jumps(d)), free.append(~s)
    seen, out, of = [], [], []

    def covered(k):
        """Which pixels of frame k the surfaces of the frames taken already show."""
        c = np.zeros((h, w), bool)
        ray = np.stack([(uv[..., 0] - size[0] / 2) / f, -(uv[..., 1] - size[1] / 2) / f, -np.ones((h, w))], -1)
        X = (ray / D[k][..., None]) @ cams[k][:3, :3].T + cams[k][:3, 3]
        du, dv = (uv[0, -1, 0] - uv[0, 0, 0]) / (w - 1), (uv[-1, 0, 1] - uv[0, 0, 1]) / (h - 1)
        for j in seen:
            q = (X - cams[j][:3, 3]) @ cams[j][:3, :3]
            z = np.maximum(-q[..., 2], 1e-3)
            x = ((q[..., 0] / z * f + size[0] / 2 - uv[0, 0, 0]) / du)
            y = ((-q[..., 1] / z * f + size[1] / 2 - uv[0, 0, 1]) / dv)
            inn = (q[..., 2] < -0.05) & (x > -1.5) & (x < w + 0.5) & (y > -1.5) & (y < h + 0.5)
            xi, yi = np.clip(x, 0, w - 1).astype(int), np.clip(y, 0, h - 1).astype(int)
            c |= inn & (np.abs(D[j][yi, xi] * z - 1) < 0.12) | inn & (D[j][yi, xi] * z < 0.88)
        return c

    cover = [np.zeros((h, w), bool)] * n
    while len(seen) < most:
        new = [(free[k] & ~cover[k]).mean() if k not in seen else 0 for k in range(n)]
        if seen and max(new) < 0.015:
            break
        k = int(np.argmax(new)) if seen else n // 2
        todo = cv2.dilate((free[k] & ~cover[k]).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        cut = J[k]
        cell = lambda a, all_=True: (a[:-1, :-1] & a[1:, :-1] & a[1:, 1:] & a[:-1, 1:]) if all_ else (a[:-1, :-1] | a[1:, :-1] | a[1:, 1:] | a[:-1, 1:])
        d = D[k]
        c4 = np.stack([d[:-1, :-1], d[1:, :-1], d[1:, 1:], d[:-1, 1:]])
        torn = cell(cut, False) & (c4.max(0) > 1.06 * c4.min(0))
        ok = cell(free[k]) & cell(todo)
        out.append(mesh(d, ok & ~torn, uv, cams[k], f, size)), of.append(k)
        far = cv2.erode(np.where(free[k], d, d.min()), np.ones((2 * reach + 1,) * 2, np.uint8))
        far = cv2.GaussianBlur(far, (0, 0), reach / 2)
        zone = cv2.dilate(torn.astype(np.uint8), np.ones((2 * reach + 1,) * 2, np.uint8)) > 0
        back = np.minimum(far, d) * 0.985
        # and it goes on past the rim of the picture
        p = reach
        grid = lambda a: np.pad(a, p, mode="edge")
        big = np.stack([uv[0, 0, j] + (uv[-1, -1, j] - uv[0, 0, j]) * g for j, g in
                        enumerate(np.meshgrid((np.arange(w + 2 * p) - p) / (w - 1), (np.arange(h + 2 * p) - p) / (h - 1)))], -1)
        rim = np.ones((h + 2 * p - 1, w + 2 * p - 1), bool)
        rim[p + 1:-p - 1, p + 1:-p - 1] = False
        use = np.pad(ok & zone, p) | rim & np.pad(cell(free[k]), p, mode="edge")
        if use.any():
            out.append(mesh(grid(back), use, big, cams[k], f, size)), of.append(k)
        seen.append(k)
        cover = [covered(j) if j not in seen else cover[j] for j in range(n)]
    near = [cv2.dilate(np.where(a, d, 0).astype(np.float32), np.ones((5, 5), np.uint8)) for d, a in zip(D, free)]

    def carve(V, Q, U):
        """Without what the film looks through: frames that see something clearly farther at that spot."""
        through, there = np.zeros(len(V)), np.zeros(len(V))
        for k in range(n):
            q = (V - cams[k][:3, 3]) @ cams[k][:3, :3]
            z = np.maximum(-q[:, 2], 1e-3)
            x = (q[:, 0] / z * f + size[0] / 2 - uv[0, 0, 0]) / (uv[0, -1, 0] - uv[0, 0, 0]) * (w - 1)
            y = (-q[:, 1] / z * f + size[1] / 2 - uv[0, 0, 1]) / (uv[-1, 0, 1] - uv[0, 0, 1]) * (h - 1)
            inn = (q[:, 2] < -0.05) & (x > 0) & (x < w - 1) & (y > 0) & (y < h - 1)
            s = near[k][np.clip(y, 0, h - 1).round().astype(int), np.clip(x, 0, w - 1).round().astype(int)] * z
            through += inn & (s < 0.85)
            there += inn & (s >= 0.85) & (s < 1.15)
        bad = (through >= 2) & (through > 0.5 * there)
        Q = Q[~bad[Q].any(1)]
        at, q = np.unique(Q, return_inverse=True)
        return V[at], q.reshape(-1, 4), U[at]

    out = [carve(*o) for o in out]
    keep = [i for i, o in enumerate(out) if len(o[1])]
    return [out[i] for i in keep], [of[i] for i in keep]
