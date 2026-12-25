import sys, numpy as np
P = np.load(sys.argv[1])
for w in ("man_0", "woman_0"):
    B = P[w + "_body_v"]; a = np.linalg.norm(np.diff(B, 2, axis=0), axis=2); m = a.max(1); o = np.argsort(-m)[:12]; print(w, "change of speed, m: median", round(float(np.median(m)), 3), "worst", sorted((int(i) + 2, round(float(m[i]), 2)) for i in o)); z = B[..., 2].min(1); print("  off the floor over 5 cm", [(int(i) + 1, round(float(z[i]), 2)) for i in np.where(z > .05)[0]])
