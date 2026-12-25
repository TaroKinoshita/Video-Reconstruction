"""suit_check.py FILE: torn places, cloth inside the body and sudden jumps, per frame (nedo python)"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); from common import *   # noqa
U = np.load(D / sys.argv[1]); P = np.load(PEOPLE); o = int(U["first"]); B = P["man_0_body_v"]; BF = P["man_0_body_f"].astype(int); pass
for n in ("trousers", "jacket"):
    V, F = U[f"man_0_{n}_v"], U[f"man_0_{n}_f"]; V = V[int(U["first"]) - 1:]; B = P["man_0_body_v"][int(U["first"]) - 1:]; R0 = U["rest_" + n]; E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0); L0 = np.linalg.norm(R0[E[:, 0]] - R0[E[:, 1]], axis=1); ok = L0 > .006
    r = np.stack([np.linalg.norm(v[E[ok, 0]] - v[E[ok, 1]], axis=1) / L0[ok] for v in V]); over = (r > 1.6).sum(1); acc = np.linalg.norm(V[2:] - 2 * V[1:-1] + V[:-2], axis=2) * 1000 if len(V) > 2 else np.zeros((1, 1)); body = np.linalg.norm(B[2:len(V)] - 2 * B[1:len(V) - 1] + B[:len(V) - 2], axis=2) * 1000
    ins = []; 
    for f in range(0, len(V), 4): g = Skin(B, BF, f, V[f]); ins.append(((g.gap < -.004).sum(), f + o))
    w = lambda x, k=8: [(int(i) + o, round(float(x[i]), 2)) for i in np.argsort(-x)[:k]]
    print("CHECK", n, "stretched over 1.6x, count by frame:", w(over)); print("CHECK", n, "worst stretch", w(r.max(1))); print("CHECK", n, "points >4 mm inside the body (count, frame)", [tuple(map(int, q)) for q in sorted(ins, reverse=True)[:8]]); print("CHECK", n, "jumpiness mm 99%", w(np.percentile(acc, 99, axis=1)), "body", w(np.percentile(body, 99, axis=1), 4))
