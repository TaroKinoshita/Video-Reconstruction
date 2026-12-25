"""do the two bodies cut into each other, and hands into the own body? motion_cross.py FILE  (Film_rebuild python)"""
import sys, numpy as np
from scipy.spatial import cKDTree
P = np.load(sys.argv[1]); a, b = "man_0", "woman_0"
def nrm(v, F):
    k = np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]]); n = np.zeros_like(v); [np.add.at(n, F[:, c], k) for c in range(3)]; return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
res = []
for f in range(0, 296, 2):
    d = 0
    for x, y in ((a, b), (b, a)):
        V, U = P[x + "_body_v"][f], P[y + "_body_v"][f]; q, i = cKDTree(U).query(V[::3], distance_upper_bound=.25); ok = np.isfinite(q)
        if ok.any(): n = nrm(U, P[y + "_body_f"]); s = ((V[::3][ok] - U[i[ok]]) * n[i[ok]]).sum(1); d = max(d, -s.min())
    res.append(d)
r = np.array(res); print("CROSS between the two: frames over 1 cm", [(int(i) * 2 + 1, round(float(r[i]) * 100)) for i in np.where(r > .01)[0]])
