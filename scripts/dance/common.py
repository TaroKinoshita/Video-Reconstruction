"""Helpers shared by dress.py and suit.py (nedo python)"""
import os, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); import torch, nedo_run as R
D = Path("runs/dance"); PEOPLE = D / (os.environ.get("PEOPLE") or ("people2.npz" if (D / "people2.npz").exists() else "people.npz"))


def smooth_ring(ring, NA, k=3):
    g = np.linspace(0, ring.shape[1], NA, endpoint=False); i = g.astype(int); u = (g - i)[None, :, None]; t = ring[:, i % ring.shape[1]] * (1 - u) + ring[:, (i + 1) % ring.shape[1]] * u
    for _ in range(k): t = (np.roll(t, 2, 1) + np.roll(t, -2, 1) + 2 * t) / 4
    return t


def cone(top, L, NR, flare, seed, grow=0.):
    """rest shape of a flared skirt: every ring longer than the one above. top: waist ring (NA,3)"""
    NA = len(top); c = top.mean(0); o = top - c; o[:, 2] = 0; r = np.linalg.norm(o, axis=1, keepdims=True); o /= r; k = flare / 2 / np.pi; s = np.linspace(0, L, NR)
    X = np.stack([top + o * (k * q + grow) - np.array([0, 0, np.sqrt(1 - k * k) * q]) for q in s]); X[1:] += np.random.default_rng(seed).normal(0, .0015, X[1:].shape)
    I = np.arange(NR * NA).reshape(NR, NA); J = np.roll(I, -1, 1); F = np.concatenate([np.stack([I[:-1], I[1:], J[1:]], -1).reshape(-1, 3), np.stack([I[:-1], J[1:], J[:-1]], -1).reshape(-1, 3)]); return X.reshape(-1, 3), F, s


class Skin:
    """points tied to a moving body: nearest place on it at one frame, then carried along with a chosen gap"""
    def __init__(s, body, F, f, x):
        import warp as wp; s.B, s.F, s.wp = body, F, wp; s.face, s.uv, s.gap, s.n = s.near(f, x)
    def near(s, f, x):
        wp = s.wp; T = lambda a, d: wp.array(a, dtype=d, device="cuda"); m = wp.Mesh(T(s.B[f].astype(np.float32), wp.vec3), T(s.F.ravel().astype(np.int32), int)); N = len(x); d = wp.zeros(N, dtype=float, device="cuda"); a = wp.zeros(N, dtype=int, device="cuda"); u = wp.zeros(N, dtype=wp.vec3, device="cuda")
        wp.launch(R.nearest, N, [m.id, T(x.astype(np.float32), wp.vec3), d, a, u], device="cuda"); return a.numpy(), u.numpy(), d.numpy(), None
    def normals(s, f):
        v = s.B[f]; k = np.cross(v[s.F[:, 1]] - v[s.F[:, 0]], v[s.F[:, 2]] - v[s.F[:, 0]]); n = np.zeros_like(v)
        for c in range(3): np.add.at(n, s.F[:, c], k)
        return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
    def at(s, f, gap):
        T = s.F[s.face]; return ((s.B[f][T] + s.normals(f)[T] * np.reshape(gap, (-1, 1, 1))) * s.uv[..., None]).sum(1)


def halve(V, F):
    """every edge cut in two. V: list of (N,3)"""
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, k = np.unique(E, axis=0, return_inverse=True); m = k.reshape(3, -1).T + len(V[0]); a, b, c = F.T; x, y, z = m.T
    return [np.concatenate([v, (v[u[:, 0]] + v[u[:, 1]]) / 2]) for v in V], np.concatenate([np.stack(q, 1) for q in ((a, x, z), (x, b, y), (z, y, c), (x, y, z))])


def smooth(v, F, k, keep=None):
    n = len(v); E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); E = np.concatenate([E, E[:, ::-1]]); c = np.bincount(E[:, 0], minlength=n)[:, None]
    for _ in range(k):
        q = np.stack([np.bincount(E[:, 0], v[E[:, 1], j], n) for j in range(3)], 1) / c; q[keep] = v[keep] if keep is not None else q[keep]; v = q
    return v


def border(F): E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, k = np.unique(E, axis=0, return_counts=True); return np.unique(u[k == 1])


