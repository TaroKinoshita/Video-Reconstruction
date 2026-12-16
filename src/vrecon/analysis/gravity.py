"""Which way is up, from several clues weighed by how far each can be trusted (after MAVE's gravity estimate).

Clues and their spread (degrees, MAVE's values):
  camera   the camera's own up (films are mostly shot level)                   CAMERA = 10
  floor    the floor plane's normal; FLOOR_TWO = 3 when the plane fitted to its two halves agrees, else FLOOR = 5
  walls    walls stand upright: up is at right angles to each wall's normal     WALL = 3 (each wall)
  bodies   people standing straight (hips and knees over STRAIGHT degrees, ankles inside the picture): the median
           of their ankle -> shoulder directions                                BODY = 4
The estimate is the unit vector that best fits all clues together (each weighted 1 / spread^2). A clue further than
OUTLIER times its spread from the joint estimate is left out and the estimate made again: one wrong plane (a
plain floor measured warped, a slanted roof taken for a wall) does not pull the rest along.
"""
from __future__ import annotations

import numpy as np

CAMERA, FLOOR, FLOOR_TWO, WALL, BODY = 10.0, 5.0, 3.0, 3.0, 4.0
STRAIGHT, OUTLIER = 155.0, 3.0
WALL_TILT = 20.0  # a plane counts as a wall when its normal is within this of level (by the camera's up)
WALL_SHARE, WALL_MAX = 0.03, 4  # a wall holds at least this share of the wall points; at most this many walls


def _unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-12)


def _angle(u, v) -> float:
    return float(np.degrees(np.arccos(np.clip(abs(_unit(u) @ _unit(v)), -1, 1))))


def _joint(a, b, c) -> float:
    """Angle at b, degrees."""
    u, v = _unit(np.asarray(a) - b), _unit(np.asarray(c) - b)
    return float(np.degrees(np.arccos(np.clip(u @ v, -1, 1))))


def standing(K3, K2=None, size=None) -> bool:
    """MHR70 keypoints: hips (shoulder-hip-knee) and knees (hip-knee-ankle) straight on both sides; with 2D keypoints
    and the picture size [W, H], both ankles inside the picture."""
    K3 = np.asarray(K3, float)
    for s, h, k, a in ((5, 9, 11, 13), (6, 10, 12, 14)):
        if _joint(K3[s], K3[h], K3[k]) < STRAIGHT or _joint(K3[h], K3[k], K3[a]) < STRAIGHT:
            return False
    if K2 is not None and size is not None:
        K2 = np.asarray(K2, float)
        W, H = size
        for a in (13, 14):
            if not (0 <= K2[a, 0] < W and 0 <= K2[a, 1] < H):
                return False
    return True


def walls(P: np.ndarray, up: np.ndarray, seed: int = 0, tries: int = 600) -> list[np.ndarray]:
    """Normals of the upright planes among wall points P (RANSAC, one plane at a time, its points taken away)."""
    rng = np.random.default_rng(seed)
    P = P[rng.permutation(len(P))[:30000]]
    if len(P) < 300:
        return []
    up = _unit(up)
    tol = 0.01 * np.median(np.linalg.norm(P - np.median(P, 0), axis=1)) + 1e-6
    need, out, left = WALL_SHARE * len(P), [], P
    for _ in range(WALL_MAX):
        if len(left) < need:
            break
        best, keep = None, None
        for _ in range(tries):
            a, b, c = left[rng.choice(len(left), 3, replace=False)]
            n = np.cross(b - a, c - a)
            if np.linalg.norm(n) < 1e-12:
                continue
            n = _unit(n)
            if abs(n @ up) > np.sin(np.radians(WALL_TILT)):
                continue
            on = np.abs((left - a) @ n) < tol
            if best is None or on.sum() > keep.sum():
                best, keep = n, on
        if best is None or keep.sum() < need:
            break
        Q = left[keep]
        n = np.linalg.svd(Q - Q.mean(0), full_matrices=False)[2][-1]
        out.append(_unit(n))
        left = left[~keep]
    return out


def floor_agrees(Q: np.ndarray, n: np.ndarray) -> bool:
    """The floor's inlier points Q split in two halves (along their longest spread): do the halves' planes agree
    within FLOOR_TWO degrees?"""
    if len(Q) < 200:
        return False
    c = Q.mean(0)
    d = np.linalg.svd(Q - c, full_matrices=False)[2][0]
    s = (Q - c) @ d
    ns = []
    for half in (Q[s < 0], Q[s >= 0]):
        if len(half) < 100:
            return False
        m = np.linalg.svd(half - half.mean(0), full_matrices=False)[2][-1]
        ns.append(m)
    return _angle(ns[0], ns[1]) < FLOOR_TWO


def fuse(camera_up, floor=None, floor_two=False, wall_normals=(), body_ups=()):
    """(up, report). floor: the floor's normal or None; body_ups: ankle -> shoulder directions of standing people."""
    cam = _unit(camera_up)
    clues = [("camera", "along", cam, CAMERA)]
    if floor is not None:
        f = _unit(floor) * np.sign(_unit(floor) @ cam or 1)
        clues.append(("floor", "along", f, FLOOR_TWO if floor_two else FLOOR))
    for i, n in enumerate(wall_normals):
        clues.append((f"wall{i}", "across", _unit(n), WALL))
    if len(body_ups) >= 3:
        b = np.median(np.array([_unit(v) for v in body_ups]), 0)
        clues.append(("bodies", "along", _unit(b) * np.sign(_unit(b) @ cam or 1), BODY))
    used = list(clues)
    for _ in range(4):
        u = _solve(used, cam)
        off = [(c, _miss(c, u)) for c in used]
        bad = [c for c, m in off if m > OUTLIER * c[3] and c[0] != "camera"]
        if not bad:
            break
        worst = max(bad, key=lambda c: _miss(c, u) / c[3])
        used = [c for c in used if c is not worst]
    u = _solve(used, cam)
    rep = {"up": [round(float(x), 5) for x in u],
           "clues": {c[0]: {"spread_deg": c[3], "off_deg": round(_miss(c, u), 2), "used": any(c is k for k in used)} for c in clues}}
    return u, rep


def _miss(c, u) -> float:
    name, kind, v, s = c
    return _angle(u, v) if kind == "along" else abs(90.0 - _angle(u, v))


def _solve(clues, start):
    """Minimise sum over 'along' clues w |u - v|^2 + over 'across' clues w (u.v)^2 on the unit sphere (a few
    fixed-point steps from the camera's up)."""
    u = _unit(start)
    for _ in range(20):
        M, b = np.zeros((3, 3)), np.zeros(3)
        for _, kind, v, s in clues:
            w = 1.0 / np.radians(s) ** 2
            if kind == "along":
                M += w * np.eye(3)
                b += w * v
            else:
                M += w * np.outer(v, v)
        lam = np.linalg.eigvalsh(M).max()  # u = argmin u'Mu - 2b'u on |u| = 1: shift to keep it a contraction
        u_new = _unit(np.linalg.solve(M + lam * np.eye(3), b + lam * u))
        if np.linalg.norm(u_new - u) < 1e-9:
            break
        u = u_new
    return u
