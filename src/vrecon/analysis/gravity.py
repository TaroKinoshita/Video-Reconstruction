"""Which way is up, from everything the film shows upright or level: MAVE's solve_gravity and its cues
(code/pipeline/observe/perception/core/whitemodel.py: body_up, ground_up, wall_normals, solve_gravity), rule for rule.

Cues, each optional but the cameras':
  camera   the cameras' mean up                                                   sigma CAMERA = 10 deg
  bodies   ankles -> neck of people standing straight (hips and knees over STRAIGHT deg) with both ankles in the
           picture (below 98 % of its height); at least MIN_BODIES samples; their mean, refined within 25 then 12 deg;
           its roll (the part along the cameras' right) taken out; kept only within BODY_GATE deg of the cameras' up
                                                                                   sigma BODY = 4 deg
  ground   up to 3 planes of ground points (floor, road, grass, ...) within GROUND_GATE deg of the first guess, each
           holding at least max(500, 15 %) of them; their normals weighted by points; sigma GROUND_TWO = 3 deg when
           several planes agree within AGREE deg, else GROUND = 5
  ceiling  the same on ceiling points
  walls    up to 4 planes of points labelled upright (wall, building, house, column, ...), each within WALL_GATE deg of
           upright under the first guess and holding at least a quarter of the biggest one's points: up is at right
           angles to each normal                                                  sigma WALL = 3 deg each
The first guess is the bodies' up, else the cameras'. All cues but the cameras are robust (Cauchy, c = 2 sigma units):
a ramp labelled ground, a slanted facade, a bent person drop out. Where people stand is never used (stairs, a horse,
a jump). Planes: RANSAC, PLANE_TOL m, 200 tries.
"""
from __future__ import annotations

import math

import numpy as np

CAMERA, BODY, GROUND, GROUND_TWO, WALL = 10.0, 4.0, 5.0, 3.0, 3.0
STRAIGHT, MIN_BODIES, BODY_GATE = 155.0, 6, 40.0
GROUND_GATE, WALL_GATE, AGREE, PLANE_TOL, TRIES, CAUCHY = 25.0, 20.0, 6.0, 0.05, 200, 2.0
GROUND_LABELS = {"floor", "road", "sidewalk", "grass", "earth", "field", "sand", "path", "rug", "runway", "dirt track", "land"}
CEILING_LABELS = {"ceiling"}
UPRIGHT_LABELS = {"wall", "building", "house", "skyscraper", "column", "pillar"}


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
    """MHR70 keypoints: hips (shoulder-hip-knee) and knees (hip-knee-ankle) straight on both sides; with 2D keypoints and
    the picture size [W, H], both ankles inside the picture (above 98 % of its height)."""
    K3 = np.asarray(K3, float)
    for s, h, k, a in ((5, 9, 11, 13), (6, 10, 12, 14)):
        if _joint(K3[s], K3[h], K3[k]) < STRAIGHT or _joint(K3[h], K3[k], K3[a]) < STRAIGHT:
            return False
    if K2 is not None and size is not None:
        K2 = np.asarray(K2, float)
        W, H = size
        for a in (13, 14):
            if not (0 < K2[a, 0] < W and 0 < K2[a, 1] < 0.98 * H):
                return False
    return True


def bodies_up(vectors, camera_up, camera_right) -> np.ndarray | None:
    """The standing people's up (ankles -> neck unit vectors), or None (too few, or too far from the cameras' up)."""
    if len(vectors) < MIN_BODIES:
        return None
    V = np.array([_unit(v) for v in vectors])
    g = _unit(V.mean(0))
    for cone in (25, 12):
        near = V[V @ g > math.cos(math.radians(cone))]
        if len(near) < 4:
            break
        g = _unit(near.mean(0))
    r = _unit(camera_right)
    g = _unit(g - (g @ r) * r)  # people's sideways lean is no evidence of the place's roll
    return g if g @ _unit(camera_up) > math.cos(math.radians(BODY_GATE)) else None


def _plane(P, rng, gate_up=None):
    best, count = None, 0
    for _ in range(TRIES):
        a, b, c = P[rng.choice(len(P), 3, replace=False)]
        n = np.cross(b - a, c - a)
        if np.linalg.norm(n) < 1e-9:
            continue
        n = _unit(n)
        if gate_up is not None:
            if n @ gate_up < 0:
                n = -n
            if n @ gate_up < math.cos(math.radians(GROUND_GATE)):
                continue
        k = int((np.abs((P - a) @ n) < PLANE_TOL).sum())
        if k > count:
            best, count = (n, a), k
    return best, count


def level_up(P: np.ndarray, guess, seed: int = 0) -> tuple[np.ndarray | None, float]:
    """Normal of the level planes among P (ground or ceiling points) and its sigma (deg), or (None, 0)."""
    rng = np.random.default_rng(seed)
    P = P[np.isfinite(P).all(1)]
    if len(P) < 3000:
        return None, 0.0
    S = P[rng.choice(len(P), min(20000, len(P)), replace=False)]
    g = _unit(guess)
    normals, weights, left = [], [], S
    for _ in range(3):
        if len(left) < 0.15 * len(S) or len(left) < 500:
            break
        best, count = _plane(left, rng, g)
        if best is None or count < max(500, 0.15 * len(S)):
            break
        on = np.abs((left - best[1]) @ best[0]) < PLANE_TOL
        n = np.linalg.svd(left[on] - left[on].mean(0), full_matrices=False)[2][2]
        normals.append(n if n @ g > 0 else -n)
        weights.append(float(on.sum()))
        left = left[~on]
    if not normals:
        return None, 0.0
    m = _unit(np.average(normals, axis=0, weights=weights))
    agree = len(normals) > 1 and max(_angle(n, m) for n in normals) < AGREE
    return m, GROUND_TWO if agree else GROUND


def walls(P: np.ndarray, guess, seed: int = 0) -> list[np.ndarray]:
    """Normals of the big upright planes among the points labelled upright."""
    rng = np.random.default_rng(seed)
    P = P[np.isfinite(P).all(1)]
    if len(P) < 3000:
        return []
    S = P[rng.choice(len(P), min(30000, len(P)), replace=False)]
    least = max(500, 0.05 * len(S))
    found, left = [], S
    for _ in range(4):
        if len(left) < least:
            break
        best, count = _plane(left, rng)
        if best is None or count < least:
            break
        on = np.abs((left - best[1]) @ best[0]) < PLANE_TOL
        n = np.linalg.svd(left[on] - left[on].mean(0), full_matrices=False)[2][2]
        if abs(float(n @ _unit(guess))) < math.sin(math.radians(WALL_GATE)):
            found.append((n, int(on.sum())))
        left = left[~on]
    if not found:
        return []
    most = max(k for _, k in found)
    return [n for n, k in found if k >= 0.25 * most]


def _basis(v):
    a = _unit(np.cross(v, [1.0, 0.0, 0.0] if abs(v[0]) < 0.9 else [0.0, 1.0, 0.0]))
    return a, np.cross(v, a)


def _cauchy(r, c=CAUCHY):
    return np.sign(r) * c * np.sqrt(np.log1p((r / c) ** 2))


def solve(camera_up, people_up=None, ground=(None, 0.0), ceiling=(None, 0.0), wall_normals=()) -> tuple[np.ndarray, dict]:
    """(up, report): one robust least squares over the cues (see the module text)."""
    cam = _unit(camera_up)
    guess = _unit(people_up) if people_up is not None else cam
    e1, e2 = _basis(guess)

    def toward(u, v, s):
        off = u - v
        return [off @ e1 / math.radians(s), off @ e2 / math.radians(s)]

    def up_of(x):
        return _unit(guess + x[0] * e1 + x[1] * e2)

    def res(x):
        u = up_of(x)
        r = toward(u, cam, CAMERA)
        if people_up is not None:
            r += list(_cauchy(np.array(toward(u, _unit(people_up), BODY))))
        for n, s in (ground, ceiling):
            if n is not None:
                r += list(_cauchy(np.array(toward(u, _unit(n), s))))
        r += [float(_cauchy(float(_unit(w) @ u) / math.radians(WALL))) for w in wall_normals]
        return np.array(r)

    x = np.zeros(2)
    for _ in range(50):  # Gauss-Newton on the robust residuals, x bounded to +-0.6 as MAVE's least_squares
        r = res(x)
        J = np.stack([(res(x + h) - r) / 1e-6 for h in (np.array([1e-6, 0]), np.array([0, 1e-6]))], 1)
        step = np.linalg.lstsq(J, -r, rcond=None)[0]
        x_new = np.clip(x + step, -0.6, 0.6)
        if (res(x_new) ** 2).sum() > (r ** 2).sum():
            step *= 0.25
            x_new = np.clip(x + step, -0.6, 0.6)
            if (res(x_new) ** 2).sum() > (r ** 2).sum():
                break
        if np.linalg.norm(x_new - x) < 1e-9:
            x = x_new
            break
        x = x_new
    u = up_of(x)
    rep = {"up": [round(float(v), 5) for v in u], "camera_off_deg": round(_angle(u, cam), 2)}
    if people_up is not None:
        rep["bodies_off_deg"] = round(_angle(u, people_up), 2)
    for name, (n, s) in (("ground", ground), ("ceiling", ceiling)):
        if n is not None:
            rep[f"{name}_off_deg"], rep[f"{name}_sigma"] = round(_angle(u, n), 2), s
    if len(wall_normals):
        rep["walls_off_deg"] = [round(abs(90 - _angle(u, w)), 2) for w in wall_normals]
    return u, rep
