"""Runs NeDO (github.com/zhojyu/nedo, Apache-2.0; %LOCALAPPDATA%/vrecon/envs/nedo_src) on Windows for the dance room.
NeDO finds near cloth pairs with Triton, which is not installed here: Pairs does that step with Warp instead, the rest is NeDO's own code.
World: z up here, y up in NeDO. solve() returns the cloth on every frame."""
import os, sys, time, types
from pathlib import Path
import numpy as np, torch, warp as wp
SRC = Path(os.environ["LOCALAPPDATA"]) / "vrecon/envs/nedo_src/nedo"; sys.path.insert(0, str(SRC)); dev = torch.device("cuda")


class _Any(types.ModuleType):                    # stands in for the missing triton while NeDO's modules are imported; its kernels are never called
    def __getattr__(s, k):
        if k.startswith("__"): raise AttributeError(k)
        return (lambda f=None, *a, **q: f if callable(f) else (lambda g: g)) if k in ("jit", "heuristics", "autotune") else _Any(k)
    def __call__(s, *a, **q): return s
class _Find:                                    # any "import triton.x.y" gets such a stand-in
    @staticmethod
    def find_spec(name, path=None, target=None):
        if name.split(".")[0] != "triton": return None
        import importlib.machinery as M
        class L:
            create_module = staticmethod(lambda spec: _pkg(spec.name)); exec_module = staticmethod(lambda m: None)
        return M.ModuleSpec(name, L, is_package=True)
def _pkg(n): m = _Any(n); m.__path__ = []; return m
import importlib.util   # noqa: E402
if importlib.util.find_spec("triton") is None: sys.meta_path.insert(0, _Find)
from nedo import Control, LearnedOptimizer, Material, ModelBuilder, PhysicsConfig, Solver, State   # noqa: E402
from nedo.config import SolverConfig, load_checkpoint                                             # noqa: E402
from nedo.state import ContactPairs                                                              # noqa: E402
from nedo.nn.fused import FusedOptimizer                                                         # noqa: E402
FusedOptimizer.supports = staticmethod(lambda net: False)      # the plain network instead of its Triton version, same weights
wp.config.quiet = True; wp.init()


@wp.func
def has(keys: wp.array(dtype=wp.int64), k: wp.int64) -> bool:
    i = wp.lower_bound(keys, k); return i < keys.shape[0] and keys[i] == k


@wp.func
def tri_near(p: wp.vec3, a: wp.vec3, b: wp.vec3, c: wp.vec3) -> float:
    ab = b - a; ac = c - a; ap = p - a; d1 = wp.dot(ab, ap); d2 = wp.dot(ac, ap)
    if d1 <= 0.0 and d2 <= 0.0: return wp.length(ap)
    bp = p - b; d3 = wp.dot(ab, bp); d4 = wp.dot(ac, bp)
    if d3 >= 0.0 and d4 <= d3: return wp.length(bp)
    vc = d1 * d4 - d3 * d2
    if vc <= 0.0 and d1 >= 0.0 and d3 <= 0.0: return wp.length(p - a - ab * (d1 / (d1 - d3)))
    cp = p - c; d5 = wp.dot(ab, cp); d6 = wp.dot(ac, cp)
    if d6 >= 0.0 and d5 <= d6: return wp.length(cp)
    vb = d5 * d2 - d1 * d6
    if vb <= 0.0 and d2 >= 0.0 and d6 <= 0.0: return wp.length(p - a - ac * (d2 / (d2 - d6)))
    va = d3 * d6 - d5 * d4
    if va <= 0.0 and (d4 - d3) >= 0.0 and (d5 - d6) >= 0.0: return wp.length(p - b - (c - b) * ((d4 - d3) / ((d4 - d3) + (d5 - d6))))
    n = 1.0 / (va + vb + vc); return wp.length(p - a - ab * (vb * n) - ac * (vc * n))


@wp.kernel
def bounds(x: wp.array(dtype=wp.vec3), e: wp.array2d(dtype=wp.int32), lo: wp.array(dtype=wp.vec3), hi: wp.array(dtype=wp.vec3)):
    i = wp.tid(); l = x[e[i, 0]]; h = l
    for j in range(1, e.shape[1]): l = wp.min(l, x[e[i, j]]); h = wp.max(h, x[e[i, j]])
    lo[i] = l; hi[i] = h


@wp.kernel
def vt(bvh: wp.uint64, x: wp.array(dtype=wp.vec3), f: wp.array2d(dtype=wp.int32), keys: wp.array(dtype=wp.int64), r: float, n: wp.array(dtype=int), A: wp.array(dtype=int), B: wp.array(dtype=int)):
    i = wp.tid(); p = x[i]; q = wp.bvh_query_aabb(bvh, p - wp.vec3(r, r, r), p + wp.vec3(r, r, r)); t = int(0); m = wp.int64(f.shape[0])
    while wp.bvh_query_next(q, t):
        if tri_near(p, x[f[t, 0]], x[f[t, 1]], x[f[t, 2]]) < r and not has(keys, wp.int64(i) * m + wp.int64(t)):
            k = wp.atomic_add(n, 0, 1)
            if k < A.shape[0]: A[k] = i; B[k] = t


@wp.kernel
def ee(bvh: wp.uint64, x: wp.array(dtype=wp.vec3), e: wp.array2d(dtype=wp.int32), keys: wp.array(dtype=wp.int64), r: float, eps: float, n: wp.array(dtype=int), A: wp.array(dtype=int), B: wp.array(dtype=int)):
    i = wp.tid(); a = x[e[i, 0]]; b = x[e[i, 1]]; q = wp.bvh_query_aabb(bvh, wp.min(a, b) - wp.vec3(r, r, r), wp.max(a, b) + wp.vec3(r, r, r)); t = int(0); m = wp.int64(e.shape[0])
    while wp.bvh_query_next(q, t):
        if t > i and wp.closest_point_edge_edge(a, b, x[e[t, 0]], x[e[t, 1]], eps)[2] < r and not has(keys, wp.int64(i) * m + wp.int64(t)):
            k = wp.atomic_add(n, 0, 1)
            if k < A.shape[0]: A[k] = i; B[k] = t


class Pairs:
    """near vertex-triangle and edge-edge pairs of the cloth, neighbours in the mesh left out"""
    def __init__(s): s.model = s.config = s.f = None; s.cap = [1 << 19, 1 << 19]; s.calls = 0
    def setup(s, x):
        m = s.model; s.f = wp.from_torch(m.faces.int().contiguous()); s.e = wp.from_torch(m.edges.int().contiguous()); s.kv = wp.from_torch(m.vertex_triangle_filter.long().sort().values.contiguous()); s.ke = wp.from_torch(m.edge_edge_filter.long().sort().values.contiguous())
        s.B = []
        for q in (s.f, s.e): lo, hi = (wp.zeros(q.shape[0], dtype=wp.vec3, device="cuda") for _ in "ab"); wp.launch(bounds, q.shape[0], [x, q, lo, hi], device="cuda"); s.B.append((wp.Bvh(lo, hi), lo, hi))
        s.buf()
    def buf(s): s.o = [[wp.zeros(c, dtype=int, device="cuda") for _ in "ab"] for c in s.cap]; s.n = wp.zeros(1, dtype=int, device="cuda")
    def detect(s, positions, radius, *, edge_eps=None, capture=False):
        x = wp.from_torch(positions.contiguous(), dtype=wp.vec3); s.calls += 1
        if s.f is None: s.setup(x)
        out = []
        for j, q in enumerate((s.f, s.e)):
            b, lo, hi = s.B[j]; wp.launch(bounds, q.shape[0], [x, q, lo, hi], device="cuda"); b.rebuild() if s.calls % 200 == 0 else b.refit()
            while True:
                s.n.zero_()
                if j == 0: wp.launch(vt, x.shape[0], [b.id, x, s.f, s.kv, radius, s.n, *s.o[0]], device="cuda")
                else: wp.launch(ee, q.shape[0], [b.id, x, s.e, s.ke, radius, float(edge_eps or 1e-5), s.n, *s.o[1]], device="cuda")
                c = int(s.n.numpy()[0])
                if c <= s.cap[j]: break
                s.cap[j] = 2 * c; keep = s.o[0]; s.buf(); s.o[0] = keep if j else s.o[0]
            out += [wp.to_torch(a)[:c].clone() for a in s.o[j]]
        return ContactPairs(*out)


Y = lambda a: torch.as_tensor(np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1).astype(np.float32), device=dev)          # z up -> y up
Z = lambda t: np.stack([t[..., 0], -t[..., 2], t[..., 1]], -1)


@wp.kernel
def nearest(m: wp.uint64, p: wp.array(dtype=wp.vec3), d: wp.array(dtype=float), f: wp.array(dtype=int), uv: wp.array(dtype=wp.vec3)):
    i = wp.tid(); q = wp.mesh_query_point_sign_normal(m, p[i], 2.0); c = wp.mesh_eval_position(m, q.face, q.u, q.v); d[i] = q.sign * wp.length(p[i] - c); f[i] = q.face; uv[i] = wp.vec3(q.u, q.v, 1.0 - q.u - q.v)


def solve(rest, faces, start, body, body_faces, pins=None, targets=None, frames=None, pre=20, sub=10, iters=20, air=1.5, force=None, bend=None, soft=None, density=.2, tri_ke=10., tri_ka=20., edge_ke=1e-3, friction=.4, radius=.002, damping=.3, fps=23.976, log=""):
    """rest: shape without strain. start: positions at the first frame. pins: ids that follow targets[frame] exactly.
    soft: (ids, targets[frame], strength 1/s) points drawn towards a place. force(x, v, frame) -> extra acceleration. bend: factor per vertex on the bending stiffness."""
    N = len(rest); frames = range(len(body)) if frames is None else frames; dt = 1 / fps / sub; F = torch.as_tensor(np.asarray(faces), dtype=torch.long, device=dev); mask = torch.zeros(N, dtype=torch.bool, device=dev); pid = None
    if pins is not None: pid = torch.as_tensor(np.sort(pins), device=dev); mask[pid] = True; tg = Y(np.asarray(targets)[:, np.argsort(pins)])
    cfg = SolverConfig(iterations=iters, cuda_graph=False, reuse_contacts=True, dat=True, query_radius=.02, collision_backend="grid")
    model = ModelBuilder(Y(rest), F, pinned=mask if pins is not None else None).build(Material(density=density, tri_ke=tri_ke, tri_ka=tri_ka, edge_ke=edge_ke, friction=friction), PhysicsConfig(dt=dt, damping_rate=damping, body_contact_radius=radius, cloth_contact_radius=radius))
    if bend is not None: model.bending_weight = model.bending_weight * torch.as_tensor(np.asarray(bend, np.float32), device=dev)[model.bending_indices[:, 2:]].mean(1)
    ck = load_checkpoint(SRC / "checkpoints/2026-12-05.pt"); net = LearnedOptimizer(**ck["config"]["network"]).to(dev).eval(); net.load_state_dict(ck["network"])
    B = Y(body); BF = torch.as_tensor(np.asarray(body_faces), dtype=torch.long, device=dev); S = Solver(model, net, BF, config=cfg, detector=Pairs()); st = State(Y(start).clone(), torch.zeros(N, 3, device=dev)); out = []; t0 = time.time(); fr = list(frames)
    if soft: sid, stg, sk = torch.as_tensor(soft[0], device=dev), Y(soft[1]), torch.as_tensor(np.asarray(soft[2], np.float32), device=dev).reshape(-1, 1)
    for q in range(-pre, len(fr)):
        a, b = fr[max(q - 1, 0)], fr[max(q, 0)]
        for j in range(1, sub + 1):
            u, u0 = j / sub, (j - 1) / sub; L = lambda T, w: T[a] + (T[b] - T[a]) * w
            n = torch.zeros(N, 3, device=dev); x = st.positions; k = torch.cross(x[F[:, 1]] - x[F[:, 0]], x[F[:, 2]] - x[F[:, 0]], dim=1)
            for c in range(3): n.index_add_(0, F[:, c], k)
            n = n / (n.norm(dim=1, keepdim=True) + 1e-12); v = st.velocity; vn = (v * n).sum(1, keepdim=True); v = v - n * vn * (1 - 1 / (1 + dt * air * vn.abs()))
            if force is not None: v = v + dt * force(x, v, b)
            if soft: v[sid] = v[sid] + (1 - torch.exp(-dt * sk)) * ((L(stg, u) - x[sid]) / dt - v[sid])
            st.velocity = v; S.step(st, Control(L(B, u0), L(B, u), L(tg, u) if pid is not None else None), compute_energy=False)
        if q >= 0: out.append(st.positions.cpu().numpy())
        if q in (-pre, 0) or q % 40 == 39: print(log, "frame", q, round(time.time() - t0, 1), "s, longest edge", round(float(model.edge_ratios(st.positions).max()), 2), "near pairs", len(st.collision_snapshot.contacts.vertex_ids) if st.collision_snapshot else 0, flush=True)
    return Z(np.stack(out))
