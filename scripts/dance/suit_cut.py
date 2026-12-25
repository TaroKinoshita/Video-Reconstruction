"""Cuts the man's suit on a neutral standing pose (src/vrecon/analysis/tailor.py) after the film: square shoulders, double-breasted, wide trousers.
nedo python: suit_cut.py -> runs/dance/suit_cut.npz: rest shapes, trims, the neutral body and the way from it into the first frame."""
import sys; from pathlib import Path; sys.path[:0] = [str(Path(__file__).parent), "src"]
import argparse, numpy as np, torch
from common import PEOPLE, D
from vrecon.analysis import tailor as T, garment as G
from vrecon.analysis.garment import KP, unit, trunk_axes, vertex_normals
A = argparse.ArgumentParser(); A.add_argument("--grid", type=float, default=.014); A.add_argument("--hem", type=float, default=-.19); A.add_argument("--close", type=float, default=.40); A.add_argument("--wide", type=float, default=.030); A.add_argument("--first", type=int, default=1); A.add_argument("--out", default="suit_cut.npz"); a = A.parse_args(); T.GRID = a.grid


class Cloth(T.Cloth):                       # same as tailor.Cloth, distances on the graphics card so that a finer grid is quick
    def __init__(s, V, K, F, lab, TR, f=None):
        s.V, s.K, s.F, s.lab, s.T = V, K, F, lab, TR
        if f is not None: return
        s.M = np.stack([TR.side, TR.front, TR.up]); q = (V - TR.pel) @ s.M.T; on = q[:, 2] < 1.2 * TR.size; s.lo = q[on].min(0) - .12; s.n = np.ceil((q[on].max(0) + .12 - s.lo) / T.GRID).astype(int)
        X = np.stack(np.meshgrid(*[np.arange(k) for k in s.n], indexing="ij"), -1).reshape(-1, 3) * T.GRID + s.lo; N = vertex_normals(V, F) @ s.M.T; t = lambda x: torch.as_tensor(np.ascontiguousarray(x), dtype=torch.float32, device="cuda"); Q, NN, f = t(q), t(N), []
        for k in range(0, len(X), 8000):
            x = t(X[k:k + 8000]); j = torch.cdist(x, Q).argmin(1); d = x - Q[j]; h = (d * NN[j]).sum(1); r = d.norm(dim=1); f.append(torch.where(r < .02, h, h.sign() * r).cpu().numpy())
        s.X = X @ s.M + TR.pel; s.set(np.concatenate(f).reshape(s.n))
    def but(s, f): c = Cloth(s.V, s.K, s.F, s.lab, s.T, f=f); c.M, c.lo, c.n, c.X = s.M, s.lo, s.n, s.X; return c.set(f)


def pose(V, K, F, lab, u):
    """tailor.neutral, only the share u of the way there (0: V itself). Same vertices and key points."""
    pel, down, front = trunk_axes(K); side = np.cross(-down, front); side = side if side @ (K[5] - K[6]) > 0 else -side
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); n = np.bincount(E.ravel(), minlength=len(V)).astype(float); K1 = K.copy(); sh = np.zeros_like(V)
    def mix(d, to): d, to = unit(d), unit(to); w = np.arccos(np.clip(d @ to, -1, 1)); return d if w < 1e-6 else (np.sin((1 - u) * w) * d + np.sin(u * w) * to) / np.sin(w)
    for g, s in ((1, "l"), (-1, "r")):
        for far, near, chain, to in ((("fore", "hand"), ("arm",), ("sho", "elb", "wri"), unit(.80 * down + .60 * g * side)), (("shin", "foot"), ("thigh",), ("hip", "kne", "ank"), unit(down + .24 * g * side))):
            A_, b, c = (K[KP[s + j]] for j in chain); R1, R2 = T.turn(b - A_, mix(b - A_, to)), T.turn(c - b, mix(c - b, to)); b1 = A_ + R1 @ (b - A_)
            for parts, o, o1, R in ((near, A_, A_, R1), (far, b, b1, R2)):
                w = np.isin(lab, [s + q for q in parts]).astype(float)
                for _ in range(24): w = .5 * w + .5 * (np.bincount(E[:, 0], w[E[:, 1]], len(V)) + np.bincount(E[:, 1], w[E[:, 0]], len(V))) / np.maximum(n, 1)
                sh += w[:, None] * ((V - o) @ R.T + o1 - V)
            K1[KP[s + chain[1]]], K1[KP[s + chain[2]]] = b1, b1 + R2 @ (c - b)
    return V + sh, K1


P = np.load(PEOPLE); B, F = P["man_0_body_v"].astype(float), P["man_0_body_f"].astype(int); S = np.load("runs/auto/F062/stage.npz", allow_pickle=True); BV, BK = S["body_0_v"].astype(float), S["kp_0"].astype(float)
q = G.label_pose(BK); lab = G.tidy(G.part_labels(BV[q], BK[q]), F)


def keys(f):
    """key points of our frame f, taken over from the sample with the most similar body"""
    c = lambda v: v - v.mean(0); i = int(np.argmin([np.abs(c(BV[t][::40]) - c(B[f][::40])).mean() for t in range(len(BV))])); return T.carry(BK[i], np.arange(len(F) // 2 + 2)[:len(B[f])], BV[i], [B[f]], spacing=.06)[0].astype(float)


def bent(K):
    pel, down, _ = trunk_axes(K); side = unit(K[5] - K[6]); to = lambda x, y, d: unit(K[KP[y]] - K[KP[x]]) @ unit(d)
    return sum(to(s + "sho", s + "elb", .8 * down + .6 * g * side) + to(s + "elb", s + "wri", down) + to(s + "hip", s + "kne", down) + to(s + "kne", s + "ank", down) for s, g in (("l", 1), ("r", -1)))
g = int(np.argmax([bent(K) for K in BK])); g = int(S["body_0_t"][g]); V, K = pose(B[g], keys(g), F, lab, 1.); print("CUT on frame", g + 1)
TR = T.Trunk(V, K, lab); C = Cloth(V, K, F, lab, TR); size = TR.size; coord = lambda X: (X - TR.pel) @ C.M.T; wid = .5 * np.linalg.norm(K[5] - K[6])
neck = unit(TR.up + .35 * TR.front)


def along(X, s, x, y): L = K[KP[s + y]] - K[KP[s + x]]; t = (X - K[KP[s + x]]) @ L / (L @ L); return t, np.linalg.norm(X - K[KP[s + x]] - t[:, None] * L, axis=1), np.linalg.norm(L)


def where(hem, top, arm=None, leg=None, front=None, throat=None):   # tailor.dress's rule: metres from the nearest edge of the garment
    def f(X):
        q = coord(X); h, limb, s = q[:, 2] / size, np.zeros(len(X), bool), np.full(len(X), 9.)
        for z in "lr":
            t, d, L = along(X, z, "sho", "wri"); S0 = K[KP[z + "sho"]]; off = np.where(t > 0, np.maximum((S0 - X) @ unit(unit(K[KP[z + "wri"]] - S0) + TR.up), d - .15), 9); limb |= (off < 0) & (t > .3); s = np.minimum(s, np.maximum((arm or 0.) * L - t * L, off))
        s = np.where(limb, s, np.minimum(s, np.minimum((h - hem) * size, (top - h) * size)))
        if leg:
            for z in "lr": t, d, L = along(X, z, "hip", "ank"); s = np.where((h < 0) & (np.sign(q[:, 0]) == (1 if z == "l" else -1)), np.minimum(s, (leg - t) * L), s)
        if throat is not None: s = np.where(h > .8, np.minimum(s, np.maximum(throat - (X - K[69]) @ neck, np.abs(q[:, 0]) - .095)), s)
        if front is not None: s = np.where((q[:, 1] > 0) & ~limb, np.minimum(s, np.abs(q[:, 0]) - front(h)), s)
        return s
    return f


soft = C.soft(.8 * .018 / T.GRID); hang = soft.hull(); out = {}
wide = lambda t: a.wide * np.interp(t, [.1, .22, .4, .6, 1], [.1, .45, .8, .8, .50])                     # trousers: wide from the thigh down, straight to the shoe
legs = soft.but(np.where(((C.X - TR.pel) @ TR.up / size).reshape(C.n) > .05, T.least(soft.f, hang.f + .006, .02), soft.f)).limbs("legs", wide, .016, .010); out["trousers"] = legs.cut(.011, where(-9, .16, leg=.985), 0)[:2]
opened = lambda h: np.where(h > a.close, .004 + .118 * (h - a.close), -1.)
J = hang.but(np.minimum(hang.f, legs.f + .004)); J = J.limbs("arms", lambda t: np.interp(t, [.1, .4, 1], [.001, .010, .012]), .032)
q = coord(J.X); h, x = (q[:, 2] / size).reshape(J.n), np.abs(q[:, 0]).reshape(J.n); f = J.f - .006 * np.clip((.55 - h) / .5, 0, 1) * (x < wid + .08) - .010 * np.clip((.2 - h) / .4, 0, 1) * (x < wid + .08)   # boxy: hangs off the chest, flares a little at the hem
for s, sg in (("sho", 1), ("sho", -1)):                                                        # padded shoulders: a flat pad out to the sleeve head
    k = coord(K[KP["l" + s if sg > 0 else "r" + s]][None])[0]; e = np.sqrt((np.maximum(np.abs(q[:, 0] - (k[0] - sg * .022)) - .045, 0)) ** 2 + ((q[:, 1] - k[1] + .004) * .75) ** 2 + ((q[:, 2] - k[2] - .006)) ** 2) - .048
    f = T.least(f, e.reshape(J.n), .075)
J = J.but(f).soft(1.3 * .018 / T.GRID); inside = where(a.hem, 1.2, .945, front=opened, throat=.028); out["jacket"] = J.cut(.013, inside, 0)[:2]


def clean(v, f, least=.45):
    """without slivers: edges much shorter than the grid drawn together (corners on the hem stay on the hem)"""
    def single(f):                      # an edge has two faces at most; what is loose after that goes
        while True:
            E = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); u, i, k = np.unique(E, axis=0, return_inverse=True, return_counts=True); bad = np.flatnonzero(k > 2)
            if not len(bad): return T.biggest(f, len(v))
            on = np.flatnonzero(i.ravel() == bad[0]) % len(f); A_ = np.linalg.norm(np.cross(v[f[on, 1]] - v[f[on, 0]], v[f[on, 2]] - v[f[on, 0]]), axis=1); f = np.delete(f, on[np.argmin(A_)], 0)
    f = single(f)
    for _ in range(12):
        E = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); u, k = np.unique(E, axis=0, return_counts=True); L = np.linalg.norm(v[u[:, 0]] - v[u[:, 1]], axis=1); hem = np.zeros(len(v), bool); hem[u[k == 1]] = True; nb = {}
        for x, y in u: nb.setdefault(x, set()).add(y); nb.setdefault(y, set()).add(x)
        to, used, n = np.arange(len(v)), np.zeros(len(v), bool), 0
        for i in np.argsort(L):
            if L[i] > least * T.GRID: break
            x, y = u[i]; both = hem[x] and hem[y]
            if used[x] or used[y] or (both and k[i] != 1) or len(nb[x] & nb[y]) != (1 if k[i] == 1 else 2) or min(len(nb[z]) for z in nb[x] & nb[y]) < (3 if k[i] == 1 else 5): continue
            if any(used[z] for z in nb[x] | nb[y]): continue
            if hem[y] and not hem[x]: x, y = y, x
            v[x] = v[x] if hem[x] and not hem[y] else (v[x] + v[y]) / 2; to[y] = x; used[[x, y]] = True; used[list(nb[x] | nb[y])] = True; n += 1
        f = to[f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
        f = single(f)
        if not n: break
    E = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); u, k = np.unique(E, axis=0, return_counts=True); print("CUT cleaned: edges in more than two faces", int((k > 2).sum()), "shortest mm", round(float(np.linalg.norm(v[u[:, 0]] - v[u[:, 1]], axis=1).min() * 1000), 1))
    q, k = np.unique(f, return_inverse=True); return v[q], k.reshape(-1, 3)


for n in ("trousers", "jacket"): out[n] = clean(*out[n])


def panel(z, l, r, off, cols, thin=None):
    """a flat piece on the front from x = l to r at the heights z; off: how far out per column; double-sided"""
    z = np.asarray(z, float); l, r = np.broadcast_to(l, z.shape), np.broadcast_to(r, z.shape); X = l[:, None] + np.linspace(0, 1, cols) * (r - l)[:, None]; H = np.repeat(z[:, None], cols, 1); o = np.broadcast_to(off, X.shape).ravel()
    q = J.lay(TR.at(TR.angle(X, H), H, .02).reshape(-1, 3), .013 + o); return q, T.grid_faces(len(z), cols)


c = a.close; lap = []; zp, tip = .74, (.150, .845)                                             # peaked lapels: x and height of the point
def leaf(I_, O_, s, lift):
    """rows from the inner line to the outer line, both (n, 2) in (metres from the middle, height)"""
    k = np.linspace(0, 1, 11)[None, :, None]; Q = I_[:, None] * (1 - k) + O_[:, None] * k; X, Z = Q[..., 0], Q[..., 1]; o = lift + .004 * np.sin(np.pi * .85 * k[..., 0]); return J.lay(TR.at(TR.angle(s * X, Z), Z, .02).reshape(-1, 3), .013 + np.broadcast_to(o, X.shape).ravel()), T.grid_faces(len(I_), 11)
for s in (-1, 1):
    lift = .0055 if s > 0 else .0035; b = c - (.035 if s > 0 else 0); n = 26; z = np.linspace(b, zp, n); I_ = np.stack([np.where(z > c, opened(z) - .006, -.05 * np.clip((c - z) / .035, 0, 1) if s > 0 else 0), z], 1)
    u = np.linspace(0, 1, n); O_ = np.stack([I_[0, 0] + .003 + (tip[0] - I_[0, 0] - .003) * (u + .10 * np.sin(np.pi * u)), b + (tip[1] - b) * u], 1); lap.append(leaf(I_, O_, s, lift))
    z = np.linspace(zp + .012, .975, 10); I2 = np.stack([opened(z) - .006, z], 1); v = np.linspace(0, 1, 10); notch = I_[-1] + .52 * (O_[-1] - I_[-1]) + [0, .014]; O2 = notch + v[:, None] * (np.array([opened(.975) + .052, .985]) - notch); lap.append(leaf(I2, O2, s, lift + .001))
out["lapels"] = T.join(*lap); out["coatcollar"] = T.collar(J, .012, .014, .042, .052, .003)
z = np.linspace(a.hem + .006, c + .0, 30); out["front"] = panel(z, -.078 + .012 * np.clip((a.hem + .05 - z) / .05, 0, 1) ** 2, .03, .0045 * np.clip(1 - np.linspace(0, 1, 9)[None], 0, 1) ** .4 + .0006, 9)
out["flaps"] = T.join(*[panel(np.linspace(-.005, .075, 5), s * .088, s * .185, .0035 + .0008 * np.linspace(1, 0, 5)[:, None], 9) for s in (-1, 1)])
m = lambda x, h, r, o: T.mark(J, x, h, r, r, .013 + o); out["buttons"] = T.join(*[m(s * x, h, .0105, .0055 if s < 0 else .003) for h, x in ((.53, .078), (.355, .062), (.185, .062)) for s in (-1, 1)])
out["pocketsquare"] = T.mark(J, .118, .70, .022, .012, .016, "square")
bk = keys(a.first - 1); way = np.stack([pose(B[a.first - 1], bk, F, lab, u)[0] for u in np.linspace(1, 0, 13)]); X = {n: v for n, (v, _) in out.items()}
for n, (v, f) in out.items(): print("CUT", n, len(v), len(f), "z", np.round([v[:, 2].min(), v[:, 2].max()], 2))
np.savez(D / a.out, body=V, keys=K, lab=lab.astype("U8"), way=way, frame=g, up=TR.up, pel=TR.pel, size=size, axes=C.M, **{n + "_v": v for n, (v, f) in out.items()}, **{n + "_f": f for n, (v, f) in out.items()})
