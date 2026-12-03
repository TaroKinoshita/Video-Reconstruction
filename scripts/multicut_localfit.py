"""S3: per-place depth correction inside a cut, so that linked cuts agree (10.2: a per-cut scale does not help B).

  python scripts/multicut_localfit.py RUN_DIR SHOT_PREFIX OUT_RUN_DIR [--exclude EXCL.masks.npz] [--cuts 0,1,2]
         [--deg 2]

For each cut (the one with most frames stays fixed), the other cuts' static points are z-buffered into its frames
(s4_fill_test.splat). On pixels both see, fit
    log z_other - log z_own = poly(u, v, log z_own)      (full polynomial of degree --deg, robust: 3 rounds
                                                           dropping the worst 30 %)
on the EVEN frames of the cut only, and judge on the ODD frames: agreement = share of overlap pixels within 15 %.
The correction is applied (points moved along their camera rays) only when it raises the odd-frame agreement.
Writes the corrected run (same layout) and localfit.json.
"""
from __future__ import annotations

import argparse
import itertools
import json
import shutil
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from s4_fill_test import STEP, cam, splat, static  # noqa: E402

import cv2  # noqa: E402


def feats(u, v, lz, deg):
    cols = []
    for a, b, c in itertools.product(range(deg + 1), repeat=3):
        if a + b + c <= deg:
            cols.append(u ** a * v ** b * lz ** c)
    return np.stack(cols, 1)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("prefix")
    ap.add_argument("out")
    ap.add_argument("--exclude")
    ap.add_argument("--cuts")
    ap.add_argument("--deg", type=int, default=2)
    a = ap.parse_args()
    run, out = Path(a.run), Path(a.out)
    z = dict(np.load(run / "4rc.npz"))
    fr = json.loads((run / "frames.json").read_text(encoding="utf-8"))
    excl = np.load(a.exclude)["masks"] if a.exclude else None
    h, w = z["pred_0_pts"].shape[1:3]
    hs, ws = h // STEP, w // STEP
    cuts = [int(c) for c in a.cuts.split(",")] if a.cuts else sorted({c for c, _ in fr})
    st = {i: static(fr, a.prefix, excl, i, w, h) for i, (c, _) in enumerate(fr) if c in cuts}
    vv, uu = np.mgrid[0:hs, 0:ws]
    un, vn = (uu / ws * 2 - 1).astype(np.float64), (vv / hs * 2 - 1).astype(np.float64)

    def pts(c):
        return np.concatenate([z[f"pred_{i}_pts"][0].astype(np.float64)[st[i]][::3]
                               for i, (cc, _) in enumerate(fr) if cc == c])

    def samples(c, frames):
        others = np.concatenate([pts(o) for o in cuts if o != c])
        U, V, ZO, ZT = [], [], [], []
        for i in frames:
            w2c, K = cam(z, i)
            P = z[f"pred_{i}_pts"][0].astype(np.float64)
            zo = (P @ w2c[:3, :3].T + w2c[:3, 3])[..., 2]
            zo = cv2.resize(zo.astype(np.float32), (ws, hs), interpolation=cv2.INTER_NEAREST)
            m = cv2.resize(st[i].astype(np.uint8), (ws, hs), interpolation=cv2.INTER_NEAREST) > 0
            d = splat(others, w2c, K, w, h)
            k = m & np.isfinite(d) & (zo > 0) & (d > 0)
            U.append(un[k]); V.append(vn[k]); ZO.append(zo[k]); ZT.append(d[k])
        return [np.concatenate(x) for x in (U, V, ZO, ZT)]

    nfr = {c: sum(1 for cc, _ in fr if cc == c) for c in cuts}
    ref = max(cuts, key=lambda c: nfr[c])
    rep = {"reference": ref, "deg": a.deg}
    for c in cuts:
        if c == ref:
            continue
        idx = [i for i, (cc, _) in enumerate(fr) if cc == c]
        even, odd = idx[0::2], idx[1::2] or idx[:1]
        U, V, ZO, ZT = samples(c, even)
        if len(ZO) < 500:
            rep[str(c)] = {"pixels": int(len(ZO)), "why": "too little overlap"}
            continue
        lz = np.log(ZO)
        mu, sd = lz.mean(), lz.std() + 1e-6
        A = feats(U, V, (lz - mu) / sd, a.deg)
        y = np.log(ZT) - lz
        keep = np.ones(len(y), bool)
        for _ in range(3):
            coef, *_ = np.linalg.lstsq(A[keep], y[keep], rcond=None)
            r = np.abs(y - A @ coef)
            keep = r <= np.percentile(r, 70)
        Uo, Vo, ZOo, ZTo = samples(c, odd)
        corr = np.exp(feats(Uo, Vo, (np.log(ZOo) - mu) / sd, a.deg) @ coef)
        before = float((np.abs(ZTo - ZOo) < 0.15 * ZTo).mean())
        after = float((np.abs(ZTo - ZOo * corr) < 0.15 * ZTo).mean())
        fit_before = float((np.abs(ZT - ZO) < 0.15 * ZT).mean())
        fit_after = float((np.abs(ZT - ZO * np.exp(A @ coef)) < 0.15 * ZT).mean())
        rec = {"pixels_fit": int(len(ZO)), "pixels_judge": int(len(ZOo)), "fit_agree_before": round(fit_before, 3),
               "fit_agree_after": round(fit_after, 3), "judge_agree_before": round(before, 3),
               "judge_agree_after": round(after, 3)}
        if after <= before:
            rec["kept"] = "no change"
            rep[str(c)] = rec
            print(c, rec, flush=True)
            continue
        for i in idx:
            w2c, _ = cam(z, i)
            C = -w2c[:3, :3].T @ w2c[:3, 3]
            P = z[f"pred_{i}_pts"][0].astype(np.float64)
            zz = (P @ w2c[:3, :3].T + w2c[:3, 3])[..., 2]
            H_, W_ = zz.shape
            vf, uf = np.mgrid[0:H_, 0:W_]
            ok = zz > 1e-6
            f = np.ones_like(zz)
            F = feats((uf[ok] / W_ * 2 - 1), (vf[ok] / H_ * 2 - 1), (np.log(zz[ok]) - mu) / sd, a.deg)
            f[ok] = np.exp(F @ coef)
            z[f"pred_{i}_pts"] = ((C + (P - C) * f[..., None])[None]).astype(z[f"pred_{i}_pts"].dtype)
        rec["applied"] = True
        rep[str(c)] = rec
        print(c, rec, flush=True)
    out.mkdir(parents=True, exist_ok=True)
    np.savez(out / "4rc.npz", **z)
    shutil.copy(run / "frames.json", out / "frames.json")
    (out / "localfit.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
