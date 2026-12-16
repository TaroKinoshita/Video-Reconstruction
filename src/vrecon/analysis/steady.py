"""Find samples where a measured body jumps away from its neighbours, and make the motion smooth again.

One-image body estimates are right in the picture but can be badly wrong in depth (a half hidden person is put metres
nearer) and sometimes in pose. So, per person and cut:
  1. one body size for the whole cut (as MAVE eq. 4-5 does), scaled about the camera: the picture does not change;
  2. the pelvis path: least squares with limited acceleration, trusting the picture position much more than the depth,
     and giving up samples that no plausible path passes through;
  3. poses that do not fit between their neighbours are rebuilt from the good ones on both sides.
Sources: MAVE (arXiv 2611.22464), GravHMR (2611.29614: depth given up where the body is hidden, carried by the motion),
CADENCE (2611.26783: strong smoothing flattens fast hands); outliers by graduated non-convexity (1909.08605).
Keypoints are MHR70 (9, 10 hips; 5-14 trunk and limbs). Times are frames.
"""
from __future__ import annotations

import numpy as np

BONES = ((9, 11), (11, 13), (10, 12), (12, 14), (5, 9), (6, 10), (5, 7), (6, 8))
MAIN = list(range(5, 15))


def path(X, eye, sec, depth=None, side=0.006, accel=8.0, cut=2.5, trust=None, least=0.01):
    """Smooth world path through X [N,3] seen from eye [N,3] at times sec; and how far each sample is trusted [N] 0-1."""
    n = len(X)
    if n < 4:
        return X.copy(), np.ones(n)
    ray = X - eye
    dist = np.linalg.norm(ray, axis=1)
    ray = ray / dist[:, None]
    if depth is None:  # the usual depth noise, read from the data itself (as GravHMR does); jumps do not count (median)
        u = (sec[1:-1] - sec[:-2]) / (sec[2:] - sec[:-2])
        q = np.log(dist)
        depth = float(np.clip(1.4826 * np.median(np.abs(q[1:-1] - (1 - u) * q[:-2] - u * q[2:])) / 1.22, 0.015, 0.08))
    h = np.diff(sec)
    D = np.zeros((n - 2, n))
    for i in range(n - 2):  # second derivative on uneven times
        a, b = h[i], h[i + 1]
        D[i, i:i + 3] = np.array([2 / (a * (a + b)), -2 / (a * b), 2 / (b * (a + b))]) * np.sqrt((a + b) / 2 / 0.1) / accel
    S = np.kron(D.T @ D, np.eye(3))
    # a wrong distance also hides the true one: depth noise is judged on the typical distance, not the sample's own
    near = np.array([np.median(dist[max(0, i - 4):i + 5]) for i in range(n)])
    sd, ss = depth * near + 0.01, side * near + least
    if trust is not None:  # a body seen in part says little about its distance
        sd, ss = sd / np.clip(trust, 0.05, 1) ** 2, ss / np.clip(trust, 0.2, 1)
    P = np.einsum("ni,nj->nij", ray, ray)
    info = P / sd[:, None, None] ** 2 + (np.eye(3) - P) / ss[:, None, None] ** 2
    w, mu, last = np.ones(n), None, False
    for _ in range(60):
        A, b = S.copy(), np.zeros(3 * n)
        for i in range(n):
            A[3 * i:3 * i + 3, 3 * i:3 * i + 3] += (w[i] + 1e-6) * info[i]
            b[3 * i:3 * i + 3] = (w[i] + 1e-6) * info[i] @ X[i]
        Y = np.linalg.solve(A, b).reshape(n, 3)
        if last:
            break
        e2 = np.einsum("ni,nij,nj->n", X - Y, info, X - Y)
        if mu is None:
            mu = max(1.0, 2 * e2.max() / cut ** 2)
        w = (mu * cut ** 2 / (e2 + mu * cut ** 2)) ** 2
        if mu == 1.0:  # the given-up samples do not pull at all in the last pass
            last, w = True, np.where(w < 0.25, 0.0, w)
        mu = max(1.0, mu / 1.4)
    return Y, w


def turn(A, B):
    """Rotation R with B ~ A @ R.T (both centred)."""
    U, _, Vt = np.linalg.svd(A.T @ B)
    return Vt.T @ np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]) @ U.T


def part_of(R, u):
    """The share u of a rotation."""
    ang = np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))
    if ang < 1e-6:
        return np.eye(3)
    if ang > np.pi - 1e-3:
        w, v = np.linalg.eigh((R + R.T) / 2)
        k = v[:, -1]
    else:
        k = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2 * np.sin(ang))
    Kx = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(u * ang) * Kx + (1 - np.cos(u * ang)) * Kx @ Kx


def between(a, b, R, u):
    """Points between two poses (centred): the body turns by R as a whole, the rest changes linearly."""
    Ru = part_of(R, u)
    return ((1 - u) * a + u * b @ R) @ Ru.T


def odd_poses(Q, sec, floor=0.12):
    """Samples whose pose [N,J,3] (centred, same size) does not fit between good neighbours; runs of up to three."""
    n = len(Q)
    bad = np.zeros(n, bool)
    if n < 5:
        return bad

    def miss(i, a, b):
        u = (sec[i] - sec[a]) / (sec[b] - sec[a])
        return np.linalg.norm(Q[i] - between(Q[a], Q[b], turn(Q[a], Q[b]), u), axis=1).mean()

    typical = np.median([miss(i, i - 1, i + 1) for i in range(1, n - 1)])
    lim = max(floor, 4 * typical)
    for run in (1, 2, 3):
        for i in range(1, n - run):
            a, b = i - 1, i + run
            if bad[a:b + 1].any():
                continue
            off = [miss(j, a, b) for j in range(i, b)]
            step = np.linalg.norm(Q[b] - Q[a], axis=1).mean()  # both sides must agree with each other
            if min(off) > lim and step < 0.7 * min(off):
                bad[i:b] = True
    return bad


def chain(Q, sec, speed=2.5, most=3.0):
    """Samples left out of the cheapest chain of poses: leaving one out costs 1, a step no body makes costs up to `most`.
    Finds wrong poses at the ends of a cut and longer runs (a figure that faces backwards for a few samples)."""
    n = len(Q)
    best, came = np.arange(n, dtype=float), np.full(n, -1)  # cost of starting here: all before it left out
    one = np.median(np.diff(sec))  # a longer gap allows only a little more: limbs go back and forth
    for j in range(n):
        for i in range(max(0, j - 8), j):
            d, lim = np.linalg.norm(Q[j] - Q[i], axis=1).mean(), speed * one * ((sec[j] - sec[i]) / one) ** 0.3
            c = best[i] + (j - i - 1) + (0.0 if d <= lim else min(most, 1 + 2 * (d / lim - 1)))
            if c < best[j]:
                best[j], came[j] = c, i
    j = int(np.argmin(best + np.arange(n)[::-1]))
    out = np.ones(n, bool)
    while j >= 0:
        out[j] = False
        j = came[j]
    return out


def steady(V, K, eye, ts, fps=24.0, slow=1.0, trust=None, sight=None, wrong=None):
    """V [N,M,3], K [N,J,3] world; eye [N,3] camera positions; ts frames; trust [N]: how much of
    the body was seen (1 = as much as usual in this cut). sight [N,3]: directions in which the film shows the hips, held
    much tighter than the estimates' own. wrong [N] bool: samples whose body belongs to someone else (body_check.py),
    rebuilt from their neighbours and left out of the path. Returns V, K and a report."""
    n = len(ts)
    if n < 4:
        return V, K, {}
    sec = np.asarray(ts, float) / fps / slow
    size = sum(np.linalg.norm(K[:, a] - K[:, b], axis=1) for a, b in BONES)
    seen = np.ones(n, bool) if trust is None or (trust > 0.8).sum() < 4 else trust > 0.8
    one = np.median(size[seen])
    shrunk = np.abs(np.log(size / one)) > 0.25  # a body folded into itself: not a size, a failure
    g = np.where(shrunk, 1.0, one / size)[:, None, None]
    V, K = eye[:, None] + g * (V - eye[:, None]), eye[:, None] + g * (K - eye[:, None])
    root = (K[:, 9] + K[:, 10]) / 2
    Vc, Kc = V - root[:, None], K - root[:, None]
    bad = odd_poses(Kc[:, MAIN], sec) | shrunk | chain(Kc[:, MAIN], sec)
    if wrong is not None and wrong.any():
        bad |= wrong
        trust = np.where(wrong, 0.01, 1.0 if trust is None else trust)
    if trust is not None and (~bad & (trust > 0.4)).sum() >= 4:  # hardly seen: the pose is a guess
        bad |= trust <= 0.4
    good = np.flatnonzero(~bad)
    for r in np.split(good, np.flatnonzero(np.diff(good) > 1) + 1) if len(good) > n / 2 else []:
        if len(r) < 3:  # one or two samples left over among wrong ones are no better
            bad[r] = True
    good = np.flatnonzero(~bad)
    for i in np.flatnonzero(bad) if len(good) else []:
        a, b = good[good < i], good[good > i]
        if len(a) and len(b):
            a, b = a[-1], b[0]
            R, u = turn(Kc[a][MAIN], Kc[b][MAIN]), (sec[i] - sec[a]) / (sec[b] - sec[a])
            Vc[i], Kc[i] = between(Vc[a], Vc[b], R, u), between(Kc[a], Kc[b], R, u)
        else:
            j = a[-1] if len(a) else b[0]
            Vc[i], Kc[i] = Vc[j], Kc[j]
    if sight is None:
        Y, w = path(root, eye, sec, trust=trust)
    else:
        Y, w = path(eye + sight * np.linalg.norm(root - eye, axis=1)[:, None], eye, sec, trust=trust, side=0.002, least=0.002)
    rep = {"size_was": [round(float(x), 2) for x in (size.min() / one, size.max() / one)],
           "jumps": [int(t) for t, q in zip(ts, w) if q < 0.25], "poses": [int(t) for t, q in zip(ts, bad) if q],
           "moved_m": round(float(np.linalg.norm(Y - root, axis=1).max()), 2)}
    return Vc + Y[:, None], Kc + Y[:, None], rep


def carry_on(V, K, ts, n, inside, trust, far=4, edge=0.25):
    """People go on moving while they are not measured, instead of stopping or vanishing.

    Samples hardly seen at the rim of a measured stretch are dropped; a long gap is crossed at the speed the person had
    on both sides; someone measured up to the picture's edge walks on until outside. inside(points, frame) -> "in",
    "edge" or "out"; n = frames in the cut. Returns V, K, ts."""
    ts, step = np.asarray(ts), int(np.median(np.diff(ts))) if len(ts) > 1 else 1
    if len(ts) < 8:
        return V, K, ts
    keep = np.ones(len(ts), bool)
    if ts[-1] - ts[-2] < 0.75 * step:  # a last sample right after another one: their difference is noise
        keep[-2] = False
    runs = np.split(np.arange(len(ts)), np.flatnonzero(np.diff(ts) > far * step) + 1)
    for r in runs:
        for q in (r, r[::-1]):
            open_end = q[0] not in (0, len(ts) - 1) or 0 < ts[q[0]] < n - 1
            for i in q[:3] if open_end and len(q) > 8 else ():
                if trust[i] >= edge:
                    break
                keep[i] = False
    V, K, ts = V[keep], K[keep], ts[keep]
    root = (K[:, 9] + K[:, 10]) / 2

    def speed(i, way):  # over the samples on one side
        j = np.arange(i, i + 5 * way, way)
        j = j[(j >= 0) & (j < len(ts))]
        j = j[np.abs(ts[j] - ts[i]) <= far * 2 * step]
        return np.polyfit(ts[j], root[j], 1)[0] if len(j) > 2 else np.zeros(3)

    new = []  # frame, sample on the left, on the right, share of the right, where the pelvis is
    for i in np.flatnonzero(np.diff(ts) > far * step):
        a, b, v0, v1 = ts[i], ts[i + 1], speed(i, -1), speed(i + 1, 1)
        for t in range(a + step, b - step // 2, step):
            u, d = (t - a) / (b - a), b - a
            p = ((2 * u**3 - 3 * u**2 + 1) * root[i] + (u**3 - 2 * u**2 + u) * d * v0
                 + (3 * u**2 - 2 * u**3) * root[i + 1] + (u**3 - u**2) * d * v1)
            new.append((t, i, i + 1, u, p))
    for i, way in ((0, -1), (len(ts) - 1, 1)):
        v, t = speed(i, -way), ts[i]
        if inside(K[i], t) == "in":
            continue
        while 0 <= t + way * step < n and inside(K[i] + v * (t - ts[i]), t) != "out":
            t += way * step
            new.append((t, i, i, 0.0, root[i] + v * (t - ts[i])))
    if not new:
        return V, K, ts
    mix = lambda X, i, j, u, p: (1 - u) * (X[i] - root[i]) + u * (X[j] - root[j]) + p  # noqa: E731
    o = np.argsort(np.r_[ts, [q[0] for q in new]], kind="stable")
    return (np.concatenate([V, [mix(V, *q[1:]) for q in new]])[o], np.concatenate([K, [mix(K, *q[1:]) for q in new]])[o],
            np.r_[ts, [q[0] for q in new]][o].astype(int))


TORSO = [5, 6, 9, 10, 69]
HEAD = [0, 1, 2, 3, 4]
NECK = 69
TORSO_SIGMA, HEAD_SIGMA = 3.2, 3.2  # frames (MAVE whitemodel.py: root 4.5, torso 3.2, head 3.2, limbs 1.0)


def _quat(R):
    """Unit quaternion (w, x, y, z) of a rotation matrix."""
    w = np.sqrt(max(0.0, 1 + np.trace(R))) / 2
    if w > 1e-3:
        return np.array([w, (R[2, 1] - R[1, 2]) / (4 * w), (R[0, 2] - R[2, 0]) / (4 * w), (R[1, 0] - R[0, 1]) / (4 * w)])
    i = int(np.argmax(np.diag(R)))
    j, k = (i + 1) % 3, (i + 2) % 3
    s = np.sqrt(max(1e-12, 1 + R[i, i] - R[j, j] - R[k, k])) * 2
    q = np.zeros(4)
    q[0], q[1 + i], q[1 + j], q[1 + k] = (R[k, j] - R[j, k]) / s, s / 4, (R[j, i] + R[i, j]) / s, (R[k, i] + R[i, k]) / s
    return q / np.linalg.norm(q)


def _mat(q):
    w, x, y, z = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def _smooth_turns(Rs, ts, sigma):
    """Rotations [N,3,3] at frames ts, averaged over a Gaussian window of `sigma` frames (quaternions, signs aligned)."""
    q = np.array([_quat(R) for R in Rs])
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0:
            q[i] = -q[i]
    t = np.asarray(ts, float)
    out = []
    for i in range(len(q)):
        w = np.exp(-0.5 * ((t - t[i]) / sigma) ** 2)
        m = (w[:, None] * np.where((q @ q[i] < 0)[:, None], -q, q)).sum(0)
        out.append(_mat(m))
    return np.array(out)


def smooth_parts(V, K, ts, torso_sigma=TORSO_SIGMA, head_sigma=HEAD_SIGMA):
    """The torso's turn and the head's turn smoothed over time, harder than the limbs (MAVE: in close shots the body model
    fits the upper body from little, hips off screen, shoulders cut by the frame). The torso's smoothing turns the whole
    body about the hips, so arms and legs stay attached; the head's turns the head about the neck (vertices weighted by
    how far they are into the head, from a pose where the hands are away from it). V [N,M,3], K [N,J,3] world,
    ts frames. Returns V, K and a report (largest turn taken away, degrees)."""
    n = len(ts)
    if n < 5:
        return V, K, {}
    V, K = V.copy(), K.copy()
    root = (K[:, 9] + K[:, 10]) / 2
    ref = K[0, TORSO] - root[0]
    Rs = np.array([turn(ref, K[i, TORSO] - root[i]) for i in range(n)])
    D = np.einsum("nij,nkj->nik", _smooth_turns(Rs, ts, torso_sigma), Rs)  # smoothed @ measured^-1
    V = root[:, None] + np.einsum("nij,nmj->nmi", D, V - root[:, None])
    K = root[:, None] + np.einsum("nij,nmj->nmi", D, K - root[:, None])
    torso_deg = float(np.degrees(np.arccos(np.clip((np.trace(D, axis1=1, axis2=2) - 1) / 2, -1, 1))).max())
    # head weights from the sample whose wrists are farthest from the head
    head_c = K[:, HEAD].mean(1)
    far = np.min([np.linalg.norm(K[:, w] - head_c, axis=1) for w in (41, 62)], axis=0)
    s = int(np.argmax(far))
    up = head_c[s] - K[s, NECK]
    up /= max(np.linalg.norm(up), 1e-9)
    h = (V[s] - K[s, NECK]) @ up
    w = np.clip(h / 0.05, 0, 1) * (np.linalg.norm(V[s] - head_c[s], axis=1) < 0.2)
    neck = K[:, NECK]
    ref = K[0, HEAD] - neck[0]
    Rh = np.array([turn(ref, K[i, HEAD] - neck[i]) for i in range(n)])
    Dh = np.einsum("nij,nkj->nik", _smooth_turns(Rh, ts, head_sigma), Rh)
    turned = neck[:, None] + np.einsum("nij,nmj->nmi", Dh, V - neck[:, None])
    V = V + w[None, :, None] * (turned - V)
    K[:, HEAD] = neck[:, None] + np.einsum("nij,nmj->nmi", Dh, K[:, HEAD] - neck[:, None])
    head_deg = float(np.degrees(np.arccos(np.clip((np.trace(Dh, axis1=1, axis2=2) - 1) / 2, -1, 1))).max())
    return V, K, {"torso_turn_removed_deg": round(torso_deg, 1), "head_turn_removed_deg": round(head_deg, 1),
                  "head_vertices": int((w > 0.5).sum())}
