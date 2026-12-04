"""Clothes made like a character artist makes them: each garment shaped once, cleanly, on one pose, then carried by the body.

Learned from the characters in Blender's own files (jacket, trousers, boots are meshes of their own, level rows, the skin under them
masked): cut from the body's surface instead, every muscle shows through the cloth. The person first stands straight with the arms off
the body (neutral), cloth is a smooth surface at some distance around that (Cloth), so sleeves and trunk are one piece, and a garment is
the part of it inside its hems, cuffs and neckline. Pure numpy; people come from garment.py's labels.
"""
from __future__ import annotations

import numpy as np

from vrecon.analysis.garment import KP, clip_mesh, pt, trunk_axes, unit, vertex_normals

GRID = 0.018


def carry(P, ids, rest, Vs, spacing=0.045, near=45, blend=6):
    """Points P shaped on the pose `rest`, carried through every pose Vs by the body vertices ids around them."""
    ids = np.asarray(ids)
    R = rest[ids]
    _, first = np.unique(np.round(R / spacing).astype(int), axis=0, return_index=True)
    at = R[first]
    d = np.linalg.norm(at[:, None] - R[None], axis=2)
    N = np.argsort(d, axis=1)[:, :near]  # the patch of skin around every anchor
    c0 = R[N].mean(1)
    A = R[N] - c0[:, None]
    d = np.linalg.norm(P[:, None] - at[None], axis=2)
    J = np.argsort(d, axis=1)[:, :blend]
    w = np.take_along_axis(d, J, 1)
    w = (1.02 * w[:, -1:] - w) ** 2 + 1e-9
    w /= w.sum(1, keepdims=True)
    out = np.empty((len(Vs), len(P), 3), np.float32)
    for t, V in enumerate(Vs):
        Q = V[ids][N]
        c = Q.mean(1)
        U, _, Vt = np.linalg.svd(np.einsum("nki,nkj->nij", A, Q - c[:, None]))
        s = np.ones((len(U), 3))
        s[:, 2] = np.sign(np.linalg.det(U @ Vt))
        M = np.einsum("nij,nj,njk->nik", U, s, Vt)  # row vectors: x @ M
        out[t] = (w[..., None] * (np.einsum("pki,pkij->pkj", P[:, None] - c0[J], M[J]) + c[J])).sum(1)
    return out


def smooth_rows(R, s):
    if s <= 0:
        return R
    r = int(3 * s) + 1
    g = np.exp(-0.5 * (np.arange(-r, r + 1) / s) ** 2)
    P = np.pad(R, ((r, r), (0, 0)), mode="edge")
    return sum(w * P[k:k + len(R)] for k, w in enumerate(g / g.sum()))


class Trunk:
    """The shape of somebody's trunk: rings at heights h (0 pelvis, 1 neck), cloth hanging over the hollows."""

    def __init__(self, V, K, lab):
        self.pel, down, self.front = trunk_axes(K)
        self.up = -down
        self.size = np.linalg.norm(K[69] - self.pel)
        self.side = np.cross(self.up, self.front)  # the person's left
        if self.side @ (K[5] - K[6]) < 0:
            self.side = -self.side
        self.h = np.r_[np.linspace(-0.42, 0.7, 20), np.linspace(0.74, 1.12, 14)]
        keep = np.isin(lab, ["torso", "hips", "lthigh", "rthigh", "head"])
        q = V[keep] - self.pel
        hh = q @ self.up / self.size
        x, y = q @ self.side, q @ self.front
        self.ang = np.linspace(0, 2 * np.pi, 72, endpoint=False)  # 0 = front, a quarter = left
        c, s = np.cos(self.ang), np.sin(self.ang)
        self.mid, S = np.zeros((len(self.h), 2)), np.zeros((len(self.h), 72))
        for i, z in enumerate(self.h):
            on = np.abs(hh - z) < (0.04 if z < 0.7 else 0.018)
            while on.sum() < 12:
                on = np.abs(hh - z) < 1.5 * max(np.abs(hh - z)[np.argsort(np.abs(hh - z))[11]], 1e-3)
            self.mid[i] = [0, (y[on].min() + y[on].max()) / 2]
            S[i] = (c[:, None] * (y[on] - self.mid[i, 1]) + s[:, None] * x[on]).max(1)
        self.mid = smooth_rows(self.mid, 1.2)
        S = (S + S[:, -np.arange(72)]) / 2  # both sides alike
        below = self.h < 0.7
        S[below] = smooth_rows(S[below], 1.2)
        k = np.cos(self.ang[:, None] - self.ang[None])
        self.R = np.where(k[None] > 0.25, S[:, None] / np.maximum(k, 0.25)[None], 9).min(2)

    def at(self, ang, h, off=0.0, least=None):
        """Points at angles and heights (arrays alike), `off` metres outside the body."""
        ang, h = np.broadcast_arrays(np.asarray(ang, float), np.asarray(h, float))
        i = np.clip(np.searchsorted(self.h, h) - 1, 0, len(self.h) - 2)
        u = np.clip((h - self.h[i]) / (self.h[i + 1] - self.h[i]), 0, 1)
        a = (ang % (2 * np.pi)) / (2 * np.pi) * 72
        j, v = np.floor(a).astype(int) % 72, a - np.floor(a)
        g = lambda i_: (1 - v) * self.R[i_, j] + v * self.R[i_, (j + 1) % 72]
        r = (1 - u) * g(i) + u * g(i + 1) + off
        if least is not None:
            r = np.maximum(r, least)
        y = (1 - u) * self.mid[i, 1] + u * self.mid[i + 1, 1]
        return self.pel + (h * self.size)[..., None] * self.up + (r * np.cos(ang) + y)[..., None] * self.front + (r * np.sin(ang))[..., None] * self.side

    def angle(self, x, h):
        """The angle on the front at which the cloth is x metres to the person's left of the middle."""
        a = np.linspace(-1.5, 1.5, 61)
        x, h = np.broadcast_arrays(np.asarray(x, float), np.asarray(h, float))
        out = [np.interp(xi, (self.at(a, np.full(61, hi)) - self.pel) @ self.side, a) for xi, hi in zip(x.ravel(), h.ravel())]
        return np.reshape(out, x.shape)


def neutral(V, K, F, lab):
    """The person standing with straight arms half down and straight legs: how clothes are cut. Same vertices and keypoints."""
    pel, down, front = trunk_axes(K)
    side = np.cross(-down, front)
    side = side if side @ (K[5] - K[6]) > 0 else -side
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    n = np.bincount(E.ravel(), minlength=len(V)).astype(float)
    V1, K1 = V.copy(), K.copy()
    shift = np.zeros_like(V)
    for sg, s in ((1, "l"), (-1, "r")):
        for far, near, chain, to in ((("fore", "hand"), ("arm",), ("sho", "elb", "wri"), unit(0.62 * down + 0.78 * sg * side)),
                                     (("shin", "foot"), ("thigh",), ("hip", "kne", "ank"), unit(down + 0.10 * sg * side))):
            a, b, c = (K[KP[s + j]] for j in chain)
            R1, R2 = turn(b - a, to), turn(c - b, to)
            b1 = a + R1 @ (b - a)
            for parts, o, o1, R in ((near, a, a, R1), (far, b, b1, R2)):
                w = np.isin(lab, [s + q for q in parts]).astype(float)
                for _ in range(10):  # soft at the joint
                    w = 0.5 * w + 0.5 * (np.bincount(E[:, 0], w[E[:, 1]], len(V)) + np.bincount(E[:, 1], w[E[:, 0]], len(V))) / np.maximum(n, 1)
                shift += w[:, None] * ((V - o) @ R.T + o1 - V)
            K1[KP[s + chain[1]]], K1[KP[s + chain[2]]] = b1, b1 + R2 @ (c - b)
    return V1 + shift, K1


def turn(a, b):
    """The smallest rotation from direction a to direction b."""
    a, b = unit(a), unit(b)
    v, c = np.cross(a, b), a @ b
    X = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + X + X @ X / max(1 + c, 1e-3)


def least(a, b, k):
    """The smaller of two distances, rounded where they meet."""
    u = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * u - k * u * (1 - u)


class Cloth:
    """How far every point of a grid is from the neutral person (skin, or cloth hanging from it)."""

    def __init__(self, V, K, F, lab, T, f=None):
        self.V, self.K, self.F, self.lab, self.T = V, K, F, lab, T
        if f is not None:
            return
        self.M = np.stack([T.side, T.front, T.up])  # the grid stands in the person's own directions
        q = (V - T.pel) @ self.M.T
        on = q[:, 2] < 1.2 * T.size
        self.lo = q[on].min(0) - 0.09
        self.n = np.ceil((q[on].max(0) + 0.09 - self.lo) / GRID).astype(int)
        X = np.stack(np.meshgrid(*[np.arange(k) for k in self.n], indexing="ij"), -1).reshape(-1, 3) * GRID + self.lo
        N = vertex_normals(V, F) @ self.M.T
        q, N = q.astype(np.float32), N.astype(np.float32)
        ok = on | (q[:, 2] < 1.3 * T.size)
        q, N = q[ok], N[ok]
        sq, f = (q * q).sum(1), np.empty(len(X), np.float32)
        for k in range(0, len(X), 4000):
            x = X[k:k + 4000].astype(np.float32)
            j = (sq - 2 * x @ q.T).argmin(1)
            d = x - q[j]
            h = (d * N[j]).sum(1)
            r = np.linalg.norm(d, axis=1)
            f[k:k + 4000] = np.where(r < 0.02, h, np.sign(h) * r)
        self.X = X @ self.M + T.pel
        self.set(f.reshape(self.n))

    def set(self, f):
        self.f = f
        self.g = np.stack(np.gradient(f, GRID), -1)
        return self

    def but(self, f):
        c = Cloth(self.V, self.K, self.F, self.lab, self.T, f=f)
        c.M, c.lo, c.n, c.X = self.M, self.lo, self.n, self.X
        return c.set(f)

    def soft(self, s):
        f, r = self.f, int(3 * s) + 1
        g = np.exp(-0.5 * (np.arange(-r, r + 1) / s) ** 2)
        for ax in range(3):
            f = np.moveaxis(f, ax, 0)
            p = np.pad(f, ((r, r), (0, 0), (0, 0)), mode="edge")
            f = np.moveaxis(sum(w * p[k:k + len(f)] for k, w in enumerate(g / g.sum())), 0, ax)
        return self.but(f)

    def look(self, P):
        """Distance and its direction (person's axes) at points."""
        u = np.clip(((P - self.T.pel) @ self.M.T - self.lo) / GRID, 0, self.n - 1.001)
        i = u.astype(int)
        u = u - i
        f, g = 0.0, 0.0
        for c in np.ndindex(2, 2, 2):
            w = np.prod(np.where(c, u, 1 - u), axis=1)
            j = tuple((i + c).T)
            f, g = f + w * self.f[j], g + w[:, None] * self.g[j]
        return f, g

    def lay(self, P, off, steps=6):
        """Points moved straight out (or in) until they are `off` metres from the person."""
        for _ in range(steps):
            f, g = self.look(P)
            P = P + (np.clip(off - f, -0.03, 0.03) / np.maximum((g * g).sum(1), 0.2))[:, None] * g @ self.M
        return P

    def hull(self, k=0.025):
        """Cloth that falls straight from chest, back and seat instead of following the hollows."""
        T, q = self.T, (self.X - self.T.pel) @ self.M.T
        h = q[:, 2] / T.size
        i = np.clip(np.searchsorted(T.h, h) - 1, 0, len(T.h) - 2)
        u = np.clip((h - T.h[i]) / (T.h[i + 1] - T.h[i]), 0, 1)
        y = q[:, 1] - (1 - u) * T.mid[i, 1] - u * T.mid[i + 1, 1]
        a = (np.arctan2(q[:, 0], y) % (2 * np.pi)) / (2 * np.pi) * 72
        j = a.astype(int) % 72
        v = a - np.floor(a)
        at = lambda i_: (1 - v) * T.R[i_, j] + v * T.R[i_, (j + 1) % 72]
        f = np.hypot(q[:, 0], y) - (1 - u) * at(i) - u * at(i + 1)
        f = np.maximum(f, (np.maximum(h - 0.78, T.h[0] - h)) * T.size)
        return self.but(least(self.f, f.reshape(self.n), k))

    def limbs(self, kind, ease, k=0.03, crease=0.0):
        """Tubes of cloth around both arms or legs: ease(t) metres of room, t 0 shoulder or hip to 1 wrist or ankle."""
        f = self.f
        for s in "lr":
            a, b = (self.K[KP[s + j]] for j in (("sho", "wri") if kind == "arms" else ("hip", "ank")))
            L = b - a
            Z = unit(L)
            t = (self.V - a) @ L / (L @ L)
            own = np.isin(self.lab, [s + q for q in (("arm", "fore") if kind == "arms" else ("thigh", "shin"))])
            ts = np.linspace(0.18 if kind == "arms" else 0.12, 0.97, 12)
            C, R = [], []
            for z in ts:
                q = self.V[own & (np.abs(t - z) < 0.03)]
                q = q - a - ((q - a) @ Z)[:, None] * Z if len(q) else np.zeros((1, 3))
                C.append((q.min(0) + q.max(0)) / 2)
                R.append(np.percentile(np.linalg.norm(q - C[-1], axis=1), 85))
            C, R = smooth_rows(np.array(C), 1.0), smooth_rows(np.array(R)[:, None], 1.0)[:, 0]
            x = self.X - a
            t = x @ L / (L @ L)
            e = np.interp(t, ts, R + [ease(z) for z in ts])
            d = x - (x @ Z)[:, None] * Z - np.stack([np.interp(t, ts, C[:, i]) for i in range(3)], 1)
            r = np.linalg.norm(d, axis=1)
            if crease:
                e = e + crease * np.clip(np.abs(d @ self.T.front) / np.maximum(r, 1e-3), 0, 1) ** 8
            tube = np.maximum(r - e, np.maximum(ts[0] - t, t - 1.1) * np.linalg.norm(L))
            f = least(f, tube.reshape(self.n), k)
        return self.but(f)

    def cut(self, off, inside, parts):
        """The surface `off` metres from the person, where inside(points) > 0."""
        P, Q = net(self.f - off)
        P = P * GRID + self.lo
        P = self.lay(P @ self.M + self.T.pel, off, 3)
        E = np.concatenate([Q[:, [k, (k + 1) % 4]] for k in range(4)])
        n = np.maximum(np.bincount(E.ravel(), minlength=len(P)), 1)[:, None]
        for _ in range(4):  # even rows
            A = np.stack([np.bincount(E[:, 0], P[E[:, 1], k], len(P)) + np.bincount(E[:, 1], P[E[:, 0], k], len(P)) for k in range(3)], 1) / n
            P = self.lay(0.5 * P + 0.5 * A, off, 2)
        s = inside(P)
        tri = np.concatenate([Q[:, :3], Q[:, [0, 2, 3]]])
        i, j, w, faces = clip_mesh(tri, np.where(np.abs(s) < 5e-4, 5e-4, s))
        P = (1 - w[:, None]) * P[i] + w[:, None] * P[j]
        return P, biggest(faces, len(P)), parts


def biggest(F, n):
    """Without crumbs: pieces much smaller than the biggest one."""
    p = np.arange(n)
    while True:
        m = p[F].min(1)
        q = p.copy()
        np.minimum.at(q, F.ravel(), np.repeat(m, 3))
        q = q[q]
        if (q == p).all():
            break
        p = q
    c = np.bincount(p[F[:, 0]], minlength=n)
    return F[c[p[F[:, 0]]] > 0.12 * c.max()]


def net(g):
    """Surface where the grid g is zero, one point per cell and four-sided faces (surface nets)."""
    s = g < 0
    shape = np.array(g.shape) - 1
    S, N = np.zeros((*shape, 3)), np.zeros(shape)
    quads = []
    for ax in range(3):
        o = [i for i in range(3) if i != ax]
        A, B = np.moveaxis(g, ax, 0)[:-1], np.moveaxis(g, ax, 0)[1:]
        x = (A < 0) != (B < 0)
        w = np.where(x, A / np.where(x, A - B, 1), 0)
        for du, dv in ((0, 0), (0, 1), (1, 0), (1, 1)):
            c = (slice(None), slice(du, du + shape[o[0]]), slice(dv, dv + shape[o[1]]))
            m = np.moveaxis(x[c], 0, ax)
            N += m
            S[..., ax] += np.moveaxis(w[c], 0, ax)
            S[..., o[0]] += m * du
            S[..., o[1]] += m * dv
        i, u, v = np.nonzero(x[:, 1:-1, 1:-1])
        into = np.moveaxis(s, ax, 0)[i, u + 1, v + 1]
        c = np.zeros((len(i), 4, 3), int)
        c[:, :, ax], c[:, :, o[0]], c[:, :, o[1]] = i[:, None], u[:, None] + [0, 1, 1, 0], v[:, None] + [0, 0, 1, 1]
        into = into ^ (ax == 1)
        c[~into] = c[~into][:, ::-1]
        quads.append(np.ravel_multi_index(tuple(np.moveaxis(c, -1, 0)), shape))
    on = N.ravel() > 0
    at = np.cumsum(on) - 1
    P = np.stack(np.unravel_index(np.flatnonzero(on), shape), 1) + S.reshape(-1, 3)[on] / N.ravel()[on][:, None]
    return P, at[np.concatenate(quads)]


def grid_faces(rows, cols, closed=False):
    n = cols if closed else cols - 1
    a = (np.arange(rows - 1)[:, None] * cols + np.arange(n)).ravel()
    b = (np.arange(rows - 1)[:, None] * cols + (np.arange(n) + 1) % cols).ravel()
    return np.concatenate([np.stack([a, b, b + cols], 1), np.stack([a, b + cols, a + cols], 1)])


def sheet(C, G, off, thick):
    """A solid piece of cloth from a grid of points [rows, cols, 3], lying `off` metres from the person."""
    r, c = G.shape[:2]
    P = C.lay(G.reshape(-1, 3), off)
    return solid(P, C.lay(P, off + thick), r, c)


def solid(low, top, r, c):
    f, n = grid_faces(r, c), r * c
    e = top[1] - top[0], top[c] - top[0]
    if np.cross(*e) @ (top[0] - low[0]) < 0:
        f = f[:, ::-1]
    rim = np.r_[np.arange(c), np.arange(1, r) * c + c - 1, (r - 1) * c + np.arange(c - 2, -1, -1), np.arange(r - 2, 0, -1) * c]
    b = np.roll(rim, -1)
    side = np.concatenate([np.stack([rim, rim + n, b + n], 1), np.stack([rim, b + n, b], 1)])
    return np.concatenate([top, low]), np.concatenate([f, f[:, ::-1] + n, side])


def strip(C, hs, left, right, off, thick=0.004, cols=5):
    """A piece lying on the front (lapel, pocket flap, tie): from x = left to right metres at every height."""
    hs = np.asarray(hs, float)
    left, right = np.broadcast_to(left, hs.shape), np.broadcast_to(right, hs.shape)
    x = left[:, None] + np.linspace(0, 1, cols) * (right - left)[:, None]
    H = np.repeat(hs[:, None], cols, 1)
    return sheet(C, C.T.at(C.T.angle(x, H), H, off), off, thick)


def collar(C, off, stand, fall, gap, thick=0.003, cols=33):
    """A turned-down collar around the neck: up `stand` metres, over, and `fall` metres down onto the shoulders; gap: half opening."""
    T, K = C.T, C.K
    up = unit(T.up + 0.35 * T.front)
    q = C.V - K[69]
    h = q @ up
    q = q - h[:, None] * up
    z = [(np.linalg.norm(np.ptp(q[(np.abs(h - z) < 0.008) & (np.linalg.norm(q, axis=1) < 0.14)], 0)), z) for z in np.arange(0.02, 0.09, 0.01)]
    z = min(z)[1] - 0.008  # the slimmest part of the neck
    on = (np.abs(h - z) < 0.008) & (np.linalg.norm(q, axis=1) < 0.12)
    o = (q[on].min(0) + q[on].max(0)) / 2
    front = unit(T.front - (T.front @ up) * up)
    side = np.cross(up, front) * np.sign(np.cross(up, front) @ T.side)
    x, y = (q[on] - o) @ side, (q[on] - o) @ front
    o = K[69] + o + z * up
    g = gap / max(y.max(), 0.04)
    a = np.linspace(g, 2 * np.pi - g, cols)
    R = np.array([(np.cos(b) * y + np.sin(b) * x).max() for b in a])
    d = np.cos(a)[:, None] * front + np.sin(a)[:, None] * side
    near = np.minimum(a, 2 * np.pi - a) - g
    tip = (1 + 0.55 * np.exp(-((near / 0.35) ** 2)))[:, None]  # longer at the points
    lift = (stand * (1 - 0.3 * np.cos(a)))[:, None] * up
    at = lambda out, rise: o + (R[:, None] + off + out) * d + rise
    G = [at(0, -0.4 * lift), at(0.001, 0.6 * lift), at(0.004, lift), at(0.009, 0.8 * lift)]
    for u in (0.3, 0.65, 1.0):  # down and out until it lies on what is below
        b = a + np.sign(np.pi - a) * 0.38 * u * np.exp(-((near / 0.5) ** 2))  # the points spread apart
        e = np.cos(b)[:, None] * front + np.sin(b)[:, None] * side
        P = o + (R[:, None] + off + 0.009 + 0.55 * u * fall * tip) * e + (0.8 - u) * lift - 0.85 * u * fall * tip * T.up
        f, _ = C.look(P)
        G.append(np.where((f < off + 0.003)[:, None], C.lay(P, off + 0.003), P))
    G = np.stack(G)
    n = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0))
    n = unit(n)
    n = n if (n[-1] * d).sum() + (n[-1] @ T.up).sum() > 0 else -n
    P = G.reshape(-1, 3)
    return solid(P, P + thick * n.reshape(-1, 3), len(G), cols)


def join(*parts):
    V, F, n = [], [], 0
    for v, f in parts:
        V.append(v)
        F.append(f + n)
        n += len(v)
    return np.concatenate(V), np.concatenate(F)


def mark(C, x, h, a, b, off, kind="disc"):
    """A small solid thing on the front, a x b metres: disc (button, brooch), square (pocket square), bow."""
    T = C.T
    ang = float(T.angle(x, h))
    o = C.lay(T.at(np.array([ang, ang + 0.02, ang]), np.array([h, h, h + 0.02]), off), off)
    X, Y = unit(o[1] - o[0]), unit(o[2] - o[0])
    N = np.cross(X, Y)
    if N @ (o[0] - T.pel - h * T.size * T.up) < 0:
        N = -N
    if kind == "bow":
        flat = [[(0, .25), (1, 1), (1.1, 0), (1, -1), (0, -.25)], [(0, -.25), (-1, -1), (-1.1, 0), (-1, 1), (0, .25)], [(.05, 0), (.55, -2.6), (.25, -2.8), (-.1, 0)],
                [(.1, 0), (-.25, -2.9), (-.55, -2.7), (-.05, 0)], [(.22, .4), (.22, -.4), (-.22, -.4), (-.22, .4)]]
    elif kind == "square":
        flat = [[(-1, -1), (-.8, .5), (-.2, 1), (.1, .4), (.6, .9), (1, -.8)]]
    else:
        flat = [[(np.cos(t), np.sin(t)) for t in np.linspace(0, 2 * np.pi, 12, endpoint=False)]]
    P, F = [], []
    for n, poly in enumerate(flat):
        k, m = len(P), len(poly)
        P += [(a * u, b * v, z + 0.002 * n) for z in (0.0, 0.005) for u, v in poly]
        F += [f for i in range(1, m - 1) for f in ((k, k + i + 1, k + i), (k + m, k + m + i, k + m + i + 1))]
        F += [f for i in range(m) for f in ((k + i, k + (i + 1) % m, k + m + (i + 1) % m), (k + i, k + m + (i + 1) % m, k + m + i))]
    return o[0] + np.array(P) @ np.stack([X, Y, N]), np.array(F)


def dress(V, K, F, lab, w):
    """All garments on the neutral person. Wardrobe w: see docs/AUTO_SCENE.md. Returns {name: (points, faces, colour, where it holds on)},
    and which vertices of the body they cover."""
    T = Trunk(V, K, lab)
    C = Cloth(V, K, F, lab, T)
    out, covered = {}, np.zeros(len(V), bool)
    TR, AR, LE = ["torso", "hips"], ["torso", "larm", "rarm", "lfore", "rfore"], ["hips", "lthigh", "rthigh", "lshin", "rshin"]
    neck = unit(T.up + 0.35 * T.front)  # necks lean forward
    h = (V - T.pel) @ T.up / T.size
    wide = 0.5 * np.linalg.norm(K[5] - K[6]) + 0.01

    def along(P, a, b):
        L = K[KP[b]] - K[KP[a]]
        t = (P - K[KP[a]]) @ L / (L @ L)
        return t, np.linalg.norm(P - K[KP[a]] - t[:, None] * L, axis=1), np.linalg.norm(L)

    def where(hem, top, arm=None, leg=None, front=None, throat=None):
        """Inside a garment: metres from its nearest edge. arm, leg: share of the limb it covers; front(h): half opening."""
        def f(P):
            q = (P - T.pel) @ C.M.T
            h, limb = q[:, 2] / T.size, np.zeros(len(P), bool)
            s = np.full(len(P), 9.0)
            for side in "lr":
                t, d, L = along(P, side + "sho", side + "wri")
                S = K[KP[side + "sho"]]
                off = np.maximum((S - P) @ unit(unit(K[KP[side + "wri"]] - S) + T.up), d - 0.13)  # metres from being an arm: nearer to it than to the side
                off = np.where(t > 0, off, 9)
                limb |= (off < 0) & (t > 0.3)
                s = np.minimum(s, np.maximum((arm if arm is not None else 0.0) * L - t * L, off))
            s = np.where(limb, s, np.minimum(s, np.minimum((h - hem) * T.size, (top - h) * T.size)))
            if leg is not None:
                for side in "lr":
                    t, d, L = along(P, side + "hip", side + "ank")
                    s = np.where(h < 0, np.minimum(s, (leg - t) * L), s)
            if throat is not None:  # the hole for the neck
                s = np.where(h > 0.8, np.minimum(s, np.maximum(throat - (P - K[69]) @ neck, np.abs(q[:, 0]) - 0.095)), s)
            if front is not None:
                s = np.where((q[:, 1] > 0) & ~limb, np.minimum(s, np.abs(q[:, 0]) - front(h)), s)
            return s
        return f

    def wear(name, cloth, off, inside, rgb, parts, room=0.02):
        P, f, parts = cloth.cut(off, inside, parts)
        out[name] = (P, f, rgb, parts)
        covered[inside(V) > room] = True

    soft = C.soft(0.8)
    hang = soft.hull()
    coat, shirt = w.get("jacket") or w.get("coat"), w.get("shirt")
    top = shirt or w.get("top", [0.02] * 3)
    cut, nw = w.get("neck", 0.0), w.get("neck_width", 0.0)
    if w.get("legs", [0.02] * 3) is not None:
        rgb, wide, waist = w.get("legs", [0.02] * 3), w.get("wide_legs", 0.02), w.get("waist", 0.2)
        legs = soft.limbs("legs", lambda t: wide * np.interp(t, [0.25, 0.6, 1], [0, 0.8, 1.3]), 0.03, 0.008)
        wear("trousers", legs, 0.011, where(-9, waist, leg=w.get("leg", 1.97) / 2), rgb, LE)
    body = hang if not w.get("top_hem") else soft.hull(0.015)
    if top is not None:
        s1 = w.get("sleeve", 1.97) / 2
        o = 0.006 if coat else w.get("ease", 0.009)
        body = body.limbs("arms", (lambda t: 0.002) if coat else (lambda t: 0.012 if s1 > 0.4 else 0.006), 0.03) if s1 > 0.5 else body
        square = (lambda h: np.where(h > 1 - cut, nw, -1.0)) if cut else None
        deep = where(w.get("top_hem", 0.0), 1.2, s1 if s1 > 0 else None, front=square, throat=0.045 if not cut else 0.015)
        wear("top", body, o, deep, top, AR + (["hips"] if w.get("top_hem", 0.0) < 0.3 else []))
        trim = w.get("trim")
        if trim is not None and cut:  # a band along the neckline
            hh = np.linspace(1 - cut, 0.965, 10)
            parts = [strip(body, hh, s * (nw - 0.004), s * (nw + 0.012), o + 0.001, 0.003, 3) for s in (-1, 1)]
            parts.append(strip(body, np.array([1 - cut - 0.03, 1 - cut]), -nw - 0.012, nw + 0.012, o + 0.001, 0.003, 9))
            out["trim"] = (*join(*parts), trim, TR)
            if 0 < s1 < 0.5:
                def band(P):
                    t = np.maximum(along(P, "lsho", "lwri")[0], along(P, "rsho", "rwri")[0])
                    return np.where((t > 0.1) & ((P - T.pel) @ T.up > 0.5 * T.size), np.minimum(deep(P), 0.014 - deep(P)), -1)
                P, f, _ = body.cut(o + 0.003, band, AR)
                if len(f):
                    out["cuffs"] = (P, f, trim, AR)
    if shirt:
        out["collar"] = (*collar(body, 0.005, 0.017, 0.029, 0.003), shirt, ["torso", "head"])
        if w.get("tie") is not None:
            blade = strip(body, np.linspace(0.34, 0.95, 14), -np.linspace(0.044, 0.016, 14), np.linspace(0.044, 0.016, 14), 0.010, 0.005)
            knot = strip(body, np.linspace(0.94, 1.03, 5), -np.array([.014, .019, .023, .024, .020]), np.array([.014, .019, .023, .024, .020]), 0.013, 0.010)
            out["tie"] = (*join(blade, knot), w["tie"], TR)
    if w.get("skirt"):  # what a skirt hides of the body
        covered[np.isin(lab, ["hips", "lthigh", "rthigh", "torso"]) & (h < w.get("top_hem", 0.0) + 0.1) & (h > -0.6)] = True
    if w.get("belt") is not None:
        P, f, _ = hang.cut(0.016, where(w.get("waist", 0.2) - 0.06, w.get("waist", 0.2) + 0.02), TR)
        out["belt"] = (P, f, w["belt"], TR)
    if coat:
        rgb = np.array(w.get("coat_colour", [0.02] * 3), float)
        hem, close = w.get("jacket_hem", -0.30), w.get("closes", 0.40)
        opened = lambda h: np.where(h > close, 0.004 + 0.125 * (h - close), -1.0)
        over = hang if "trousers" not in out else hang.but(np.minimum(hang.f, legs.f + 0.002))
        J = over.limbs("arms", lambda t: np.interp(t, [0.15, 0.4, 1], [0.002, 0.004, 0.012]), 0.032)
        if top is not None:
            J = J.but(np.minimum(J.f, body.f + 0.006))  # always outside the shirt
        h = ((J.X - T.pel) @ T.up / T.size).reshape(J.n)  # stands off a little towards the hem
        x = np.abs((J.X - T.pel) @ T.side).reshape(J.n)
        J = J.but(J.f - 0.016 * np.clip((0.15 - h) / 0.4, 0, 1) * (x < wide + 0.06))
        TL = AR + ["hips", "lthigh", "rthigh"]
        inside = where(hem, 1.2, 0.95, front=opened, throat=0.030)
        wear("jacket", J, 0.017, inside, rgb, TL)
        if "top" in out:
            out["top"] = (*out["top"], inside(out["top"][0]) > 0.04)  # under the jacket the shirt is masked: it would show when the arms move
        z = np.linspace(close, 0.86, 13)
        wide = np.interp(z, [close, 0.66, 0.80, 0.82, 0.86], [0.004, 0.066, 0.092, 0.096, 0.040])
        z2 = np.linspace(0.845, 0.965, 6)
        lap = []
        for s in (-1, 1):
            lap.append(strip(J, z, s * (opened(z) - 0.004), s * (opened(z) + wide), 0.0195, 0.004, 7))
            lap.append(strip(J, z2, s * (opened(z2) - 0.004), s * (opened(z2) + np.linspace(0.062, 0.045, 6)), 0.021, 0.004, 5))
        out["lapels"] = (*join(*lap), 0.85 * rgb, TR)
        out["coatcollar"] = (*collar(J, 0.016, 0.012, 0.040, 0.055, 0.004), 0.85 * rgb, TR)
        zf = np.linspace(hem + 0.005, close, 14)
        out["front"] = (*strip(J, zf, 0.0, 0.085 * np.clip((zf - hem) / 0.06, 0.6, 1), 0.0185, 0.003, 4), rgb, TL)
        out["flaps"] = (*join(*[strip(J, np.linspace(0.03, 0.11, 3), s * 0.075, s * 0.165, 0.0185, 0.004, 5) for s in (-1, 1)]), 0.9 * rgb, TL)
        body = J
    for e in w.get("extras", []):
        out[e["name"]] = (*mark(body, e["at"][0], e["at"][1], *e["size"], e.get("off", 0.022 if coat else 0.012), e.get("kind", "disc")), e["rgb"], TR)
    return out, covered


def sew(Vs, Ks, F, lab, w):
    """The clothes on the neutral pose: that pose (points, keypoints), the garments, the covered part of the body."""
    def bent(K):  # cut on the pose that is nearest to the neutral one
        pel, down, _ = trunk_axes(K)
        side = unit(K[5] - K[6])
        to = lambda a, b, d: unit(K[KP[b]] - K[KP[a]]) @ unit(d)
        return sum(to(s + "sho", s + "elb", 0.62 * down + 0.78 * g * side) + 0.5 * to(s + "elb", s + "wri", down) + to(s + "hip", s + "kne", down) for s, g in (("l", 1), ("r", -1)))
    pose = int(np.argmax([bent(K) for K in Ks]))
    V, K = neutral(np.asarray(Vs[pose], float), np.asarray(Ks[pose], float), F, lab)
    return (V, K, *dress(V, K, F, lab, w))


def outfit(Vs, Ks, F, lab, w, sewn=None):
    """{name: (verts per frame, faces, colour, height per vertex)} and the covered part of the body."""
    V, K, made, covered = sewn or sew(Vs, Ks, F, lab, w)
    pel, out = pt(K, "pelvis"), {}
    for name, (P, f, rgb, parts, *under) in made.items():
        G = carry(P, np.flatnonzero(np.isin(lab, parts)), V, Vs)
        out[name] = (G, f.astype(np.int32), np.asarray(rgb, np.float32), ((P - pel) @ unit(K[69] - pel)).astype(np.float32), *under)
    return out, covered


def locks(V, K, F, lab, style, seed=0):
    """Hair as a character artist lays it: a cap and thick tapering locks over it ("short": combed back, "curls": small rolls).
    Returns points and faces on this pose."""
    from vrecon.analysis.garment import head_frame
    ears, A = head_frame(K)
    r = (V - ears) @ A.T
    x, y, z = r.T
    full = style == "curls"
    f = np.clip(y / 0.07, 0, 1)
    f = f * f * (3 - 2 * f)
    line = (1 - f) * (0.020 if not full else -0.035) + f * ((0.094 + 0.016 * np.exp(-((np.abs(x) - 0.048) / 0.016) ** 2)) if not full else 0.100 + 0.012 * np.exp(-((np.abs(x) - 0.045) / 0.02) ** 2))
    line = np.where(y < -0.015, np.interp(y, [-0.06, -0.015], [-0.065 if not full else -0.105, 0.0 if not full else -0.06]), line)
    s = np.where(np.linalg.norm(r - [0, 0, 0.02], axis=1) < 0.19, np.clip(z - line, -0.2, 0.2), -0.2)
    from vrecon.analysis.garment import clip_mesh
    i, j, w, faces = clip_mesh(F, s)
    w = w[:, None]
    q = (1 - w) * r[i] + w * r[j]
    e = np.clip(((1 - w[:, 0]) * s[i] + w[:, 0] * s[j]) / 0.03, 0, 1) ** 0.5
    c = np.array([0, 0, 0.02])
    thick = 0.002 + e * ((0.008 + 0.018 * np.clip(q[:, 1] / 0.08, 0, 1) * np.clip((q[:, 2] - 0.07) / 0.05, 0, 1)) if not full else 0.016)  # combed up at the front
    cap = q + thick[:, None] * unit(q - c)
    r_cap = cap
    rng = np.random.default_rng(seed)
    P, G = [cap], [faces]
    n0 = len(cap)
    src = np.flatnonzero(e > (0.05 if not full else 0.15))
    tri = cap[faces]
    area = np.bincount(faces.ravel(), np.repeat(np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1), 3), len(cap))[src]
    pick = rng.choice(src, 230 if not full else 190, p=area / area.sum(), replace=False) if len(src) > 230 else src
    for m in pick:
        o = unit(cap[m] - c)
        if full and r_cap[m, 2] < 0.075:  # a small roll lying on the head
            ax = unit(np.cross(o, rng.normal(size=3)))
            b = np.cross(ax, o)
            R, rr = rng.uniform(0.010, 0.016), rng.uniform(0.005, 0.008)
            at = cap[m] + o * R * 0.1
            t = np.linspace(0, 2 * np.pi, 9)[:-1]
            ring = [(at + ax * 0.004 * np.sin(u) + R * (np.cos(u) * o + np.sin(u) * b), np.cos(u) * o + np.sin(u) * b) for u in t]
            pts = np.array([p + rr * (np.cos(v) * d + np.sin(v) * ax * 1.5) for p, d in ring for v in np.linspace(0, 2 * np.pi, 6)[:-1]])
            k = np.arange(8)
            fc = [(a * 5 + v, a * 5 + (v + 1) % 5, ((a + 1) % 8) * 5 + (v + 1) % 5) for a in k for v in range(5)] + \
                 [(a * 5 + v, ((a + 1) % 8) * 5 + (v + 1) % 5, ((a + 1) % 8) * 5 + v) for a in k for v in range(5)]
        else:  # a lock combed back from the forehead
            p, flow, pts = cap[m].copy(), np.array([0.10 * rng.normal() - 0.35, -1, 0.25]), []
            ln, wd = rng.uniform(0.06, 0.10), rng.uniform(0.007, 0.012) * (1.4 if full else 1)
            for u in (0, 0.25, 0.5, 0.75, 1):
                o = unit(p - c)
                flow = unit(flow - (flow @ o) * o)
                if full:  # waves
                    flow = unit(flow + 0.55 * np.sin(9 * u + 40 * cap[m, 0]) * np.cross(o, flow))
                sd = np.cross(o, flow)
                base = c + o * max(np.linalg.norm(p - c), np.linalg.norm(cap[m] - c) * 0.96)
                g = wd * np.sin(np.pi * (0.18 + 0.78 * u))
                pts += [base - sd * g, base + o * (0.002 + 0.32 * g), base + sd * g]
                p = base + flow * ln / 4
            pts = np.array(pts)
            fc = [t for a in range(4) for v in range(2) for t in ((3 * a + v, 3 * a + v + 1, 3 * a + v + 4), (3 * a + v, 3 * a + v + 4, 3 * a + v + 3))]
        P.append(pts)
        G.append(np.array(fc) + n0)
        n0 += len(pts)
    return np.concatenate(P) @ A + ears, np.concatenate(G)
