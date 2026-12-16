"""Vehicles of a cut: parked or moving, their size and their way, from tracked masks and the film's depth (after MAVE's
code/pipeline/observe/perception/fuse/tools/vehicles.py). Pure numpy.

A track's 3D at a sampled frame is the film's points inside its mask (world, metres). From the frames where it is seen:
  centre      median of the points' middle half by distance (the near face and stray far points left out);
  moving      the centre of the last third stands apart from the first third by more than max(MIN_NET m, NOISE_X
              times the centre's own jitter about its smoothed path), and no single step makes more than JUMP_SHARE of
              that move (a jump is a tracking or depth slip, not driving); at least MIN_KEYS frames;
  size        width, length, height from the points: length along the heading (the points' long axis on the ground
              for a parked car), 5-95 % spreads, clamped to a car's range (CAR_W, CAR_L, CAR_H), the length at least
              LONGER times the width, and never below the usual car's width and length (most cars are seen in part);
  path        moving: centre per frame on the ground (z = 0 under the body), smoothed, heading from the smoothed path
              where it moves at least MIN_SPEED m/s, else the last heading held; parked: one place and heading.
"""
from __future__ import annotations

import numpy as np

MIN_NET, NOISE_X, JUMP_SHARE, MIN_KEYS, MIN_SPEED = 1.0, 3.0, 0.5, 4, 1.0
CAR = (1.85, 4.5, 1.5)  # width, length, height (m) of a usual car
CAR_W, CAR_L, CAR_H, LONGER = (1.4, 2.6), (3.0, 12.0), (1.1, 3.5), 1.6
MIN_POINTS = 40


def centre(P: np.ndarray, eye: np.ndarray) -> np.ndarray | None:
    """Middle of a vehicle's seen points P [M,3] from a camera at eye."""
    if len(P) < MIN_POINTS:
        return None
    d = np.linalg.norm(P - eye, axis=1)
    lo, hi = np.percentile(d, [25, 75])
    return np.median(P[(d >= lo) & (d <= hi)], axis=0)


def _smooth(X: np.ndarray, t: np.ndarray, sigma: float) -> np.ndarray:
    out = np.empty_like(X)
    for i in range(len(X)):
        w = np.exp(-0.5 * ((t - t[i]) / sigma) ** 2)
        out[i] = (w[:, None] * X).sum(0) / w.sum()
    return out


def moving(t: np.ndarray, X: np.ndarray, fps: float) -> tuple[bool, dict]:
    """Is the vehicle driving? t frames, X [N,3] centres. And the numbers behind the decision."""
    n = len(t)
    if n < MIN_KEYS:
        return False, {"keys": n}
    third = max(1, n // 3)
    net = float(np.linalg.norm(X[-third:, :2].mean(0) - X[:third, :2].mean(0)))
    S = _smooth(X, t.astype(float), 0.4 * fps)
    jitter = float(np.median(np.linalg.norm(X[:, :2] - S[:, :2], axis=1)))
    steps = np.linalg.norm(np.diff(X[:, :2], axis=0), axis=1)
    jump = float(steps.max() / max(net, 1e-6))
    ok = net > max(MIN_NET, NOISE_X * jitter) and jump <= JUMP_SHARE
    return bool(ok), {"net_m": round(net, 2), "jitter_m": round(jitter, 3), "largest_step_share": round(jump, 2), "keys": n}


def size(points: list[np.ndarray], heading: float | None) -> list[float]:
    """Width, length, height (m) from all seen points; heading (rad) of the length, or None to take the long axis."""
    P = np.concatenate(points) if points else np.zeros((0, 3))
    if len(P) < MIN_POINTS:
        return list(CAR)
    xy = P[:, :2] - np.median(P[:, :2], 0)
    if heading is None:
        w_, v = np.linalg.eigh(np.cov(xy.T))
        heading = float(np.arctan2(v[1, -1], v[0, -1]))
    a = np.array([np.cos(heading), np.sin(heading)])
    b = np.array([-a[1], a[0]])
    length = float(np.subtract(*np.percentile(xy @ a, [95, 5])))
    width = float(np.subtract(*np.percentile(xy @ b, [95, 5])))
    height = float(np.percentile(P[:, 2], 95))
    width = float(np.clip(max(width, CAR[0]), *CAR_W))  # a car seen in part is not smaller than a usual car
    length = float(np.clip(max(length, LONGER * width, CAR[1]), *CAR_L))
    height = float(np.clip(height, *CAR_H))
    return [round(width, 2), round(length, 2), round(height, 2)]


def long_axis(points: list[np.ndarray]) -> float:
    P = np.concatenate(points)[:, :2]
    _, v = np.linalg.eigh(np.cov((P - P.mean(0)).T))
    return float(np.arctan2(v[1, -1], v[0, -1]))


def path(t: np.ndarray, X: np.ndarray, fps: float) -> list[list[float]]:
    """[[frame, x, y, z, yaw], ...] of a moving vehicle, on the ground, heading along its way (held where slow)."""
    S = _smooth(X, t.astype(float), 0.25 * fps)
    out, yaw = [], None
    for i in range(len(t)):
        j0, j1 = max(0, i - 2), min(len(t) - 1, i + 2)
        v = (S[j1, :2] - S[j0, :2]) / max((t[j1] - t[j0]) / fps, 1e-6)
        if np.linalg.norm(v) >= MIN_SPEED:
            yaw = float(np.arctan2(v[1], v[0]))
        out.append([int(t[i]), *[round(float(x), 3) for x in S[i, :2]], 0.0, yaw])
    first = next((p[4] for p in out if p[4] is not None), 0.0)
    for p in out:  # before it first moves fast enough: the first heading it shows
        if p[4] is None:
            p[4] = first
        p[4] = round(p[4], 4)
    yaws = np.unwrap([p[4] for p in out])
    for p, y in zip(out, yaws):
        p[4] = round(float(y), 4)
    return out


def describe(t: np.ndarray, X: np.ndarray, points: list[np.ndarray], fps: float) -> dict:
    """Everything the scene needs of one vehicle track (frames t, centres X, seen points per frame)."""
    go, why = moving(t, X, fps)
    if go:
        p = path(t, X, fps)
        return {"moving": True, "why": why, "size": size(points, float(np.median([q[4] for q in p]))), "path": p}
    yaw = long_axis(points)
    c = np.median(X, 0)
    return {"moving": False, "why": why, "size": size(points, yaw),
            "path": [[int(t[0]), round(float(c[0]), 3), round(float(c[1]), 3), 0.0, round(yaw, 4)]]}
