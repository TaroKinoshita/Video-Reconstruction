"""Does anyone jump? Checks the people of a measured stage: every sample against the line between its neighbours.

  python scripts/stage_jumps.py STAGE.npz [STAGE2.npz ...]      (exit code 1 when something is left)

Printed per person: samples where the hips are off by more than 0.2 m or the limbs by more than 0.3 m on average, and
how much the body size changes over the cut. What stage_prep.py corrected itself is in the stage's info ("steady").
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vrecon.analysis.steady import BONES, MAIN  # noqa: E402


def off_line(X, t):
    u = ((t[1:-1] - t[:-2]) / (t[2:] - t[:-2])).reshape(-1, *[1] * (X.ndim - 1))
    d = np.linalg.norm(X[1:-1] - (1 - u) * X[:-2] - u * X[2:], axis=-1)
    return d.mean(1) if d.ndim > 1 else d


total = 0
for f in sys.argv[1:]:
    d = np.load(f, allow_pickle=True)
    cuts = json.loads(str(d["info"]))["cuts"]
    for c, v in cuts.items():
        for pid, who in v["bodies"].items():
            K, t = d[f"kp_{pid}"].astype(float), d[f"body_{pid}_t"].astype(float)
            if len(t) < 3:
                continue
            root = (K[:, 9] + K[:, 10]) / 2
            a, b = off_line(root, t), off_line(K[:, MAIN] - root[:, None], t)
            size = sum(np.linalg.norm(K[:, i] - K[:, j], axis=1) for i, j in BONES)
            bad = (a > 0.2) | (b > 0.3)
            total += int(bad.sum())
            print(f"{Path(f).parent.name} cut {c} {who}: jumps {[int(x) for x in t[1:-1][bad]]}  worst hips {a.max():.2f} m, "
                  f"limbs {b.max():.2f} m  size x{size.max() / size.min():.2f}")
print("jumps left:", total)
sys.exit(total > 0)
