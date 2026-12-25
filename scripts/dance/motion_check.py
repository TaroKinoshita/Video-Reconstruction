"""numbers on the body motion in people.npz: lowest point of each foot, sliding, jitter, bodies cutting into each other"""
import sys, numpy as np
P = np.load(sys.argv[1] if len(sys.argv) > 1 else "runs/dance/people.npz")
for w in ("man_0", "woman_0"):
    B = P[w + "_body_v"]; S = P[w + "_shoes_v"]; print(w, B.shape, "shoes", S.shape, "body z min per frame pct", np.round(np.percentile(B[:, :, 2].min(1), [0, 5, 50, 95, 100]), 3), "shoes", np.round(np.percentile(S[:, :, 2].min(1), [0, 5, 50, 95, 100]), 3))
    a = np.linalg.norm(np.diff(B, 3, axis=0), axis=2) * 1000; print("  jerk mm median/95/max by frame mod 3", [np.round(np.percentile(a[i::3], [50, 95, 100]), 1) for i in range(3)])
    z = B[0, :, 2]; low = np.where(z < z.min() + .03)[0]; print("  low verts", len(low))
