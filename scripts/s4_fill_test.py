"""S4 hidden-cut test: hide one cut, rebuild its view from the other cuts (+ fill rules), compare with what the
hidden cut itself saw. No ground truth: the reference is the hidden cut's own 4RC depth (joint run, same frame).

  python scripts/s4_fill_test.py RUN_DIR SHOT_PREFIX OUT.json [--exclude EXCL.masks.npz] [--cuts 0,1,4,7]

Fill levels (each adds to the previous; only empty pixels are filled, observed surfaces never move):
  others   points of the other cuts, z-buffered into the hidden cut's cameras (S4 step 1)
  planes   + dominant planes (RANSAC) of the other cuts' points, extended within 1.5 x their inlier extent (step 2)
  mirror   + the other cuts' points mirrored across the dominant vertical plane that is most symmetric (step 3:
           repeat what exists; accepted only if it agrees with the other cuts where they overlap)
Scored on the hidden cut's static pixels (not person, not excluded), at every frame of that cut in the run:
  covered  share with a predicted surface
  close    share of covered pixels within 15 % of the hidden cut's depth
  ordinal  share of random pixel pairs (depths > 10 % apart) in the right order
  unseen_* the same, only on pixels the other cuts do not cover (what only filling can supply)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

STEP = 2


def static(fr, prefix, excl, i, w, h):
    c, t = fr[i]
    mk = np.load(f"{prefix}{c:02d}.masks.npz")["masks"]
    m = cv2.resize((mk[min(t, len(mk) - 1)] > 0).astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
    m = cv2.dilate(m, np.ones((5, 5), np.uint8)) > 0
    if excl is not None:
        m |= cv2.dilate(cv2.resize(excl[i].astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST),
                        np.ones((5, 5), np.uint8)) > 0
    return ~m


def cam(z, j):
    c2w = z[f"pred_{j}_extrinsic"].reshape(4, 4).astype(np.float64)
    return np.linalg.inv(c2w), z[f"pred_{j}_intrinsic"].astype(np.float64)


def splat(P, w2c, K, w, h):
    d = np.full((h // STEP, w // STEP), np.inf)
    if len(P) == 0:
        return d
    cc = P @ w2c[:3, :3].T + w2c[:3, 3]
    cc = cc[cc[:, 2] > 0.05]
    u = np.floor((K[0, 0] * cc[:, 0] / cc[:, 2] + K[0, 2]) / STEP).astype(int)
    v = np.floor((K[1, 1] * cc[:, 1] / cc[:, 2] + K[1, 2]) / STEP).astype(int)
    ok = (u >= 0) & (u < d.shape[1]) & (v >= 0) & (v < d.shape[0])
    np.minimum.at(d, (v[ok], u[ok]), cc[ok, 2])
    # close one-pixel gaps between splatted points (point density), never over a nearer value
    fin = np.where(np.isfinite(d), d, 0).astype(np.float32)
    grown = cv2.dilate(np.where(fin > 0, -fin, -1e9).astype(np.float32), np.ones((3, 3), np.uint8))
    hole = ~np.isfinite(d) & (grown > -1e8)
    d[hole] = -grown[hole]
    return d


def ransac_planes(P, rng, n_planes=6, tol_rel=0.02, iters=400, lab=None):
    sel = rng.permutation(len(P))[:60000]
    P = P[sel]
    lab = np.zeros(len(P), int) if lab is None else lab[sel]
    scale = np.median(np.linalg.norm(P - np.median(P, 0), axis=1))
    tol = tol_rel * scale
    planes, rest, rlab = [], P, lab
    for _ in range(n_planes):
        if len(rest) < 500:
            break
        best = (0, None)
        for _ in range(iters):
            a, b, c = rest[rng.choice(len(rest), 3, replace=False)]
            n = np.cross(b - a, c - a)
            if np.linalg.norm(n) < 1e-9:
                continue
            n /= np.linalg.norm(n)
            k = int((np.abs((rest - a) @ n) < tol).sum())
            if k > best[0]:
                best = (k, (n, -a @ n))
        if best[1] is None or best[0] < 0.05 * len(P):
            break
        n, d0 = best[1]
        inl = np.abs(rest @ n + d0) < tol
        Q = rest[inl]
        ql = rlab[inl]
        ncut = sum(int((ql == c).mean() >= 0.15) for c in np.unique(ql))
        e1 = np.cross(n, [1.0, 0, 0] if abs(n[0]) < 0.9 else [0, 1.0, 0])
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(n, e1)
        a1, a2 = (Q - Q.mean(0)) @ e1, (Q - Q.mean(0)) @ e2
        planes.append({"n": n, "d": d0, "c": Q.mean(0), "e1": e1, "e2": e2,
                       "r1": np.percentile(np.abs(a1), 98) * 1.5, "r2": np.percentile(np.abs(a2), 98) * 1.5,
                       "share": round(best[0] / len(P), 3), "cuts": ncut})
        rest, rlab = rest[~inl], rlab[~inl]
    return planes


def plane_depth(planes, w2c, K, w, h):
    hh, ww = h // STEP, w // STEP
    v, u = np.mgrid[0:hh, 0:ww]
    ray = np.stack([((u + 0.5) * STEP - K[0, 2]) / K[0, 0], ((v + 0.5) * STEP - K[1, 2]) / K[1, 1],
                    np.ones_like(u, float)], -1).reshape(-1, 3)
    R, t = w2c[:3, :3], w2c[:3, 3]
    o = -R.T @ t
    dw = ray @ R  # world directions (z_cam = 1)
    best = np.full(len(ray), np.inf)
    for p in planes:
        den = dw @ p["n"]
        with np.errstate(all="ignore"):
            s = -(o @ p["n"] + p["d"]) / den
        X = o + s[:, None] * dw
        r = X - p["c"]
        ok = (s > 0.05) & (np.abs(r @ p["e1"]) < p["r1"]) & (np.abs(r @ p["e2"]) < p["r2"])
        best = np.where(ok & (s < best), s, best)
    return best.reshape(hh, ww)


def mirror(P_other, planes, P_check, rng):
    """Mirror the other cuts' points across the plane (from the vertical-ish ones) that maps them best onto
    themselves; keep it only if the mirrored cloud lands on existing points (median distance small)."""
    S = P_other[rng.permutation(len(P_other))[:20000]]
    scale = np.median(np.linalg.norm(S - np.median(S, 0), axis=1))
    vox = 0.05 * scale
    occ = {tuple(k) for k in np.floor(P_other[::2] / vox).astype(np.int64)}
    best = None
    for p in planes:
        M = S - 2 * ((S @ p["n"] + p["d"])[:, None]) * p["n"]
        hit = float(np.mean([tuple(k) in occ for k in np.floor(M / vox).astype(np.int64)]))
        if best is None or hit > best[0]:
            best = (hit, p)
    if best is None or best[0] < 0.3:
        return np.zeros((0, 3)), (best[0] if best else 0.0)
    p = best[1]
    return P_other - 2 * ((P_other @ p["n"] + p["d"])[:, None]) * p["n"], best[0]


def score(pred, obs, valid, rng, base_cov=None):
    out = {}
    for tag, sel in (("", valid), ("unseen_", valid & ~base_cov if base_cov is not None else None)):
        if sel is None:
            continue
        n = int(sel.sum())
        cov = sel & np.isfinite(pred)
        out[tag + "px"] = n
        out[tag + "covered"] = round(cov.sum() / max(n, 1), 4)
        rel = np.abs(pred[cov] - obs[cov]) / obs[cov]
        out[tag + "close"] = round(float((rel < 0.15).mean()) if cov.any() else 0.0, 4)
        idx = np.flatnonzero(cov)
        if len(idx) > 50:
            a, b = rng.choice(idx, 4000), rng.choice(idx, 4000)
            oa, ob, pa, pb = obs.ravel()[a], obs.ravel()[b], pred.ravel()[a], pred.ravel()[b]
            k = np.abs(oa - ob) > 0.1 * np.minimum(oa, ob)
            out[tag + "ordinal"] = round(float((np.sign(pa - pb) == np.sign(oa - ob))[k].mean()) if k.any() else 0, 4)
        else:
            out[tag + "ordinal"] = None
    return out


def save_sheet(path, prefix, ct, obs, valid, d0, d1):
    from vrecon.control.core import read_video_rgb
    c, t = ct
    v = read_video_rgb(f"{prefix}{c:02d}.mp4")
    hh, ww = obs.shape
    film = cv2.resize(v[min(t, len(v) - 1)], (ww, hh))
    lo, hi = np.percentile(obs[obs > 0], [2, 98])

    def col(d):
        x = np.clip((np.log(np.where(np.isfinite(d) & (d > 0), d, hi)) - np.log(lo)) / (np.log(hi) - np.log(lo)), 0, 1)
        im = cv2.applyColorMap((255 * (1 - x)).astype(np.uint8), cv2.COLORMAP_TURBO)[..., ::-1].copy()
        im[~(np.isfinite(d) & (d > 0))] = 0
        return im
    o = col(np.where(valid, obs, np.nan))
    row = np.concatenate([film, o, col(d0), col(d1)], 1)
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, buf = cv2.imencode(".jpg", cv2.cvtColor(cv2.resize(row, (row.shape[1] * 2, row.shape[0] * 2)), cv2.COLOR_RGB2BGR))
    path.write_bytes(buf.tobytes())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("prefix")
    ap.add_argument("out")
    ap.add_argument("--exclude")
    ap.add_argument("--cuts")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--sheet", help="folder for hidden_<cut>.jpg: film | hidden cut depth | others | + planes")
    a = ap.parse_args()
    run = Path(a.run)
    z = np.load(run / "4rc.npz")
    fr = json.loads((run / "frames.json").read_text(encoding="utf-8"))
    excl = np.load(a.exclude)["masks"] if a.exclude else None
    h, w = z["pred_0_pts"].shape[1:3]
    cuts = [int(c) for c in a.cuts.split(",")] if a.cuts else sorted({c for c, _ in fr})
    rng = np.random.default_rng(0)
    pts = {}
    for i, (c, _) in enumerate(fr):
        if c in cuts:
            P = z[f"pred_{i}_pts"][0].astype(np.float64)[static(fr, a.prefix, excl, i, w, h)]
            pts.setdefault(c, []).append(P[::3])
    pts = {c: np.concatenate(v) for c, v in pts.items()}
    res = {}
    for hid in cuts:
        others = np.concatenate([pts[c] for c in cuts if c != hid])
        rng = np.random.default_rng(a.seed * 100 + hid)
        lab = np.concatenate([np.full(len(pts[c]), c) for c in cuts if c != hid])
        planes = ransac_planes(others, rng, lab=lab)
        multi = [p for p in planes if p["cuts"] >= 2]
        mir, mir_hit = mirror(others, planes, None, rng)
        acc = {lvl: [] for lvl in ("others", "flat", "planes", "planes_multi", "mirror")}
        mid = [i for i, (c, _) in enumerate(fr) if c == hid]
        mid = mid[len(mid) // 2]
        for i, (c, _) in enumerate(fr):
            if c != hid:
                continue
            w2c, K = cam(z, i)
            P = z[f"pred_{i}_pts"][0].astype(np.float64)
            cc = P @ w2c[:3, :3].T + w2c[:3, 3]
            obs = cv2.resize(cc[..., 2].astype(np.float32), (w // STEP, h // STEP), interpolation=cv2.INTER_NEAREST)
            valid = cv2.resize(static(fr, a.prefix, excl, i, w, h).astype(np.uint8), (w // STEP, h // STEP),
                               interpolation=cv2.INTER_NEAREST).astype(bool) & (obs > 0)
            d0 = splat(others, w2c, K, w, h)
            d1 = np.where(np.isfinite(d0), d0, plane_depth(planes, w2c, K, w, h))
            dpm = np.where(np.isfinite(d0), d0, plane_depth(multi, w2c, K, w, h)) if multi else d0
            d2 = d1.copy()
            if len(mir):
                dm = splat(mir, w2c, K, w, h)
                d2 = np.where(np.isfinite(d1), d1, dm)
            base = np.isfinite(d0)
            # trivial filler to beat: every empty pixel at the median depth the other cuts give in this view
            dflat = np.where(base, d0, np.median(d0[base]) if base.any() else np.median(obs[obs > 0]))
            if i == mid and a.sheet:
                save_sheet(Path(a.sheet) / f"hidden_{hid}.jpg", a.prefix, fr[i], obs, valid, d0, d1)
            for lvl, d in (("others", d0), ("flat", dflat), ("planes", d1), ("planes_multi", dpm), ("mirror", d2)):
                acc[lvl].append(score(d, obs, valid, rng, base))
        res[str(hid)] = {"planes": [{"share": p["share"], "cuts": p["cuts"], "normal": np.round(p["n"], 2).tolist()} for p in planes],
                         "mirror_self_hit": round(mir_hit, 3), "mirror_used": bool(len(mir))}
        for lvl, rows in acc.items():
            m = {}
            for k in rows[0]:
                vals = [r[k] for r in rows if r[k] is not None]
                m[k] = round(float(np.mean(vals)), 4) if vals else None
            res[str(hid)][lvl] = m
        print(hid, json.dumps({k: {q: res[str(hid)][k][q] for q in ("covered", "close", "ordinal", "unseen_covered", "unseen_close", "unseen_ordinal")} for k in ("others", "flat", "planes", "planes_multi", "mirror")}), flush=True)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
