"""where the suit's start shape is stretched against its rest shape; sizes of the small pieces"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); from common import *   # noqa
P = np.load(PEOPLE); print("people", PEOPLE)
for n in P.files:
    if n.startswith("man_0") and n.endswith("_v"): print("DIAG", n, P[n].shape, len(P[n[:-2] + "_f"]))
for n in ("trousers", "jacket"):
    F = P[f"man_0_{n}_f"].astype(int); V = P[f"man_0_{n}_v"].astype(float); u, F = np.unique(F, return_inverse=True); F = F.reshape(-1, 3); V = V[:, u]
    E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0); L = np.linalg.norm(V[:, E[:, 0]] - V[:, E[:, 1]], axis=2)
    for g in (240, 0, 36, 200): r = L[0] / L[g]; print("DIAG", n, "start/rest", g, np.round(np.percentile(r, [0, 1, 50, 99, 99.9, 100]), 2))
    m = np.median(L, 0); r = L / m; print("DIAG", n, "against the median length: worst per frame, 0/50/100%", np.round(np.percentile(r.max(1), [0, 50, 100]), 2), "99%", np.round(np.percentile(np.percentile(r, 99, axis=1), [0, 50, 100]), 2))
    r = L[0] / L[240]; b = np.argsort(-r)[:200]; q = V[240][E[b, 0]]; print("DIAG worst places (standing)", np.round(np.stack([q.min(0), np.median(q, 0), q.max(0)]), 2).tolist())
