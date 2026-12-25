"""The man's jacket and trousers as cloth, with the collar, lapels and buttons on them.
nedo python: suit.py [--last N] [--out FILE in runs/dance] [--grid .014]   (cuts the suit first with suit_cut.py)
The cloth starts on the neutral cutting pose, the body walks from there into the first frame, then dances."""
import argparse, subprocess, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent), "src"]
from common import *   # noqa
from vrecon.analysis.tailor import carry
from vrecon.analysis.garment import vertex_normals


def ride(X, rest, F, V, spread=3):
    """points X lying on the cloth (rest, F), carried by the cloth V (frames, N, 3): place on it and height over it, normals evened out so that they lie flat"""
    s = Skin(rest[None], F, 0, X); T = F[s.face]; out = np.empty((len(V), len(X), 3), np.float32); E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); E = np.concatenate([E, E[:, ::-1]])
    def nor(v):
        n = vertex_normals(v, F)
        for _ in range(spread): n = n + np.stack([np.bincount(E[:, 0], n[E[:, 1], k], len(v)) for k in range(3)], 1) / 6; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        return n
    at = lambda v: ((v[T] * s.uv[..., None]).sum(1), (nor(v)[T] * s.uv[..., None]).sum(1)); q, n = at(rest); h = ((X - q) * n).sum(1, keepdims=True)
    for t, v in enumerate(V): q, n = at(v.astype(float)); out[t] = q + n * h
    return out


def suit(a):
    cut = f"suit_cut_{Path(a.out).stem}.npz"
    if not a.keep: subprocess.run([sys.executable, "-X", "utf8", str(Path(__file__).with_name("suit_cut.py")), "--grid", str(a.grid), "--first", str(a.first), "--out", cut, "--wide", str(a.wide)], check=True)
    P = np.load(PEOPLE); C = np.load(D / cut); BF = P["man_0_body_f"].astype(int); lab = C["lab"]; way = C["way"]; k = np.isin(lab, ["torso", "hips"]); Vn = C["body"]; o, o1 = Vn[k].mean(0), way[0][k].mean(0); U, _, Q = np.linalg.svd((Vn[k] - o).T @ (way[0][k] - o1)); M = U @ np.diag([1, 1, np.sign(np.linalg.det(U @ Q))]) @ Q; near0 = (Vn - o) @ M + o1     # the cutting body turned to stand where the dance starts
    way = np.concatenate([[near0 + (way[0] - near0) * u for u in (0, .25, .5, .75)], way]); W = len(way)
    B = np.concatenate([way, P["man_0_body_v"][a.first - 1:a.last]]).astype(float); q = (Vn - C["pel"]) @ C["axes"].T; h = q[:, 2] / C["size"]
    fat = np.where(np.isin(lab, ["torso", "larm", "rarm", "lfore", "rfore"]), .006 * np.clip((h - .15) / .1, 0, 1), 0); fat = np.where(np.isin(lab, ["lfoot", "rfoot"]), .010, fat); fat = np.where(np.isin(lab, ["head", "lhand", "rhand"]), 0, fat)      # shirt and shoes under the suit
    E = np.concatenate([BF[:, [0, 1]], BF[:, [1, 2]], BF[:, [2, 0]]]); n = np.bincount(E[:, 0], minlength=len(Vn))
    for _ in range(4): fat = .5 * fat + .5 * np.bincount(E[:, 0], fat[E[:, 1]], len(Vn)) / np.maximum(n, 1)
    body = np.stack([b + vertex_normals(b, BF) * fat[:, None] for b in B])
    T, J = C["trousers_v"], C["jacket_v"]; FT, FJ = C["trousers_f"], C["jacket_f"]
    def tidy(v, f): u, k = np.unique(f, return_inverse=True); return v[u], k.reshape(-1, 3)
    (T, FT), (J, FJ) = tidy(T, FT), tidy(J, FJ); N0 = len(T); X = np.concatenate([T, J]); F = np.concatenate([FT, FJ + N0]); jac = np.arange(len(X)) >= N0; c = (X - C["pel"]) @ C["axes"].T; H = c[:, 2] / C["size"]; bd = np.zeros(len(X), bool); bd[border(F)] = True
    legs = np.flatnonzero(np.isin(lab, ["hips", "lthigh", "rthigh", "lshin", "rshin"])); trunk = np.flatnonzero(np.isin(lab, ["torso", "hips", "larm", "rarm", "lfore", "rfore"])); core = np.flatnonzero(np.isin(lab, ["torso", "hips"]))
    pins = np.where(~jac & bd & (H > .05))[0]; x = np.abs(c[:, 0]); K = C["keys"]; wid = .5 * np.linalg.norm(K[5] - K[6])
    grip = np.where(jac & bd & (H > .5) & (x < .2), 70., 0) + np.where(jac & (H > .86) & (x < wid + .02), 45. * np.clip((H - .86) / .1, 0, 1), 0) + np.where(jac & (H > .38) & (x < .16) & (c[:, 1] > 0), 25., 0)     # neckline, shoulders (padding), chest (canvas)
    ids = np.where(grip > 0)[0]
    start = (X - o) @ M + o1
    tp = carry(X[pins], np.flatnonzero(lab == "hips"), Vn, B); th = carry(X[ids], np.flatnonzero(np.isin(lab, ["torso", "larm", "rarm"])), Vn, B)
    s = Skin(body, BF, 0, start); need = np.maximum(.004 - s.gap, 0); start = start + (s.at(0, s.gap + 1) - s.at(0, s.gap)) * need[:, None]
    e = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0); L = lambda v: np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1); r = L(start) / L(X)
    print("suit", N0, len(J), "points, waist", len(pins), "held", len(ids), "start stretch 1/50/99/100 %", np.round(np.percentile(r, [1, 50, 99, 100]), 2), "pushed out", int((need > 0).sum()), flush=True)
    V = R.solve(X, F, start, body, BF, pins, tp, frames=range(len(body)), pre=2, sub=a.sub, iters=a.iters, air=a.air, soft=(ids, th, grip[ids]), bend=np.where(jac, a.stiffcoat, a.stiffleg), density=a.density, tri_ke=a.stretch, tri_ka=a.stretch, friction=a.fric, damping=a.damp, log="suit")
    if a.debug: np.savez(D / "suit_way.npz", v=V[:W])
    V = V[W:]; TV, JV = V[:, :N0], V[:, N0:]; out = dict(man_0_trousers_v=TV, man_0_trousers_f=FT, man_0_jacket_v=JV, man_0_jacket_f=FJ)
    for n in ("lapels", "front", "flaps", "buttons", "pocketsquare"): out[f"man_0_{n}_v"], out[f"man_0_{n}_f"] = ride(C[n + "_v"], J, FJ, JV), C[n + "_f"]
    s = Skin(P["man_0_body_v"][:1], BF, 0, P["man_0_top_v"][0]); b = np.array([BF[i][np.argmax(u)] for i, u in zip(s.face, s.uv)]); ft = P["man_0_top_f"].astype(int); K2 = C["keys"]; wr = np.minimum(np.linalg.norm(Vn[b] - K2[41], axis=1), np.linalg.norm(Vn[b] - K2[62], axis=1))      # of the shirt only what a jacket leaves in sight: chest in the opening, cuffs
    see = ((h[b] > .46) & (np.abs(q[b, 0]) < .10) & (q[b, 1] > 0) & (lab[b] == "torso")) | (wr < .055); out["man_0_top_f"] = ft[see[ft].all(1)]; out["man_0_top_v"] = P["man_0_top_v"][a.first - 1:a.last]
    s = Skin(P["man_0_body_v"][:1], BF, 0, P["man_0_tie_v"][0]); b = np.array([BF[i][np.argmax(u)] for i, u in zip(s.face, s.uv)]); ft = P["man_0_tie_f"].astype(int); out["man_0_tie_f"] = ft[(h[b] > .50)[ft].all(1)]; out["man_0_tie_v"] = P["man_0_tie_v"][a.first - 1:a.last]       # the tie ends where the jacket closes
    near = np.flatnonzero((c[N0:, 2] / C["size"] > .8) & (x[N0:] < .2)); out["man_0_coatcollar_v"], out["man_0_coatcollar_f"] = carry(C["coatcollar_v"], near, J, JV, spacing=.03, near=30), C["coatcollar_f"]
    gap = [np.percentile(Skin(B, BF, W + f, V[f]).gap * 1000, [0, .5, 50, 95]).round(1).tolist() for f in range(0, len(V), max(len(V) // 6, 1))]; print("suit gap to the body mm 0/0.5/50/95 %", gap)
    if a.first > 1: out = {k: np.concatenate([np.repeat(v[:1], a.first - 1, 0), v]) if k.endswith("_v") else v for k, v in out.items()}     # a test of a later part: the frames before it stand still
    np.savez(D / a.out, rest_trousers=T, rest_jacket=J, first=a.first, **{k: v.astype(np.float32 if k.endswith("_v") else np.int32) for k, v in out.items()})


if __name__ == "__main__":
    p = argparse.ArgumentParser(); A = p.add_argument; A("--out", default="suit.npz"); A("--first", type=int, default=1); A("--last", type=int, default=296); A("--sub", type=int, default=10); A("--iters", type=int, default=20); A("--grid", type=float, default=.014); A("--keep", action="store_true"); A("--debug", action="store_true")
    A("--wide", type=float, default=.030, help="extra width of the trouser legs, m"); A("--air", type=float, default=.4); A("--stiffcoat", type=float, default=5.); A("--stiffleg", type=float, default=2.); A("--density", type=float, default=.28); A("--stretch", type=float, default=20.); A("--fric", type=float, default=.35); A("--damp", type=float, default=1.)
    suit(p.parse_args())
