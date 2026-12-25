"""a constant step between the dancers along the view so that they never cut into each other: motion_apart.py IN [OUT STEP]  (he comes to the camera, she goes back, half each)"""
import sys, numpy as np
from scipy.spatial import cKDTree
P = dict(np.load(sys.argv[1])); a, b = "man_0", "woman_0"; way = P["cam"][:, :3, 2].mean(0); way[2] = 0; way /= np.linalg.norm(way)
def nrm(v, F):
    k = np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]]); n = np.zeros_like(v); [np.add.at(n, F[:, c], k) for c in range(3)]; return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
def gap(d, frames):
    r = []
    for f in frames:
        V, U = P[a + "_body_v"][f][::3] + way * d, P[b + "_body_v"][f]; q, i = cKDTree(U).query(V, distance_upper_bound=.3); ok = np.isfinite(q); g = .3
        if ok.any(): s = ((V[ok] - U[i[ok]]) * nrm(U, P[b + "_body_f"])[i[ok]]).sum(1); m = q[ok] * np.sign(s); g = m.min()
        r.append(g)
    return np.array(r)
if len(sys.argv) < 3:
    fr = range(0, 296, 3)
    for d in (0, .04, .08, .12, .16): g = gap(d, fr) * 100; print("APART", d, "smallest gap cm", round(g.min(), 1), "tight frames (<4 cm)", [(f + 1, round(float(x))) for f, x in zip(fr, g) if x < 4], flush=True)
else:
    d = float(sys.argv[3]) / 2
    for k in P:
        if k.endswith("_v"): P[k] = (P[k] + (way * d if k.startswith(a) else -way * d)).astype(np.float32)
    np.savez(sys.argv[2], **P); print("saved", sys.argv[2])
