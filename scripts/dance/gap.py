"""how far the man's costume stands off his body, and what its borders are"""
import numpy as np, warp as wp
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
wp.config.quiet = True; wp.init()
@wp.kernel
def near(m: wp.uint64, p: wp.array(dtype=wp.vec3), d: wp.array(dtype=float), f: wp.array(dtype=int), uv: wp.array(dtype=wp.vec3)):
    i = wp.tid(); q = wp.mesh_query_point_sign_normal(m, p[i], 1.0); c = wp.mesh_eval_position(m, q.face, q.u, q.v); d[i] = q.sign * wp.length(p[i] - c); f[i] = q.face; uv[i] = wp.vec3(q.u, q.v, 1.0 - q.u - q.v)
P = np.load("runs/dance/people.npz"); B = P["man_0_body_v"]; F = P["man_0_body_f"]
print("body closed?", len(B[0]), len(F), "height", np.ptp(B[240][:, 2]))
for n in ("jacket", "trousers"):
    V = P[f"man_0_{n}_v"]; T = P[f"man_0_{n}_f"]
    for f in (0, 96, 240):
        m = wp.Mesh(wp.array(B[f], dtype=wp.vec3, device="cpu"), wp.array(F.ravel().astype(np.int32), device="cpu")); N = V.shape[1]; d = wp.zeros(N, dtype=float, device="cpu"); a = wp.zeros(N, dtype=int, device="cpu"); u = wp.zeros(N, dtype=wp.vec3, device="cpu")
        wp.launch(near, N, [m.id, wp.array(V[f], dtype=wp.vec3, device="cpu"), d, a, u], device="cpu"); d = d.numpy() * 1000
        print(n, "frame", f + 1, "gap mm 0/5/25/50/75/95/100 %", np.round(np.percentile(d, [0, 5, 25, 50, 75, 95, 100]), 0), "inside", int((d < 0).sum()))
    E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); u, k = np.unique(E, axis=0, return_counts=True); u = u[k == 1]; c, l = connected_components(coo_matrix((np.ones(len(u)), (u[:, 0], u[:, 1])), (N, N)), directed=False); x = V[240]
    for q in range(c):
        i = np.where(l == q)[0]
        if len(i) > 2: print("  border", len(i), "x", np.round([x[i, 0].min(), x[i, 0].max()], 2), "y", np.round([x[i, 1].min(), x[i, 1].max()], 2), "z", np.round([x[i, 2].min(), x[i, 2].max()], 2))
