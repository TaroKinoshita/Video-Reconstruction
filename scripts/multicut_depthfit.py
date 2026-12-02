"""S3: per-cut depth correction so that linked cuts agree (the misfit is inside cuts, not where cuts sit: 5.1).

  python scripts/multicut_depthfit.py RUN_DIR SHOT_PREFIX OUT_RUN_DIR [--exclude EXCL.masks.npz] [--cuts 0,1,2]

For each cut, the other cuts' static points are z-buffered into its frames (s4_fill_test.splat). On pixels both
see, fit log z_other = log a + b log z_own (robust: 3 rounds dropping the worst 30 %). Every frame of the cut is
then moved along its camera rays: z' = a z^b (b clipped to 0.7-1.4). The cut with most frames is the reference and
is not changed; the others are fitted once each, one after the other. Writes the corrected run (same layout) and depthfit.json (a, b, pixels,
agreement within 15 % before and after, for each cut).
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from s4_fill_test import STEP, cam, splat, static  # noqa: E402

import cv2  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("prefix")
    ap.add_argument("out")
    ap.add_argument("--exclude")
    ap.add_argument("--cuts")
    a = ap.parse_args()
    run, out = Path(a.run), Path(a.out)
    z = dict(np.load(run / "4rc.npz"))
    fr = json.loads((run / "frames.json").read_text(encoding="utf-8"))
    excl = np.load(a.exclude)["masks"] if a.exclude else None
    h, w = z["pred_0_pts"].shape[1:3]
    cuts = [int(c) for c in a.cuts.split(",")] if a.cuts else sorted({c for c, _ in fr})
    st = {i: static(fr, a.prefix, excl, i, w, h) for i, (c, _) in enumerate(fr) if c in cuts}

    def pts(c):
        return np.concatenate([z[f"pred_{i}_pts"][0].astype(np.float64)[st[i]][::3]
                               for i, (cc, _) in enumerate(fr) if cc == c])

    def pairs(c):
        others = np.concatenate([pts(o) for o in cuts if o != c])
        own, oth = [], []
        for i, (cc, _) in enumerate(fr):
            if cc != c:
                continue
            w2c, K = cam(z, i)
            P = z[f"pred_{i}_pts"][0].astype(np.float64)
            zo = (P @ w2c[:3, :3].T + w2c[:3, 3])[..., 2]
            zo = cv2.resize(zo.astype(np.float32), (w // STEP, h // STEP), interpolation=cv2.INTER_NEAREST)
            v = cv2.resize(st[i].astype(np.uint8), (w // STEP, h // STEP), interpolation=cv2.INTER_NEAREST) > 0
            d = splat(others, w2c, K, w, h)
            k = v & np.isfinite(d) & (zo > 0) & (d > 0)
            own.append(zo[k])
            oth.append(d[k])
        return np.concatenate(own), np.concatenate(oth)

    rep = {}
    nfr = {c: sum(1 for cc, _ in fr if cc == c) for c in cuts}
    ref = max(cuts, key=lambda c: nfr[c])  # kept as it is: otherwise every cut shrinks together (no fixed scale)
    rep["reference"] = ref
    for rnd in range(1):
        for c in cuts:
            if c == ref:
                continue
            zo, zt = pairs(c)
            if len(zo) < 500:
                rep[str(c)] = {"pixels": int(len(zo)), "why": "too little overlap"}
                continue
            x, y = np.log(zo), np.log(zt)
            keep = np.ones(len(x), bool)
            for _ in range(3):
                b, la = np.polyfit(x[keep], y[keep], 1)
                b = float(np.clip(b, 0.7, 1.4))
                la = float(np.median(y[keep] - b * x[keep]))
                r = np.abs(y - (la + b * x))
                keep = r <= np.percentile(r, 70)
            before = float((np.abs(zt - zo) < 0.15 * zt).mean())
            after = float((np.abs(zt - np.exp(la) * zo ** b) < 0.15 * zt).mean())
            if after <= before:  # only correct when it helps on this cut's own overlap
                rep.setdefault(str(c), {}).update({"round": rnd, "pixels": int(len(zo)), "kept": "no change",
                                                   "agree_before": round(before, 3)})
                continue
            for i, (cc, _) in enumerate(fr):
                if cc != c:
                    continue
                w2c, _ = cam(z, i)
                C = -w2c[:3, :3].T @ w2c[:3, 3]
                P = z[f"pred_{i}_pts"][0].astype(np.float64)
                zz = (P @ w2c[:3, :3].T + w2c[:3, 3])[..., 2:3]
                f = np.where(zz > 1e-6, np.exp(la) * np.abs(zz) ** (b - 1), 1.0)
                z[f"pred_{i}_pts"] = ((C + (P - C) * f)[None]).astype(z[f"pred_{i}_pts"].dtype)
            rep[str(c)] = {"round": rnd, "pixels": int(len(zo)), "a": round(float(np.exp(la)), 4), "b": round(b, 3),
                           "agree_before": round(before, 3), "agree_after": round(after, 3)}
            print(c, rep[str(c)], flush=True)
    out.mkdir(parents=True, exist_ok=True)
    np.savez(out / "4rc.npz", **z)
    shutil.copy(run / "frames.json", out / "frames.json")
    (out / "depthfit.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
