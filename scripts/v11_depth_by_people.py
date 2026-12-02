"""People as the ruler for the background depth of one shot.

  python scripts/v11_depth_by_people.py PREP.npz PEOPLE.npz OUT_PREP.npz [--report OUT.json]

The bodies have a size in metres (body model, one size per person), so their distance from the camera is fixed by
their size in the picture. Where a person's feet are seen, the background right below the feet is the floor they
stand on: its depth should equal the feet's depth. For every sample with the feet in frame, the pair
(floor depth, feet depth) is collected; a curve  feet = a * floor^b  is fitted (log-log, robust: median of slopes
over pairs, then median offset). The background vertices are moved along the rays from the shot's mean camera centre
so that their distance d becomes a * d^b (relative to the median camera-to-floor distance, so near the camera
nothing moves much). Needs at least MIN_PAIRS pairs, else the prep is copied unchanged and the report says so.
Writes OUT_PREP.npz (same layout, bg_v replaced) and a report with the fit and the pairs.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from v11_people_unhide import DOWN, zbuf  # noqa: E402

MIN_PAIRS = 8
FEET_SHARE = 3  # lowest percent of a body's image points taken as its feet


def pairs(d, people, f, W, H):
    bg = d["bg_v"].astype(np.float64)
    out = []
    cache = {}
    for key in [k for k in people.files if k.startswith("obs_") and k.endswith("_v")]:
        lab = key[:-2]
        ts = people[f"{lab}_t"].astype(int)
        V = people[key]
        for s, t in enumerate(ts):
            R, T = d["cam_R"][t].astype(np.float64), d["cam_T"][t].astype(np.float64)
            c = (V[s].astype(np.float64) - T) @ R
            if (c[:, 2] <= 0.05).any():
                continue
            u = f * c[:, 0] / c[:, 2] + W / 2
            v = f * c[:, 1] / c[:, 2] + H / 2
            sel = v >= np.percentile(v, 100 - FEET_SHARE)
            vf = float(v[sel].max())
            if vf >= H - 2 * DOWN or vf < 0:  # feet cut by the frame: no floor below them
                continue
            if t not in cache:
                cache[t] = zbuf(bg, R, T, f, W, H)
            zb = cache[t]
            ui, vi = int(np.median(u[sel]) / DOWN), int(vf / DOWN) + 1
            win = zb[vi:vi + 3, max(0, ui - 2):ui + 3]
            win = win[np.isfinite(win)]
            if len(win):
                zf = float(np.median(win))
                ray = np.array([(np.median(u[sel]) - W / 2) / f, (vf + DOWN - H / 2) / f, 1.0])
                Bw = T + R @ (ray * zf)  # background point below the feet
                Fw = V[s][sel].astype(np.float64).mean(0)  # the feet
                out.append((lab, int(t), zf, float(np.median(c[sel, 2])), Bw, Fw))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("prep")
    ap.add_argument("people")
    ap.add_argument("out")
    ap.add_argument("--report")
    ap.add_argument("--local", type=float, default=0.0, help="instead of one curve: move the background only near "
                    "where people stand, by the feet-minus-floor offsets, Gaussian falloff of this radius (metres)")
    ap.add_argument("--scale-only", action="store_true", help="b = 1: one scale factor (the 50-shot check found the "
                    "free power law unstable: most fits ended at the 0.5 / 2.0 limits and the mean score dropped)")
    a = ap.parse_args()
    d = np.load(a.prep, allow_pickle=True)
    info = json.loads(str(d["info"]))
    W, H = info["size"]
    f = info["f_img"]
    pp = pairs(d, np.load(a.people), f, W, H)
    out = {k: d[k] for k in d.files}
    rep = {"pairs": len(pp)}
    if a.local > 0 and len(pp) >= MIN_PAIRS:
        B = np.array([p[4] for p in pp])
        D = np.array([p[5] - p[4] for p in pp])
        X = d["bg_v"].astype(np.float64)
        num = np.zeros_like(X)
        den = np.zeros(len(X))
        for b, dv in zip(B, D):
            wgt = np.exp(-0.5 * (np.linalg.norm(X - b, axis=1) / a.local) ** 2)
            num += wgt[:, None] * dv
            den += wgt
        # full offset at a contact, fading with distance (the weight sum caps at 1 so many contacts do not add up)
        X = X + num / np.maximum(den, 1e-9)[:, None] * np.minimum(den, 1.0)[:, None]
        out["bg_v"] = X.astype(d["bg_v"].dtype)
        rep.update({"mode": "local", "radius_m": a.local,
                    "offset_median_m": round(float(np.median(np.linalg.norm(D, axis=1))), 3),
                    "moved_vertices_share": round(float((np.minimum(den, 1) > 0.1).mean()), 3)})
    elif len(pp) >= MIN_PAIRS:
        x = np.log([p[2] for p in pp])
        y = np.log([p[3] for p in pp])
        i, j = np.triu_indices(len(x), 1)
        ok = np.abs(x[i] - x[j]) > 0.05
        b = float(np.median((y[i] - y[j])[ok] / (x[i] - x[j])[ok])) if ok.any() else 1.0
        b = 1.0 if a.scale_only else float(np.clip(b, 0.5, 2.0))
        la = float(np.median(y - b * x))
        C = d["cam_T"].astype(np.float64).mean(0)
        X = d["bg_v"].astype(np.float64)
        r = np.linalg.norm(X - C, axis=1)
        r_new = np.exp(la) * np.maximum(r, 1e-6) ** b
        out["bg_v"] = (C + (X - C) * (r_new / np.maximum(r, 1e-9))[:, None]).astype(d["bg_v"].dtype)
        res = np.exp(y) / (np.exp(la) * np.exp(x) ** b)
        rep.update({"a": round(float(np.exp(la)), 4), "b": round(b, 4),
                    "ratio_feet_over_floor_median_before": round(float(np.median(np.exp(y - x))), 3),
                    "ratio_after_fit_median": round(float(np.median(res)), 3),
                    "ratio_after_fit_iqr": [round(float(q), 3) for q in np.percentile(res, [25, 75])]})
    else:
        rep["note"] = f"fewer than {MIN_PAIRS} pairs with the feet in frame: background unchanged"
    rep["pair_list"] = [{"person": p[0], "frame": p[1], "floor": round(p[2], 3), "feet": round(p[3], 3)} for p in pp]
    np.savez_compressed(a.out, **out)
    if a.report:
        Path(a.report).write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k != "pair_list"}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
