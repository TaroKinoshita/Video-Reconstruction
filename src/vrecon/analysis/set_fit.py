"""Move the drawn set so that the film and the render show the same things in the same place.

Matches say: what our picture shows at pixel p is at pixel q in the film. The whole set is moved by one smooth field over
space, so things that touch (a sign on a wall, a lattice in its frame) move together and keep their order. Moving parts one
by one put signs behind their walls. The field reaches as far as the camera was away when it saw the spot, fades to nothing
where there are no matches, and moves nothing that the film does not ask for. Whole cuts, whose place in the common world
was assumed, may be moved and turned too.
"""
from __future__ import annotations

import numpy as np

SCALES = ((0.5, 0.04), (0.16, 0.012))  # reach and size of the movement, as parts of the distance to the camera


def carry(t, step):
    """[len(t),4,4] the correction of a cut at its frames t."""
    q = [np.stack([np.interp(t, np.arange(len(step[k])), np.array(step[k])[:, j]) for j in range(3)], 1) for k in ("turn", "shift")]
    E = np.tile(np.eye(4), (len(q[0]), 1, 1))
    for M, a, s in zip(E, *q):
        th = np.linalg.norm(a)
        n = a / max(th, 1e-12)
        K = np.array([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]])
        M[:3, :3] += np.sin(th) * K + (1 - np.cos(th)) * K @ K
        M[:3, 3] = np.array(step["about"]) + s - M[:3, :3] @ np.array(step["about"])
    return E


def smooth(t, knots):
    """[len(t), len(knots)] share of every knot: a natural cubic curve through evenly spaced knots, held beyond the ends."""
    n = len(knots)
    if n == 1:
        return np.ones((len(t), 1))
    A, D, h = np.eye(n), np.zeros((n, n)), knots[1] - knots[0]
    for i in range(1, n - 1):
        A[i, i - 1:i + 2], D[i, i - 1:i + 2] = (1, 4, 1), np.array([6, -12, 6]) / h**2
    bend = np.linalg.solve(A, D)
    s = np.clip((np.asarray(t, float) - knots[0]) / h, 0, n - 1)
    i = np.minimum(s.astype(int), n - 2)
    b = (s - i)[:, None]
    a, eye = 1 - b, np.eye(n)
    return a * eye[i] + b * eye[i + 1] + ((a**3 - a) * bend[i] + (b**3 - b) * bend[i + 1]) * h**2 / 6


def weights(Y, at, reach):
    """[len(Y), K] how much the movement of each of K spots counts at the points Y."""
    Y = np.asarray(Y, float)
    d2 = (Y**2).sum(1)[:, None] + (at**2).sum(1)[None] - 2 * Y @ at.T
    return np.exp(-0.5 * np.maximum(d2, 0) / np.asarray(reach)[None] ** 2)


def move(Y, field):
    """Where the points Y go. field: {"at", "reach", "by"} as made by solve()."""
    return np.asarray(Y, float) + weights(Y, np.array(field["at"], float), np.array(field["reach"], float)) @ np.array(field["by"], float)


def spots(X, dist, part, most):
    """Places for the movements: nearest seen first, none within 0.8 reach of another."""
    got, reach = np.zeros((0, 3)), np.zeros(0)
    for i in np.argsort(dist):
        r = part * dist[i]
        if len(got) == 0 or (((got - X[i]) ** 2).sum(1) > (0.8 * r) ** 2).all():
            got, reach = np.r_[got, X[i:i + 1]], np.r_[reach, r]
            if len(got) >= most:
                break
    return got, reach


def solve(X, cam, f, size, q, cut, weight, move_cuts=0.0, frame=None, soft=3.0, most=700):
    """X [N,3] points of the set (world), cam [N,4,4], f [N] focal in pixels, q [N,2] where the film shows them, cut [N].
    move_cuts: how far a cut may be from its place, in metres (0: not at all); frame [N]: frames in the cut, its correction
    may change slowly with them. Returns the field, {cut: {"about", "turn", "shift"}} and the misses before and after."""
    X, q, cut = np.asarray(X, float), np.asarray(q, float), np.asarray(cut)
    N, R, o = len(X), cam[:, :3, :3], cam[:, :3, 3]
    at = np.einsum("nj,njk->nk", X - o, R)
    u, v = (q[:, 0] - size[0] / 2) / f, -(q[:, 1] - size[1] / 2) / f
    px = f / np.maximum(-at[:, 2], 0.05)
    G = np.stack([R[:, :, 0] + u[:, None] * R[:, :, 2], R[:, :, 1] + v[:, None] * R[:, :, 2]], 1) * px[:, None, None]  # 2 x 3
    r = np.stack([at[:, 0] + u * at[:, 2], at[:, 1] + v * at[:, 2]], 1) * px[:, None]
    dist = np.linalg.norm(X - o, axis=1)
    C, reach, prior = [], [], []
    for part, size_ in SCALES if most else ((1.0, 1e-9),):  # most=0: the set stays, only cuts move
        c, s = spots(X, dist, part, most or 1)
        C.append(c), reach.append(s), prior.append(np.repeat(part / (size_ * s), 3))
    C, reach, P = np.concatenate(C), np.concatenate(reach), np.concatenate(prior)
    k = 3 * len(C)
    cols, units = [np.einsum("nij,nk->nikj", G, weights(X, C, reach)).reshape(N, 2, k)], []
    PP = [np.diag(P**2)]
    if move_cuts:
        frame = np.zeros(N) if frame is None else np.asarray(frame)
        for c in np.unique(cut):
            on = cut == c
            e = o[on].mean(0)
            Y = X - e
            S = np.zeros((N, 3, 3))
            S[:, 0, 1], S[:, 0, 2], S[:, 1, 2] = -Y[:, 2], Y[:, 1], -Y[:, 0]
            S -= S.transpose(0, 2, 1)  # S w = Y x w
            six = np.concatenate([-G, np.einsum("nij,njk->nik", G, S)], 2) * on[:, None, None]
            knots = np.linspace(frame[on].min(), frame[on].max() + 1e-6, 1 + int(np.ptp(frame[on]) // 22)) if np.ptp(frame[on]) > 30 else np.zeros(1)
            n = len(knots)
            cols.append(np.einsum("nik,nt->nitk", six, smooth(frame, knots)).reshape(N, 2, 6 * n))
            one = np.diag([1 / move_cuts**2] * 3 + [9 / move_cuts**2] * 3)  # the turn, in radians: a third of the metres
            step = np.diff(np.eye(n), axis=0)
            PP.append(np.kron(np.ones((n, n)) / n**2 + 16 * step.T @ step, one))
            units.append((int(c), k, e, knots))
            k += 6 * n
    J = np.concatenate(cols, 2).reshape(2 * N, k)
    prior = np.zeros((k, k))
    i = 0
    for Q in PP:
        prior[i:i + len(Q), i:i + len(Q)] = Q
        i += len(Q)
    b, w = -r.reshape(-1), np.sqrt(np.asarray(weight, float))
    e = np.linalg.norm(r, axis=1)
    for _ in range(10):  # few wrong matches must not pull: Geman-McClure with the scale read from the data
        sc = max(soft, 1.5 * np.median(e))
        m = np.repeat(w * sc**2 / (sc**2 + e**2), 2)
        A = J * (m / 4.0)[:, None]  # 2 px noise per match, and neighbouring matches are not independent
        x = np.linalg.solve(A.T @ A + prior, A.T @ (b * m / 4.0))
        e = np.linalg.norm((J @ x - b).reshape(N, 2), axis=1)
    cuts = {}
    for key, i, c, knots in units:
        Q = smooth(np.arange(int(knots[-1]) + 2), knots) @ x[i:i + 6 * len(knots)].reshape(-1, 6)  # every frame
        cuts[key] = {"about": c.round(4).tolist(), "shift": Q[:, :3].round(5).tolist(), "turn": Q[:, 3:].round(6).tolist()}
    field = {"at": C.round(4).tolist(), "reach": reach.round(4).tolist(), "by": x[:3 * len(C)].reshape(-1, 3).round(5).tolist()}
    return field, cuts, np.linalg.norm(r, axis=1), e
