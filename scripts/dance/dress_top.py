"""The bodice's cut, taken from the body: fitted, square neck, cap sleeves; and what is sewn on (twisted cords, sleeve frills, bows)."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
G = 84                                            # frame (from 0) with both arms hanging: the cut is made here


def comps(F, n):
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]]]); return connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (n, n)), directed=False)[1]


def edges(F): E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); return np.unique(E, axis=0, return_counts=True)


def smooth(v, F, k, fixed=None, line=None):
    """fixed: points that stay. line: border edges, whose points are only smoothed along the border"""
    n = len(v); E = edges(F)[0] if line is None else line; E = np.concatenate([E, E[:, ::-1]]); c = np.maximum(np.bincount(E[:, 0], minlength=n), 1)[:, None]; v = v.copy(); on = np.zeros(n, bool); on[E[:, 0]] = True
    if fixed is not None: on[fixed] = False
    for _ in range(k): q = np.stack([np.bincount(E[:, 0], v[E[:, 1], j], n) for j in range(3)], 1) / c; v[on] = q[on]
    return v


def vnormal(v, F):
    k = np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]]); n = np.zeros_like(v)
    for c in range(3): np.add.at(n, F[:, c], k)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)


def axis(q): return q.mean(0), np.linalg.svd(q - q.mean(0), full_matrices=False)[2][2]


def loops(F):
    """border loops as ordered lists of points"""
    D = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); s = set(map(tuple, D.tolist())); nxt = {a: b for a, b in D.tolist() if (b, a) not in s}; out = []
    while nxt:
        a, b = nxt.popitem(); L = [a, b]
        while L[-1] in nxt: L.append(nxt.pop(L[-1]))
        if L[-1] == L[0]: L.pop()
        out.append(np.array(L))
    return [q for q in sorted(out, key=len, reverse=True) if len(q) > 8]


def cut(P, neck_w=.083, front=.115, back=.055, sleeve=.60, gap=.006):
    """returns points (at frame G), faces, body vertex of every point, labels of the border loops: waist, neck, two sleeves"""
    V = P["woman_0_body_v"][G].astype(float); BF = P["woman_0_body_f"].astype(int); s0, sn = axis(P["woman_0_sash_v"][G]); sn = sn * np.sign(sn[2]); T = P["woman_0_trim_v"][G]
    t0 = T.mean(0); y = t0 - s0; y -= sn * (y @ sn); y /= np.linalg.norm(y); x = np.cross(y, sn); o = s0; L = (V - o) @ np.stack([x, y, sn], 1); low = ((T - o) @ sn).min(); tx = (T - o) @ x
    from scipy.sparse.csgraph import dijkstra
    arm = np.full(len(V), 9.); BE = edges(BF)[0]; bl = np.linalg.norm(V[BE[:, 0]] - V[BE[:, 1]], axis=1); g0 = coo_matrix((bl, (BE[:, 0], BE[:, 1])), (len(V), len(V))).tocsr()
    hands = []; dh0 = dijkstra(g0, directed=False, indices=int(np.argmax(L[:, 2]))); wb = (np.abs(L[:, 2]) < .03) & (np.linalg.norm(L[:, :2], axis=1) < .2); lb = comps(BF[~wb[BF].any(1)], len(V)); cand = np.where(lb == lb[np.argmax(L[:, 2])], dh0, 0)
    for sg in (-1, 1):                            # how far a point is from the fingertip, measured along the skin: the sleeve ends on one such line
        tip = int(np.argmax(np.where(L[:, 0] * sg > .05, cand, 0))); dt = dijkstra(g0, directed=False, indices=tip); hands.append(np.where((dt > .05) & (dt < .11))[0]); arm = np.minimum(arm, dt - sleeve)
    mid = L[(dh0 > .30) & (dh0 < .33), 0].mean() * .6 + tx.mean() * .4; w = np.abs(L[:, 0] - mid); f = np.clip((L[:, 1] + .0) / .04, 0, 1); shoulder = L[(w < .12) & (w > .07) & (L[:, 2] > .2) & (dh0 > .33), 2].max(); zc = (shoulder - back) * (1 - f) + (shoulder - front) * f; zc = np.minimum(zc, np.where(f > .5, low + .012, zc))
    neck = np.maximum(w - neck_w, zc - L[:, 2]); neck = np.minimum(neck, dh0 - .345); waist = L[:, 2] - .0; phi = np.minimum(np.minimum(arm, neck), waist); which = np.argmin(np.stack([waist, neck, arm]), 0)
    ok = (phi[BF].mean(1) > 0); F = BF[ok]; lb = comps(F, len(V)); main = np.bincount(lb[F[:, 0]]).argmax(); F = F[lb[F[:, 0]] == main]
    for _ in range(4):                            # no teeth: a face hanging on by one edge goes
        E, k = edges(F); b = set(map(tuple, E[k == 1].tolist())); e3 = np.stack([[tuple(sorted((a, c))) in b for a, c in ((f0[0], f0[1]), (f0[1], f0[2]), (f0[2], f0[0]))] for f0 in F.tolist()]).sum(1); F = F[e3 < 2]
    used, F = np.unique(F, return_inverse=True); F = F.reshape(-1, 3); v = V[used] + vnormal(V, BF)[used] * gap; h = phi[used]; which = which[used]; E, k = edges(F); line = E[k == 1]; bd = np.unique(line)
    n = vnormal(v, F)                             # border points slide along the body onto the cutting line
    A = np.zeros((len(v), 3)); m = np.zeros(len(v)); E2 = np.concatenate([E, E[:, ::-1]]); d = v[E2[:, 1]] - v[E2[:, 0]]; dh = h[E2[:, 1]] - h[E2[:, 0]]; l2 = (d ** 2).sum(1)
    for j in range(3): A[:, j] = np.bincount(E2[:, 0], dh * d[:, j] / l2, len(v))
    m = np.bincount(E2[:, 0], minlength=len(v))[:, None]; A = 2 * A / m; A -= n * (A * n).sum(1, keepdims=True); g2 = np.maximum((A ** 2).sum(1), .25); mv = -A * (h / g2)[:, None]; q = np.linalg.norm(mv, axis=1, keepdims=True); mv *= np.minimum(1, .02 / (q + 1e-9)); v[bd] += mv[bd]
    v = smooth(v, F, 6, line=line); v0 = V[used]; n0 = vnormal(V, BF)[used]
    for _ in range(4): v = smooth(v, F, 4, fixed=bd); v += n0 * np.maximum(gap * .8 - ((v - v0) * n0).sum(1), 0)[:, None]
    lp = loops(F); name = {}
    for q in lp: name.setdefault(("waist", "neck", "arm")[np.bincount(which[q], minlength=3).argmax()], []).append(q)
    return v, F, name, dict(o=o, x=x, y=y, z=sn, mid=mid, top=shoulder, hands=hands)


def along(C, step, closed=True):
    """border loop over all frames (f, n, 3) -> evenly spaced points; the spacing is that of the middle frame"""
    X = np.concatenate([C, C[:, :1]], 1) if closed else C; m = X[len(X) // 2]; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(m, axis=0), axis=1))]); n = int(s[-1] / step); g = np.linspace(0, s[-1], n, endpoint=not closed); i = np.clip(np.searchsorted(s, g, "right") - 1, 0, len(s) - 2); u = ((g - s[i]) / (s[i + 1] - s[i] + 1e-12))[None, :, None]
    return X[:, i] * (1 - u) + X[:, i + 1] * u, g, s[-1]


def soft(X, k):
    for _ in range(k): X = (np.roll(X, 1, 1) + 2 * X + np.roll(X, -1, 1)) / 4
    return X


def arc(C): m = C[len(C) // 2]; e = np.linalg.norm(np.roll(m, -1, 0) - m, axis=1); return np.cumsum(e) - e, e.sum()


unit = lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)


def grid(m, n, wrap=True):
    I = np.arange(m * n).reshape(m, n); J = np.roll(I, -1, 1) if wrap else I[:, 1:]; I = I if wrap else I[:, :-1]
    return np.concatenate([np.stack([I[:-1], I[1:], J[1:]], -1).reshape(-1, 3), np.stack([I[:-1], J[1:], J[:-1]], -1).reshape(-1, 3)])


def join(parts):
    V, F, n = [], [], 0
    for v, f in parts: V.append(v); F.append(f + n); n += v.shape[1]
    return np.concatenate(V, 1).astype(np.float32), np.concatenate(F)


def cord(C, N, r=.0048, pitch=.034, lift=.004, sides=8):
    """two ribbons twisted round each other along a closed line. C: line (f,n,3), N: outward direction (f,n,3). returns both strands"""
    g, l = arc(C); k = max(round(l / pitch), 1); T = unit(np.roll(C, -1, 1) - np.roll(C, 1, 1)); N = unit(N - T * (N * T).sum(-1, keepdims=True)); B = np.cross(T, N); out = []
    for ph in (0, np.pi):
        a = (2 * np.pi * k * g / l + ph)[None, :, None]; d = N * np.cos(a) + B * np.sin(a); c = C + N * lift + d * r; e = np.cross(T, d); q = np.linspace(0, 2 * np.pi, sides, endpoint=False)
        ring = np.stack([c + d * np.cos(w) * r * 1.05 + e * np.sin(w) * r * 1.25 for w in q], 2); f, n = ring.shape[:2]; I = np.arange(n * sides).reshape(n, sides); I2 = np.roll(I, -1, 0); J, J2 = np.roll(I, -1, 1), np.roll(I2, -1, 1)
        out.append((ring.reshape(f, n * sides, 3), np.concatenate([np.stack([I, I2, J2], -1).reshape(-1, 3), np.stack([I, J2, J], -1).reshape(-1, 3)])))
    return out


def frill(C, N, down, width=.022, waves=.021, amp=.0055, rows=5, seed=1):
    """a gathered strip hanging from a closed line; down: direction of the strip"""
    C2 = C; g, l = arc(C); n = C.shape[1]; k = max(round(l / waves), 3); rng = np.random.default_rng(seed); p = 2 * np.pi * g / l; ph = k * p + .9 * np.sin(3 * p + rng.uniform(0, 6)) + .5 * np.sin(7 * p + rng.uniform(0, 6)); A = amp * (1 + .35 * np.sin(5 * p + rng.uniform(0, 6))); R = []
    for j in range(rows):
        h = j / (rows - 1); w = (A * h ** .7 * np.sin(ph + .5 * h))[None, :, None]; R.append(C2 + down * width * h * (1 - .1 * h) + N * (w + .004 * h) + np.cross(N, down) * (A * .5 * h * np.cos(2 * ph))[None, :, None])
    return np.concatenate(R, 1), grid(rows, n)


def strip(P, S, w):
    """ribbon with middle line P (f,n,3) and sideways direction S; w: half width per point"""
    a = S * np.reshape(w, (1, -1, 1)); n = P.shape[1]; I = np.arange(n - 1); return np.concatenate([P - a, P + a], 1), np.concatenate([np.stack([I, I + 1, I + 1 + n], 1), np.stack([I, I + 1 + n, I + n], 1)])


def bow(A, N, U, size=.035, tail=.075, seed=0, fps=23.976):
    """bow at the points A (f,3) facing N, U = up on the cloth. Loops and knot ride on the cloth, the tails swing by themselves"""
    N, U = unit(N), unit(U - N * (N * U).sum(-1, keepdims=True)); X = np.cross(U, N); f = len(A); E = lambda x, u, n: A[:, None] + X[:, None] * np.reshape(x, (1, -1, 1)) + U[:, None] * np.reshape(u, (1, -1, 1)) + N[:, None] * np.reshape(n, (1, -1, 1)); parts = []; rng = np.random.default_rng(seed)
    for sg in (-1, 1):
        q = np.linspace(0, 1, 15); lx = sg * size * np.sin(np.pi * q) ** .8 * (1 - .06 * q); ln = .006 + .011 * np.sin(2 * np.pi * q); lu = size * (.10 + .28 * np.sin(np.pi * q)) * (1 if sg > 0 else .8); tilt = U[:, None] * .95 + X[:, None] * -.3 * sg; parts.append(strip(E(lx, lu, ln), np.repeat(tilt, 15, 1), .0045 + .0075 * np.sin(np.pi * q)))
        n = 8; L = tail * (1 if sg > 0 else .82) / (n - 1); d0 = unit(X * sg * .35 - U); x = A[0] + N[0] * .006 + d0[0] * L * np.arange(n)[:, None]; old = x.copy(); rec = []; sub = 8; dt = 1 / fps / sub      # tails
        for i in range(-24, f):
            a0, a1 = A[max(i - 1, 0)] + N[max(i - 1, 0)] * .006, A[max(i, 0)] + N[max(i, 0)] * .006; m = N[max(i, 0)]; dd = d0[max(i, 0)]
            for s in range(1, sub + 1):
                v = (x - old) * (1 - 3.5 * dt); old = x.copy(); x = x + v + np.array([0, 0, -9.81]) * dt * dt; x[0] = a0 + (a1 - a0) * s / sub; x[1] = x[0] + dd * L
                for _ in range(6):
                    for c in range(1, n - 1): e = x[c + 1] - x[c]; ln_ = np.linalg.norm(e) + 1e-9; k = (ln_ - L) / ln_; x[c + 1] -= e * k * (1. if c == 1 else .5); x[c] += e * k * (0. if c == 1 else .5)
                    g = np.maximum(.004 - (x - x[0] + m * .006) @ m, 0); x[2:] += (m * g[:, None])[2:]
            if i >= 0: rec.append(x.copy())
        P = np.stack(rec); T = unit(np.gradient(P, axis=1)); S = unit(np.cross(np.repeat(N[:, None], n, 1), T)); parts.append(strip(P, S, np.linspace(.004, .0075, n)))
    a = np.linspace(0, 2 * np.pi, 10, endpoint=False); b = np.linspace(-.3 * np.pi, .3 * np.pi, 5); kx = np.concatenate([.006 * np.cos(a) * np.cos(q) for q in b]); kn = np.concatenate([.009 + .006 * np.sin(a) * np.cos(q) for q in b]); ku = np.concatenate([np.full(10, .010 * np.sin(q)) for q in b]) + size * .1; parts.append((E(kx, ku, kn), grid(5, 10)))
    return join(parts)


if __name__ == "__main__":
    P = np.load("runs/dance/people.npz"); v, F, name, fr = cut(P); print("TOP", len(v), len(F), {k: [len(q) for q in a] for k, a in name.items()}); E = edges(F)[0]; l = np.linalg.norm(v[E[:, 0]] - v[E[:, 1]], axis=1) * 1000; print("edge mm", np.percentile(l, [0, 5, 50, 95, 100]).round(1))
    np.savez("runs/dance/dress_c.npz", woman_0_top_v=np.broadcast_to(v.astype(np.float32), (296, *v.shape)), woman_0_top_f=F, hide=np.array(["woman_0_bow", "woman_0_cuffs", "woman_0_pendant", "woman_0_trim", "woman_0_sashbow"]))
