"""Everything worn follows the corrected bodies; writes people2.npz (same keys and order as people.npz). Film_rebuild python (scipy).  motion_carry.py [OUT]"""
import sys, time
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
D = "runs/dance/"; P = dict(np.load(D + "people.npz")); out = sys.argv[1] if len(sys.argv) > 1 else D + "motion/people2_new.npz"; t0 = time.time(); G = 240
for w in ("man_0", "woman_0"):
    A = P[w + "_body_v"].astype(np.float64); B = np.load(D + f"motion/fit_{w}.npz")["v"].astype(np.float64); F = P[w + "_body_f"]; n = A.shape[1]; e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); e = np.unique(np.sort(e, 1), axis=0); i, j = np.concatenate([e, e[:, ::-1]]).T; av = coo_matrix((np.ones(len(i)), (i, j)), (n, n)).tocsr() + coo_matrix((np.ones(n), (np.arange(n),) * 2), (n, n)).tocsr(); av = coo_matrix((1 / np.asarray(av.sum(1)).ravel(), (np.arange(n),) * 2), (n, n)).tocsr() @ av; av = av @ av @ av
    tree = cKDTree(A[G]); parts = [k[:-2] for k in P if k.startswith(w) and k.endswith("_v") and k != w + "_body_v"]; bind = {}
    for k in parts: d, q = tree.query(P[k + "_v"][G], 8); ww = 1 / (d + .004) ** 2; bind[k] = (q, ww / ww.sum(1, keepdims=True), np.empty_like(P[k + "_v"]))
    use = np.unique(np.concatenate([b[0].ravel() for b in bind.values()])); at = np.full(n, -1); at[use] = np.arange(len(use))
    for f in range(len(A)):
        a, b = A[f], B[f]; M = np.zeros((n, 3, 3)); ea, eb = a[j] - a[i], b[j] - b[i]; q = (eb[:, :, None] * ea[:, None, :]).reshape(-1, 9); M = np.stack([np.bincount(i, q[:, c], n) for c in range(9)], 1); M = (av @ M)[use].reshape(-1, 3, 3); U, S, Vt = np.linalg.svd(M); U[..., 2] *= np.sign(np.linalg.det(U @ Vt))[:, None]; R = U @ Vt
        for k, (q, ww, o) in bind.items(): r = P[k + "_v"][f][:, None] - a[q]; o[f] = ((b[q] + np.einsum("vkij,vkj->vki", R[at[q]], r)) * ww[..., None]).sum(1)
    for k, b in bind.items(): P[k + "_v"] = b[2].astype(np.float32)
    P[w + "_body_v"] = B.astype(np.float32); print(w, "parts", len(parts), round(time.time() - t0), "s", flush=True)
np.savez(out, **P); print("CARRY saved", out, "finite", all(np.isfinite(v).all() for v in P.values()))
