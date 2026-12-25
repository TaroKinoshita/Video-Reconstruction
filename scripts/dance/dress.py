"""The woman's dress: bodice, skirt and petticoat as cloth, with cords, frills and bows sewn on.
nedo python: dress.py [--last N] [--out FILE in runs/dance] [--only top|skirt (the other part is taken from the same file)]"""
import argparse, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); import torch, nedo_run as R
from common import *   # noqa
import dress_top as T
GRABS = [(0, 7, 15, .24), (0, 55, 64, .22), (1, 89, 102, .16), (0, 105, 116, .22)]
# (hand, first frame, last frame, how far below the hand the cloth is taken and drawn up): the film's hand holds the skirt. hand 0 = her left, 1 = her right


def leg_points(body):
    """ankle and knee points of both legs, found on the frame where she stands most evenly on two straight legs: [[ankle a, ankle b], [knee a, knee b]]"""
    best = (9., None)
    for f in range(0, len(body), 2):
        x = body[f]; h = x[:, 2] - x[:, 2].min(); L = []; cost = 0
        for lo, hi in ((.10, .15), (.46, .52)):
            i = np.where((h > lo) & (h < hi))[0]; q = x[i, :2]; s = q[0] * 0 + q.mean(0); c = np.stack([q[np.argmin(q @ (u := np.linalg.svd(q - s, full_matrices=False)[2][0]))], q[np.argmax(q @ u)]])
            for _ in range(5): k = np.linalg.norm(q[:, None] - c, axis=2).argmin(1); c = np.stack([q[k == j].mean(0) if (k == j).any() else c[j] for j in (0, 1)])
            L.append(([i[k == 0], i[k == 1]], c)); cost += sum(np.ptp(q[k == j], 0).max() for j in (0, 1) if (k == j).any()) + (0 if np.linalg.norm(c[0] - c[1]) > .1 else 1) + abs((k == 0).mean() - .5)
        (A, ca), (K, ck) = L; swap = np.linalg.norm(ca - ck) > np.linalg.norm(ca - ck[::-1]); cost += np.linalg.norm(ca - (ck[::-1] if swap else ck))
        if cost < best[0]: best = (cost, [A, K[::-1] if swap else K], f)
    print("legs found on frame", best[2] + 1, "cost", round(float(best[0]), 2), [[len(q) for q in L] for L in best[1]], flush=True); return best[1]


def T_normal(v, F): F = torch.as_tensor(np.asarray(F), dtype=torch.long, device=v.device); n = torch.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]], dim=1); return n / (n.norm(dim=1, keepdim=True) + 1e-12)


def pad(a, V): return np.concatenate([np.repeat(V[:1], a.first, 0), V]) if a.first else V


def T_out(p, c): d = (p - c) * p.new_tensor([1, 0, 1]); return d / (d.norm() + 1e-6)


def bodice(a, P, body, BF, v, F, name):
    """fitted cloth: held at waist, neck and shoulders, free elsewhere"""
    (v,), F = halve([v], F); v = T.smooth(v, F, 2, fixed=border(F)); lp = T.loops(F); s = Skin(body, BF, T.G, v); lz = v[:, 2]; k = {"waist": None, "neck": None, "arm": []}
    for q in lp: d = {n: min(np.linalg.norm(v[q][:, None] - V0, axis=2).min(1).mean() for V0 in L) for n, L in name.items()}; b = min(d, key=d.get); k[b] = k[b] + [q] if b == "arm" else q
    gap = np.clip(s.gap, .005, .02); X0 = s.at(a.first, gap); rest = T.smooth(s.at(T.G, gap), F, 2, fixed=border(F)) * np.array([1.02, 1.02, 1.03]); C = np.stack([s.at(f, gap) for f in range(a.last)])
    pins = k["waist"]; near = np.where(v[:, 2] > v[k["neck"]][:, 2].max() - .05)[0]
    c = np.full(len(v), a.cling); c[near] = 10.; c[k["neck"]] = 60.; free = np.setdiff1d(np.arange(len(v)), pins)
    SC, PC = R.SolverConfig, R.PhysicsConfig; R.SolverConfig = lambda **q: SC(**{**q, "dat": False}); R.PhysicsConfig = lambda **q: PC(**q, cloth_contact_stiffness=0.)         # a fitted bodice gets caught in the armpits when it collides with itself: only the body counts
    V = R.solve(rest, F, X0, body, BF, pins, C[:, pins], frames=range(a.first, a.last), pre=10, sub=8, iters=14, air=.5, soft=(free, C[:, free], c[free]), density=.2, tri_ke=15., tri_ka=20., bend=np.full(len(v), a.topbend), friction=.3, damping=1., log="top"); R.SolverConfig, R.PhysicsConfig = SC, PC; return pad(a, V), F, k, v


def skirt(a, P, body, BF, ring, hands):
    """ring: waist line on every frame"""
    top = smooth_ring(ring, a.na, 2); c = top.mean(1, keepdims=True); o = top - c; o[..., 2] = 0; o = T.unit(o); top = top + o * .004; na2, nr2 = a.na * 3 // 4, a.nr * 3 // 4; under = smooth_ring(ring, na2, 2) - np.array([0, 0, .012]); X, F, s = cone(top[a.first], a.length, a.nr, a.flare, 3)
    Xp, Fp, sp = cone(under[a.first], a.length * .95 - .012, nr2, a.flare * .98, 4); X0 = np.concatenate([X, Xp]); F0 = np.concatenate([F, Fp + len(X)]); pins = np.concatenate([np.arange(a.na), len(X) + np.arange(na2)]); W = np.concatenate([top, under], 1)[:a.last]; C = R.Y(c[:, 0]); h = np.concatenate([np.repeat(s, a.na), np.repeat(sp, na2)])
    rr = torch.as_tensor(np.concatenate([np.repeat(s, a.na) * a.puff + .13, np.repeat(sp, na2) * a.puff + .12]).astype(np.float32), device=R.dev)[:, None]; w = torch.as_tensor((np.concatenate([np.full(len(X), .35), np.full(len(Xp), 1.)]) * np.clip(h / a.length, 0, 1)).astype(np.float32), device=R.dev)[:, None]; H = [R.Y(body[:, q].mean(1)) for q in hands]; held = {}; MB = R.Y(P["man_0_body_v"]); MF = P["man_0_body_f"]; near_man = {}; legs = leg_points(body)
    legs = [[R.Y(body[:, q].mean(1)) for q in L] for L in legs]; stand = [float(q[:, 1].median()) for q in legs[0]]
    def force(x, v, f):
        q = x - C[f]; q = q * q.new_tensor([1, 0, 1]); r = q.norm(dim=1, keepdim=True) + 1e-6; out = a.stiff * w * ((rr - r) / rr).clamp(0, 1) * q / r          # net petticoat pushes the cone open while it is narrower than it wants to be
        for an, kn, s0 in zip(*legs, stand):     # a raised leg: the skirt slides up along the shin to the knee, as in the film's kicks
            e = float(((an[f][1] - s0 - .06) / .25).clamp(0, 1))
            if e > 0: b = an[f]; g = kn[f] - b; l = g.norm(); g = g / l; u = (x - b) @ g; near = (x - b - g * u[:, None]).norm(dim=1); m = (e * a.kick * ((.34 - near) / .14).clamp(0, 1) * ((l * 1.05 - u) / .10).clamp(0, 1) * ((u + .3) / .1).clamp(0, 1))[:, None]; out = out + m * ((g + g.new_tensor([0, .7, 0])) * 2.2 - v)
        if not a.alone:                          # the partner in his suit is in the way: a soft push, so that nothing can catch on him
            import warp as wp
            if near_man.get("f") != f: near_man.update(f=f, m=wp.Mesh(wp.from_torch(MB[f].contiguous(), dtype=wp.vec3), wp.array(MF.ravel().astype(np.int32), dtype=int, device="cuda")), v=MB[f], n=T_normal(MB[f], MF))
            k = len(x); dd = torch.zeros(k, device=R.dev); ff = torch.zeros(k, dtype=torch.int32, device=R.dev); uv_ = torch.zeros(k, 3, device=R.dev); wp.launch(R.nearest, k, [near_man["m"].id, wp.from_torch(x.contiguous(), dtype=wp.vec3), wp.from_torch(dd), wp.from_torch(ff), wp.from_torch(uv_, dtype=wp.vec3)], device="cuda")
            nn = near_man["n"][ff.long()]; dp = (.026 - dd).clamp(0, .08)[:, None]; vn = (v * nn).sum(1, keepdim=True); out = out + (dp > 0) * nn * ((dp * 22 - vn).clamp(0) * 150)
        for n, (hd, f0, f1, drop) in enumerate(GRABS):
            if f0 - 1 <= f < f1:                 # a hand holds a bunch of the skirt
                p = H[hd][f]
                if n not in held: d = (x[:len(X)] - p + p.new_tensor([0, drop, 0])).norm(dim=1); d[:a.na * 6] = 9; i = d.topk(30, largest=False).indices; held[n] = (i, (x[i] - x[i].mean(0)) * .45, x[i].mean(0) - p, f); print("hand", hd, "takes the skirt at frame", f + 1, "nearest", round(float(d.min()), 3), "row", int(i[0]) // a.na, flush=True)
                i, off, d0, fs = held[n]; u = max(0., 1 - (f - fs) / 4); g = p + off + d0 * u + T_out(p, C[f]) * .035 * (1 - u); out[i] = out[i] + ((g - x[i]) * 40 - v[i]) * 80
        return out
    V = R.solve(X0, F0, X0, body, BF, pins, W, frames=range(a.first, a.last), pre=a.pre, sub=a.sub, iters=a.iters, air=a.air, force=force, bend=np.concatenate([np.full(len(X), a.crisp), np.full(len(Xp), a.net)]), log="skirt"); V = pad(a, V)
    uv = np.stack([np.tile(np.arange(a.na) / a.na, a.nr), np.repeat(s, a.na)], 1); return V[:, :len(X)], V[:, len(X):], uv, nr2, na2


def clear(X, S, SF, gap, side, reach=.03):
    """sewn-on parts X (f,n,3) kept on one side (1 outside, -1 inside) of the cloth S by at least gap"""
    from scipy.spatial import cKDTree
    X = X.astype(float)
    for f in range(len(X)):
        N = T.vnormal(S[f].astype(float), SF) * side; d, i = cKDTree(S[f]).query(X[f], workers=4); h = ((X[f] - S[f][i]) * N[i]).sum(1); X[f] += N[i] * (np.clip(gap - h, 0, .02) * (d < reach))[:, None]
    return X


def under(X, m, S, SF, side, gap=.004, rows=14, win=.05):
    """lace X (f, rings*m, 3) kept inside the skirt S (f,nr,na,3). Only the skirt right in front of each point counts, so a folded skirt cannot throw it out"""
    f, nr, na = S.shape[:3]; X = X.astype(float).reshape(f, -1, m, 3); w = int(win * na); co = (np.round(np.arange(m) / m * na).astype(int)[:, None] + np.arange(-w, w + 1)) % na
    for q in range(f):
        N = T.vnormal(S[q].reshape(-1, 3).astype(float), SF).reshape(nr, na, 3) * side; P0, N0 = [Y[-rows:][:, co].transpose(1, 0, 2, 3).reshape(m, -1, 3) for Y in (S[q], N)]
        for _ in range(2):
            d = np.linalg.norm(X[q][:, :, None] - P0[None], axis=3); i = d.argmin(2); d = d.min(2); c = np.arange(m)[None]; h = ((X[q] - P0[c, i]) * N0[c, i]).sum(-1); k = np.clip(gap - h, 0, .012) * (d < .02) * (h > -.018); k = (np.roll(k, 1, 1) + k + np.roll(k, -1, 1)) / 3 * .5 + k * .5; X[q] += N0[c, i] * k[..., None]
        d = np.linalg.norm(X[q][:, :, None] - P0[None], axis=3); i = d.argmin(2); d = d.min(2); bad = ((((X[q] - P0[c, i]) * N0[c, i]).sum(-1) < .0015) & (d < .025)).reshape(-1, 4, m).any(1)      # where the frill has no room in a tight fold it is drawn in to its seam
        w0 = np.stack([np.max([np.roll(bad, s, 1) for s in range(-4, 5)], 0)]).squeeze(0).astype(float); w0 = np.mean([np.roll(w0, s, 1) for s in range(-3, 4)], 0); Z = X[q].reshape(-1, 4, m, 3); X[q] = (Z[:, :1] + (Z - Z[:, :1]) * (1 - w0[:, None, :, None])).reshape(X[q].shape)
    return X.reshape(f, -1, 3)


def sew(a, V, F, k, v, fr, sk, pe, nr2, na2):
    n = len(V); N = np.stack([T.vnormal(x.astype(float), F) for x in V]); O = {}; cords, pinks, frills, bows = [], [], [], []
    def frame(q, step):                          # evenly spaced points on a border, outward direction and the direction off the cloth's edge
        C, g, l = T.along(V[:, q].astype(float), step); X = np.concatenate([N[:, q], N[:, q[:1]]], 1); m = np.concatenate([V[n // 2][q], V[n // 2][q[:1]]]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(m, axis=0), axis=1))]); i = np.clip(np.searchsorted(s, g, "right") - 1, 0, len(s) - 2); u = ((g - s[i]) / (s[i + 1] - s[i] + 1e-12))[None, :, None]; M = T.unit(T.soft(X[:, i] * (1 - u) + X[:, i + 1] * u, 4)); C = T.soft(C, 2); t = T.unit(np.roll(C, -1, 1) - np.roll(C, 1, 1)); d = np.cross(t, M); inner = V[n // 2].mean(0); mid = C[n // 2].mean(0); return C, M, d
    E = T.edges(F)[0]; SF = T.grid(a.nr, a.na); q0 = sk[0].reshape(a.nr, a.na, 3); sd = np.sign((T.vnormal(sk[0].astype(float), SF).reshape(a.nr, a.na, 3)[5] * (q0[5] - q0[5].mean(0))).sum()); FR = T.grid(8, a.na)
    def off(q, C, d):                            # sign of d so that it leaves the cloth
        i = q[0]; nb = np.setdiff1d(np.concatenate([E[E[:, 0] == i, 1], E[E[:, 1] == i, 0]]), q); g = np.argmin(np.linalg.norm(C[n // 2] - V[n // 2][i], axis=1)); return d * -np.sign(((V[n // 2][nb].mean(0) - V[n // 2][i]) * d[n // 2][g]).sum())
    for name, L in (("neck", [k["neck"]]), ("waist", [k["waist"]]), ("arm", k["arm"])):
        for j, q in enumerate(L):
            C, M, d = frame(q, .0035); d = off(q, C, d)
            if name == "waist": C = T.soft(clear(T.soft(clear(C + M * .008, sk[:, :8 * a.na], FR, .009, sd), 6), sk[:, :8 * a.na], FR, .008, sd), 4)
            x, y = T.cord(C, M, r=.0044 if name != "arm" else .0042); cords.append(x); pinks.append(y)
            if name == "arm": C2, M2, d2 = frame(q, .0025); frills.append(T.frill(C2, M2, T.unit(off(q, C2, d2) + M2 * .35), seed=j + 1))
            m = T.along(v[None, q].repeat(n, 0), .0035)[0][n // 2]; Lc = (m - fr["o"]) @ np.stack([fr["x"], fr["y"], fr["z"]], 1); fz = C.shape[1]
            left = fr["left"]
            if name == "neck": g = np.argmin(np.abs(Lc[:, 0] - fr["mid"] - left * .055) + 2 * np.abs(Lc[:, 2] - Lc[:, 2].min()))
            elif name == "waist": g = np.argmin(np.abs(Lc[:, 0] - fr["mid"] - left * .05) - Lc[:, 1])
            else: g = np.argmax(np.abs(Lc[:, 0]))
            g = min(int(g * fz / len(m)), fz - 1); up = np.repeat(np.array([[0, 0, 1.]]), n, 0) if name == "waist" else -d[:, g] if name != "neck" else d[:, g]; bows.append(T.bow(C[:, g] + M[:, g] * .008, M[:, g], up, size=.046 if name != "arm" else .036, tail=.12 if name == "waist" else .085, seed=j))
    O["woman_0_cord_v"], O["woman_0_cord_f"] = T.join(cords); O["woman_0_cordpink_v"], O["woman_0_cordpink_f"] = T.join(pinks); O["woman_0_ruffles_v"], O["woman_0_ruffles_f"] = T.join(frills); O["woman_0_ribbons_v"], O["woman_0_ribbons_f"] = T.join(bows)
    G2 = pe.reshape(n, nr2, na2, 3); C = np.repeat(G2[:, -2:].astype(float), 1, 1); hem = C[:, 1]; dn = T.unit(T.soft(C[:, 1] - C[:, 0], 2)); t = T.unit(np.roll(hem, -1, 1) - np.roll(hem, 1, 1)); M = T.unit(np.cross(t, dn)); st = 4; up = lambda q: np.stack([q * (1 - i / st) + np.roll(q, -1, 1) * (i / st) for i in range(st)], 2).reshape(n, -1, 3)       # lace at the petticoat's hem
    f0 = []
    for r0, w0, sd in ((-1, .030, 5), (-6, .034, 6)):
        ln = G2[:, r0].astype(float); dn = T.unit(T.soft(G2[:, r0].astype(float) - G2[:, r0 - 1], 2)); t = T.unit(np.roll(ln, -1, 1) - np.roll(ln, 1, 1)); M = T.unit(np.cross(t, dn)); rng = np.random.default_rng(sd); m = na2 * st; p = 2 * np.pi * np.arange(m) / m; kk = round(3.2 / .030); ph = kk * p + 1.2 * np.sin(9 * p + 1) + .8 * np.sin(23 * p); A = .0045 * (1 + .4 * np.sin(17 * p)); Ln, Dn, Mn = up(ln), T.unit(up(dn)), T.unit(up(M)); R_ = [Ln + Dn * w0 * h + Mn * ((A * h ** .6 * np.sin(ph))[None, :, None] + .006) for h in (0, .33, .66, 1.)]; f0.append((np.concatenate(R_, 1), T.grid(4, m)))
    x, g = T.join(f0); O["woman_0_lace_v"], O["woman_0_lace_f"] = under(x, na2 * st, sk.reshape(n, a.nr, a.na, 3), T.grid(a.nr, a.na), -sd).astype(np.float32), g; return O


def main(a):
    P = np.load(PEOPLE); body = P["woman_0_body_v"]; BF = P["woman_0_body_f"]; v0, F0, name, fr = T.cut(P); name = {n: [v0[q] for q in L] for n, L in name.items()}; hands = fr.pop("hands"); print("bodies from", PEOPLE)
    hx = [((body[T.G][q].mean(0) - fr["o"]) @ fr["x"]) for q in hands]; h0 = body[T.G][P["woman_0_body_f"]]; fr["left"] = LEFT; print("hands across", np.round(hx, 2))
    if a.only in ("", "top"): V, F, k, v = bodice(a, P, body, BF, v0, F0, name); np.savez(D / ("part_top_" + a.out), V=V, F=F, v=v, waist=k["waist"], neck=k["neck"], a0=k["arm"][0], a1=k["arm"][1])
    else: z = np.load(D / ("part_top_" + a.out)); V, F, v = z["V"], z["F"], z["v"]; k = dict(waist=z["waist"], neck=z["neck"], arm=[z["a0"], z["a1"]])
    s = Skin(body, BF, T.G, v); q = k["waist"]; c = v[q] - v[q].mean(0); q = q if np.cross(c, np.roll(c, -1, 0))[:, 2].sum() > 0 else q[::-1]; ring = np.stack([s.at(f, np.clip(s.gap, .005, .02))[q] for f in range(a.last)]); w = {}
    if a.only in ("", "skirt"): sk, pe, uv, nr2, na2 = skirt(a, P, body, BF, ring, hands); np.savez(D / ("part_skirt_" + a.out), sk=sk, pe=pe, uv=uv, n=[nr2, na2, a.nr, a.na])
    else: z = np.load(D / ("part_skirt_" + a.out)); sk, pe, uv, (nr2, na2, a.nr, a.na) = z["sk"], z["pe"], z["uv"], z["n"]
    n = min(len(V), len(sk)); V, sk, pe = V[:n], sk[:n], pe[:n]; O = sew(a, V, F, k, v, fr, sk, pe, nr2, na2); L = (v - fr["o"]) @ np.stack([fr["x"], fr["y"], fr["z"]], 1)
    np.savez(D / a.out, woman_0_top_v=V.astype(np.float32), woman_0_top_f=F, woman_0_top_uv=np.stack([np.arctan2(L[:, 0], L[:, 1]) / 2 / np.pi + .5, fr["top"] - L[:, 2]], 1).astype(np.float32), woman_0_skirt_v=sk.astype(np.float32), woman_0_skirt_f=T.grid(a.nr, a.na), woman_0_skirt_uv=uv.astype(np.float32), woman_0_petticoat_v=pe.astype(np.float32), woman_0_petticoat_f=T.grid(nr2, na2), hide=np.array(["woman_0_bow", "woman_0_cuffs", "woman_0_trim", "woman_0_sashbow", "woman_0_sash"]), **O); print("DRESS", a.out, n, "frames", {q: x.shape[1] for q, x in O.items() if q.endswith("_v")})


LEFT = -1
if __name__ == "__main__":
    p = argparse.ArgumentParser(); A = p.add_argument; A("--out", default="dress.npz"); A("--only", default="", help="top, skirt or sew"); A("--kick", type=float, default=30.); A("--alone", action="store_true"); A("--first", type=int, default=0); A("--last", type=int, default=296); A("--cling", type=float, default=4.); A("--pre", type=int, default=20); A("--sub", type=int, default=10); A("--iters", type=int, default=20)
    A("--na", type=int, default=180); A("--nr", type=int, default=40); A("--length", type=float, default=.75); A("--flare", type=float, default=3.6); A("--puff", type=float, default=.42); A("--stiff", type=float, default=16.); A("--net", type=float, default=15.); A("--air", type=float, default=1.5); A("--crisp", type=float, default=3.); A("--topbend", type=float, default=4.)
    main(p.parse_args())
