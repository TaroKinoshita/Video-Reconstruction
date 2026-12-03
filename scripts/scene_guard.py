"""Scene guard: keep an edited scene only if it agrees with the observed depth at least as well as the scene it
started from. No ground truth: the reference is the shot's own observed depth (evidence npz, DA3).

  python scripts/scene_guard.py BASE.blend EDITED.blend EVIDENCE.npz [--out guard.json]

For each scene, at the evidence keyframes: rendered view-Z depth (Blender data pass) vs observed depth, on pixels
that are observed, not a person and not sky:
  covered  share of those pixels the scene has a surface at
  ordinal  share of random pixel pairs (depths differing by > 10 %) whose order the scene gets right
  score    covered_all (share of the whole frame with a surface: the evaluator counts every pixel) * ordinal
Decision: EDITED if its score >= BASE's score - MARGIN, else BASE. Prints and writes both.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

MARGIN = 0.0
PAIRS = 4000


def measure(depth: np.ndarray, ev, rng) -> dict:
    obs = ev["depth"].astype(np.float32)
    T, h, w = obs.shape
    cov_n = cov_d = agree = tot = 0
    all_n = all_d = 0
    for j in range(T):
        r = cv2.resize(depth[j], (w, h), interpolation=cv2.INTER_NEAREST)
        valid = np.isfinite(obs[j]) & (obs[j] > 0) & ~ev["person_px"][j].astype(bool) & ~(ev["sky_px"][j].astype(bool) if "sky_px" in ev.files else False)  # older evidence has no sky mask
        cov_d += int(valid.sum())
        all_n += int((r > 0).sum())
        all_d += r.size
        both = valid & (r > 0)
        cov_n += int(both.sum())
        idx = np.flatnonzero(both)
        if len(idx) < 50:
            continue
        a = rng.choice(idx, PAIRS)
        b = rng.choice(idx, PAIRS)
        oa, ob = obs[j].ravel()[a], obs[j].ravel()[b]
        keep = np.abs(oa - ob) > 0.1 * np.minimum(oa, ob)
        ra, rb = r.ravel()[a][keep], r.ravel()[b][keep]
        agree += int((np.sign(ra - rb) == np.sign(oa[keep] - ob[keep])).sum())
        tot += int(keep.sum())
    covered = cov_n / max(cov_d, 1)
    ordinal = agree / max(tot, 1)
    return {"covered_all": round(all_n / max(all_d, 1), 4), "covered": round(covered, 4), "ordinal": round(ordinal, 4), "score": round(all_n / max(all_d, 1) * ordinal, 4)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("edited")
    ap.add_argument("evidence")
    ap.add_argument("--out")
    a = ap.parse_args()
    from vrecon.scene.guard import blend_depth
    ev = np.load(a.evidence, allow_pickle=True)
    kf = [int(f) for f in ev["kf"]]
    w = int(ev["depth"].shape[2])
    res = {}
    for tag, path in (("base", a.base), ("edited", a.edited)):
        res[tag] = measure(blend_depth(path, kf, w), ev, np.random.default_rng(0))
    res["keep"] = "edited" if res["edited"]["score"] >= res["base"]["score"] - MARGIN else "base"
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
