"""Cloth for the dance room (position based, small steps, on the GPU). Python of %LOCALAPPDATA%/vrecon/envs/4rc (torch, scipy).
skirt():  a flared skirt hung from the waist; legs, hands and air move it. Writes runs/dance/skirt.npz (frames x rings x columns)."""
import argparse, time
from pathlib import Path
import numpy as np, torch
D = Path("runs/dance"); dev = "cuda"; T = lambda a: torch.as_tensor(np.asarray(a), dtype=torch.float32, device=dev)
FPS = 23.976


def normals(V, F, n=None):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; k = torch.cross(b - a, c - a, dim=1); N = torch.zeros_like(V)
    for i in range(3): N.index_add_(0, F[:, i], k)
    return N / (N.norm(dim=1, keepdim=True) + 1e-12)


def batches(e, rest, comp):
    """edges -> groups in which no vertex appears twice (so a group can be solved at once)"""
    e = np.asarray(e); col = np.full(len(e), -1); used = {}
    for i, (a, b) in enumerate(e):
        u = used.setdefault(a, set()) | used.setdefault(b, set()); c = 0
        while c in u: c += 1
        col[i] = c; used[a].add(c); used[b].add(c)
    return [(torch.as_tensor(e[col == c, 0], device=dev), torch.as_tensor(e[col == c, 1], device=dev), T(np.asarray(rest)[col == c])[:, None], T(np.asarray(comp)[col == c])[:, None]) for c in range(col.max() + 1)]


def solve(x, x0, w, G, h):
    for a, b, r, c in G:
        d = x[a] - x[b]; L = d.norm(dim=1, keepdim=True) + 1e-9; wa, wb = w[a], w[b]; s = (L - r) / (wa + wb + c / h**2 + 1e-9) / L * d; x[a] -= wa * s; x[b] += wb * s


def collide(x, xp, B, Bp, N, thick, fr, reach):
    """points inside the body (or closer than thick) go out along the skin's normal; fr = share of the sliding that sticks"""
    k = torch.cdist(x, B).argmin(1); p, n = B[k], N[k]; q = x - p; d = (q * n).sum(1, keepdim=True); hit = (d < thick) & (q.norm(dim=1, keepdim=True) < reach)
    y = x + n * (thick - d); s = (y - xp) - (p - Bp[k]); y = y - fr * (s - (s * n).sum(1, keepdim=True) * n); return torch.where(hit, y, x)


def skirt(a):
    P = np.load(D / "people.npz"); ring = P["woman_0_skirt_v"].reshape(296, -1, 48, 3)[:, 0]; body = P["woman_0_body_v"]; F = torch.as_tensor(P["woman_0_body_f"], dtype=torch.long, device=dev)
    NA, NR, L = a.na, a.nr, a.length; g = np.linspace(0, 48, NA, endpoint=False); i = g.astype(int); u = (g - i)[None, :, None]; top = ring[:, i % 48] * (1 - u) + ring[:, (i + 1) % 48] * u
    for _ in range(3): top = (np.roll(top, 2, 1) + np.roll(top, -2, 1) + 2 * top) / 4
    c = top.mean(1, keepdims=True); C0 = np.linalg.norm(np.roll(top[0], -1, 0) - top[0], axis=1).sum(); s = np.linspace(0, L, NR); C = C0 + a.flare * s; up = np.array([0, 0, 1.])
    out = top[0] - c[0]; out[:, 2] = 0; rad = np.linalg.norm(out, axis=1, keepdims=True); out /= rad; ds = s[1]; k = a.flare / 2 / np.pi; rng = np.random.default_rng(3)
    X = np.stack([top[0] + out * k * q - up * np.sqrt(1 - k * k) * q for q in s]) + rng.normal(0, .002, (NR, NA, 3)) * (s > 0)[:, None, None]
    I = np.arange(NR * NA).reshape(NR, NA); E, R, K = [], [], []
    def add(p, q, r, comp): E.append(np.stack([p.ravel(), q.ravel()], 1)); R.append(np.broadcast_to(r, p.shape).ravel()); K.append(np.full(p.size, comp))
    e = (C / NA)[:, None]; m = (e[1:] + e[:-1]) / 2
    add(I[1:], np.roll(I, -1, 1)[1:], e[1:], 2e-8); add(I[:-1], I[1:], ds, 1e-8); add(I[:-1], np.roll(I, -1, 1)[1:], np.hypot(ds, m), a.shear); add(I[:-1], np.roll(I, 1, 1)[1:], np.hypot(ds, m), a.shear)
    add(I[1:], np.roll(I, -3, 1)[1:], 3 * e[1:], a.bend); add(I[:-3], I[3:], 3 * ds, a.bend / 2)
    G = batches(np.concatenate(E), np.concatenate(R), np.concatenate(K)); x = T(X.reshape(-1, 3)); v = torch.zeros_like(x); w = torch.ones(NR * NA, 1, device=dev); w[:NA] = 0
    TF = torch.as_tensor(np.concatenate([np.stack([I[:-1], I[1:], np.roll(I, -1, 1)[1:]], -1).reshape(-1, 3), np.stack([I[:-1], np.roll(I, -1, 1)[1:], np.roll(I, -1, 1)[:-1]], -1).reshape(-1, 3)]), device=dev)
    low = np.nonzero((body[0, :, 2] < top[0, :, 2].max() + .12))[0]; hands = low      # the arms hang at waist height, their skin is in reach too
    keep = np.unique(np.concatenate([low, np.nonzero(np.abs(body - c).max(2).min(0) < .9)[0]])); keep = keep[body[:, keep, 2].min(0) < top[..., 2].max()]; keep = torch.as_tensor(keep, device=dev)
    B_, top_, c_ = T(body), T(top), T(c); tether = T(np.repeat(s * 1.02, NA))[:, None]; root = torch.arange(NA, device=dev).repeat(NR); rr = T(np.repeat(rad.mean() + a.puff * s, NA))[:, None]; sh = T(np.repeat(s / L, NA))[:, None]
    n, h = a.sub, 1 / FPS / a.sub; outX = np.zeros((296, NR * NA, 3), np.float32); t0 = time.time(); grav = T([0, 0, -9.81])
    for f in range(-a.pre, a.last):
        f0, f1 = max(f - 1, 0), max(f, 0); Bn = normals(B_[f1], F)[keep]; b0, b1 = B_[f0][keep], B_[f1][keep]
        for j in range(1, n + 1):
            u, u0 = j / n, (j - 1) / n; b, bp = b0 + (b1 - b0) * u, b0 + (b1 - b0) * u0; tp = top_[f0] + (top_[f1] - top_[f0]) * u; cc = c_[f1, 0]
            if j % 4 == 1: N = normals(x, TF)
            vn = (v * N).sum(1, keepdim=True); acc = grav - a.air * vn.abs().clamp(max=4) * vn * N - a.drag * v
            q = x - cc; q = q - q[:, 2:] * T([0, 0, 1]); r = q.norm(dim=1, keepdim=True) + 1e-6; acc = acc + a.stiff * ((rr - r) / rr).clamp(0, 1) * q / r * (.4 + .6 * sh)      # the petticoat holds the cone open
            v = v + h * acc; xp = x; x = x + h * v * w; x[:NA] = tp; solve(x, xp, w, G, h)
            q = x - tp[root]; r = q.norm(dim=1, keepdim=True) + 1e-9; x = torch.where((r > tether) & (w > 0), tp[root] + q / r * tether, x)
            x = torch.where(w > 0, collide(x, xp, b, bp, Bn, a.thick, a.fric, .09), x); v = ((x - xp) / h).clamp(-12, 12)
        if f >= 0: outX[f] = x.cpu().numpy()
    print("skirt", round(time.time() - t0), "s", "stretch", round(float(((x[G[0][0]] - x[G[0][1]]).norm(dim=1, keepdim=True) / G[0][2]).max()), 2), "finite", np.isfinite(outX).all(), len(G))
    np.savez(D / a.out, v=outX.reshape(296, NR, NA, 3), s=s)


if __name__ == "__main__":
    p = argparse.ArgumentParser(); A = p.add_argument; A("--out", default="skirt.npz"); A("--na", type=int, default=200); A("--nr", type=int, default=38); A("--length", type=float, default=.76); A("--flare", type=float, default=3.4)
    A("--shear", type=float, default=2e-6); A("--bend", type=float, default=4e-5); A("--puff", type=float, default=.36); A("--stiff", type=float, default=14); A("--air", type=float, default=2.2); A("--drag", type=float, default=.5)
    A("--thick", type=float, default=.012); A("--fric", type=float, default=.25); A("--sub", type=int, default=14); A("--pre", type=int, default=36); A("--last", type=int, default=296); skirt(p.parse_args())
