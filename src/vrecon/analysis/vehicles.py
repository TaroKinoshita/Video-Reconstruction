"""Vehicles of a cut: parked or moving, their size and their way, from tracked masks and the film's depth. Follows
MAVE's code/pipeline/observe/perception/fuse/tools/vehicles.py rule for rule (numbers there); pure numpy.

  split    a track is cut where its mask jumps between consecutive seen frames: centre by more than SPLIT_MOVE of the
           picture's width, or area by more than SPLIT_AREA times (the tracker handed the id to another vehicle);
  seen     per sampled frame, the film's points inside the mask, the far tail (beyond the FAR_TAIL percentile of
           distance from the camera: depth bleeding past the outline) left out;
  moving   the median centre of the last third of the frames stands apart from the first third's by more than
           max(MIN_NET m, NOISE_X times the centre's jitter about its 5-sample running median); no step of the
           3-sample running median carries more than JUMP_SHARE of that move (one jump is a tracking slip); at least
           MIN_KEYS frames;
  body     width (median per-frame 5-95 % spread across the heading), length (along it), height (95th percentile above the
           ground), clamped to WIDTH, LENGTH, HEIGHT; a parked car's heading is its footprint's long axis;
  centre   the footprint's centre: the seen surface's middle, pushed half a width away from the camera;
  path     moving: centres median-filtered (5) and smoothed (1 sample), heading from the smoothed motion where it is at
           least MIN_SPEED m/s and held where slower, never turning more than 90 degrees between samples (a car's length
           has two ends), smoothed (1.5 samples).
"""
from __future__ import annotations

import math

import numpy as np

MIN_NET, NOISE_X, JUMP_SHARE, MIN_KEYS, MIN_SPEED = 3.0, 3.0, 0.5, 4, 1.0
CAR = (1.85, 4.5, 1.5)  # width, length, height (m) of a usual car
WIDTH, LENGTH, HEIGHT = (1.6, 2.6), (3.5, 12.0), (1.2, 3.5)
SPLIT_MOVE, SPLIT_AREA, FAR_TAIL, MIN_POINTS = 0.25, 4.0, 85, 15


def split(frames: list[int], centres: list, areas: list) -> list[list[int]]:
    """Indices of the pieces of one track (centres as shares of the picture's width, areas in pixels)."""
    pieces, cur = [], [0] if frames else []
    for i in range(1, len(frames)):
        (x0, y0), (x1, y1) = centres[i - 1], centres[i]
        r = areas[i] / max(areas[i - 1], 1e-9)
        if math.hypot(x1 - x0, y1 - y0) > SPLIT_MOVE or not 1 / SPLIT_AREA <= r <= SPLIT_AREA:
            pieces.append(cur)
            cur = []
        cur.append(i)
    if cur:
        pieces.append(cur)
    return pieces


def seen_points(P: np.ndarray, eye: np.ndarray) -> np.ndarray | None:
    """A vehicle's seen points at one frame, the far tail left out; None when too few."""
    P = P[np.isfinite(P).all(1)]
    if len(P) < MIN_POINTS:
        return None
    d = np.linalg.norm(P - eye, axis=1)
    return P[d <= np.percentile(d, FAR_TAIL)]


def _running_median(X: np.ndarray, k: int) -> np.ndarray:
    h = k // 2
    Xp = np.concatenate([np.repeat(X[:1], h, 0), X, np.repeat(X[-1:], h, 0)])
    return np.stack([np.median(Xp[i:i + k], 0) for i in range(len(X))])


def _gauss(X: np.ndarray, sigma: float) -> np.ndarray:
    if sigma <= 0 or len(X) < 2:
        return X.copy()
    r = int(math.ceil(4 * sigma))
    w = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    w /= w.sum()
    Xp = np.concatenate([np.repeat(X[:1], r, 0), X, np.repeat(X[-1:], r, 0)])
    return np.stack([np.tensordot(w, Xp[i:i + 2 * r + 1], 1) for i in range(len(X))])


def moving(C: np.ndarray) -> tuple[bool, dict]:
    """Is the vehicle driving? C [N,3] centres of its seen points, in time order. And the numbers behind it."""
    n = len(C)
    if n < 2:
        return False, {"keys": n}
    third = max(1, n // 3)
    net = float(np.linalg.norm(np.median(C[-third:], 0) - np.median(C[:third], 0)))
    noise = float(np.median(np.linalg.norm(C - _running_median(C, 5), axis=1)))
    steps = np.linalg.norm(np.diff(_running_median(C, 3), axis=0), axis=1)
    jump = float(steps.max() / max(net, 1e-6)) if len(steps) else 0.0
    ok = net > max(MIN_NET, NOISE_X * noise) and jump < JUMP_SHARE and n >= MIN_KEYS
    return bool(ok), {"net_m": round(net, 2), "noise_m": round(noise, 3), "jump_share": round(jump, 2), "keys": n}


def _spread(x: np.ndarray) -> float:
    """5-95 % spread (MAVE takes min to max: our depth leaves a few stray points along the line of sight)."""
    return float(np.subtract(*np.percentile(x, [95, 5])))


def body(seen: list[np.ndarray], heading: float | None, ground: float = 0.0) -> dict:
    """Width, length, height and heading (rad, of the length) from the seen points per frame."""
    allp = np.concatenate(seen)
    height = float(np.clip(np.percentile(allp[:, 2], 95) - ground, *HEIGHT))
    if heading is None:  # parked: the footprint's long axis
        xy = allp[:, :2] - allp[:, :2].mean(0)
        _, v = np.linalg.eigh(np.cov(xy.T))
        heading = math.atan2(v[1, 1], v[0, 1])
    a = np.array([math.cos(heading), math.sin(heading)])
    s = np.array([-a[1], a[0]])
    length = float(np.clip(_spread(allp[:, :2] @ a) if len(seen) == 1 else np.median([_spread(p[:, :2] @ a) for p in seen]), *LENGTH))
    width = float(np.clip(np.median([_spread(p[:, :2] @ s) for p in seen]), *WIDTH))
    return {"size": [round(width, 2), round(length, 2), round(height, 2)], "heading": heading}


def centre(P: np.ndarray, eye: np.ndarray, width: float) -> np.ndarray:
    """The footprint's centre: the seen surface's middle, pushed half a width away from the camera."""
    mid = np.median(P, 0)
    away = mid[:2] - eye[:2]
    away /= max(np.linalg.norm(away), 1e-6)
    return mid[:2] + away * width / 2


def steady(t: np.ndarray, xy: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """Smoothed footprint centres, heading per sample and overall (t in seconds)."""
    if len(xy) < 3:
        step = xy[-1] - xy[0]
        h = math.atan2(step[1], step[0])
        return xy, np.full(len(xy), h), h
    S = _gauss(_running_median(xy, 5), 1.0)
    v = np.gradient(S, t, axis=0)
    fast = np.linalg.norm(v, axis=1) >= MIN_SPEED
    overall = np.median(v[fast], 0) if fast.any() else S[-1] - S[0]
    h0 = math.atan2(overall[1], overall[0])
    hs, prev = [], h0
    for i in range(len(S)):
        cur = math.atan2(v[i, 1], v[i, 0]) if fast[i] else prev
        turn = (cur - prev + math.pi) % (2 * math.pi) - math.pi
        if abs(turn) > math.pi / 2:
            turn -= math.copysign(math.pi, turn)
        prev += turn
        hs.append(prev)
    return S, _gauss(np.array(hs)[:, None], 1.5)[:, 0], h0


def describe(t: np.ndarray, seen: list[np.ndarray], eyes: np.ndarray, fps: float) -> dict:
    """Everything the scene needs of one vehicle track: frames t, seen points and camera place per frame."""
    C = np.array([np.median(p, 0) for p in seen])
    go, why = moving(C)
    if go and len(seen) >= 2:
        first = body(seen, None)
        xy = np.array([centre(p, e, first["size"][0]) for p, e in zip(seen, eyes)])
        S, hs, h = steady(np.asarray(t, float) / fps, xy)
        shape = body(seen, h)
        path = [[int(f), round(float(x), 3), round(float(y), 3), 0.0, round(float(a), 4)] for f, (x, y), a in zip(t, S, hs)]
        return {"moving": True, "why": why, "size": shape["size"], "path": path}
    shape = body(seen, None)
    i = int(np.argmax([len(p) for p in seen]))
    x, y = centre(seen[i], eyes[i], shape["size"][0])
    return {"moving": False, "why": why, "size": shape["size"],
            "path": [[int(t[i]), round(float(x), 3), round(float(y), 3), 0.0, round(shape["heading"], 4)]]}
