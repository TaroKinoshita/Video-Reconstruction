"""A smooth camera path through noisy camera samples.

Cameras are measured on some frames only; joining them by straight lines changes the speed at every sample, which is
seen as a stutter. Here a natural cubic smoothing spline goes through them (Reinsch), and how much it smooths is
chosen by how well each sample is predicted by the others (generalized cross validation): a steady pan becomes steady,
a real turn stays.
"""
from __future__ import annotations

import numpy as np


def _matrices(t):
    n, h = len(t), np.diff(t)
    Q, R = np.zeros((n, n - 2)), np.zeros((n - 2, n - 2))
    for j in range(n - 2):
        Q[j:j + 3, j] = 1 / h[j], -1 / h[j] - 1 / h[j + 1], 1 / h[j + 1]
        R[j, j] = (h[j] + h[j + 1]) / 3
        if j < n - 3:
            R[j, j + 1] = R[j + 1, j] = h[j + 1] / 6
    return Q, R, h


def spline(t, Y, at, least=0.0):
    """Smoothing spline through Y [N,D] at times t, read at times `at`. least: lowest smoothing, in sample steps."""
    t, Y, at = np.asarray(t, float), np.asarray(Y, float), np.asarray(at, float)
    n = len(t)
    if n < 5:
        return np.stack([np.interp(at, t, y) for y in Y.T], 1)
    Q, R, h = _matrices(t)
    K = Q @ np.linalg.solve(R, Q.T)
    w, U = np.linalg.eigh((K + K.T) / 2)
    w, Z = np.maximum(w, 0), U.T @ Y
    step = np.median(h)
    best = None
    for c in np.geomspace(max(least, 0.05), 3.0, 14):  # smoothing length in sample steps
        lam = (c * step) ** 4 / step
        s = 1 / (1 + lam * w)
        gcv = (((1 - s)[:, None] * Z) ** 2).sum() / max(n - 1.3 * s.sum(), 0.3) ** 2
        if best is None or gcv < best[0]:
            best = (gcv, s)
    g = U @ (best[1][:, None] * Z)
    m = np.zeros_like(g)  # second derivatives
    m[1:-1] = np.linalg.solve(R, Q.T @ g)
    j = np.clip(np.searchsorted(t, at, "right") - 1, 0, n - 2)
    a, b, hh = ((t[j + 1] - at) / h[j])[:, None], ((at - t[j]) / h[j])[:, None], h[j][:, None]
    return a * g[j] + b * g[j + 1] + ((a**3 - a) * m[j] + (b**3 - b) * m[j + 1]) * hh**2 / 6


def quats(R):
    """Rotation matrices [N,3,3] -> quaternions (w, x, y, z) without sign flips."""
    q = []
    for r in R:
        K = np.array([[r[0, 0] - r[1, 1] - r[2, 2], 0, 0, 0], [r[0, 1] + r[1, 0], r[1, 1] - r[0, 0] - r[2, 2], 0, 0],
                      [r[0, 2] + r[2, 0], r[1, 2] + r[2, 1], r[2, 2] - r[0, 0] - r[1, 1], 0],
                      [r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1], np.trace(r)]]) / 3
        v = np.linalg.eigh(K)[1][:, -1]
        v = v[[3, 0, 1, 2]]
        q.append(-v if q and q[-1] @ v < 0 else v)
    return np.array(q)


def rots(q):
    w, x, y, z = (q / np.linalg.norm(q, axis=1, keepdims=True)).T
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y), 2 * (x * y + w * z), 1 - 2 * (x * x + z * z),
                     2 * (y * z - w * x), 2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], 1).reshape(-1, 3, 3)


def smooth(M, knots=None):
    """Camera matrices for every frame [N,4,4], measured at the frames `knots` (default: how stage_shots samples)."""
    n = len(M)
    if n < 6:
        return M
    if knots is None:
        knots = np.unique(np.linspace(0, n - 1, 30, dtype=int)) if n > 30 else np.arange(n)
    out, at = M.copy(), np.arange(n)
    out[:, :3, 3] = spline(knots, M[knots, :3, 3], at, 0.5)
    out[:, :3, :3] = rots(spline(knots, quats(M[:, :3, :3])[knots], at, 0.5))
    return out
