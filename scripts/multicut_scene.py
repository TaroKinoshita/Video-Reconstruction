"""S3: Blender scene of a joint 4RC run (one mesh per cut, one camera per cut) and renders next to the film.

  python scripts/multicut_scene.py RUN_DIR SHOT_PREFIX OUT_DIR [EXCLUDE.masks.npz] [--all-frames]

--all-frames: every frame of a cut adds its grid mesh (every 4th pixel) to that cut's mesh, and every frame gets a
camera; the sheets become one row per frame, written as sheet_cut{c}.mp4 too.

Per cut, the middle frame's point map becomes a grid mesh of its static pixels (people and EXCLUDE labels left out,
as multicut_check.py), every 2nd pixel, faces dropped across depth jumps (> 5 %), coloured from the film.
Cameras: the middle frame of each cut. Runs src/vrecon/scene/multicut_blend.py in Blender and writes
sheet_cut{c}.jpg: film | render of all cuts | render of the other cuts only (what the rest of the scene puts in
this camera's view; black = nothing there).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

BLENDER = os.environ.get("VRECON_BLENDER", r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe")
ROOT = Path(__file__).resolve().parents[1]


def static_mask(z, fr, prefix, excl, i, w, h):
    c, t = fr[i]
    mk = np.load(f"{prefix}{c:02d}.masks.npz")["masks"]
    m = cv2.resize((mk[min(t, len(mk) - 1)] > 0).astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
    m = cv2.dilate(m, np.ones((5, 5), np.uint8)) > 0
    if excl is not None:
        m |= cv2.dilate(cv2.resize(excl[i].astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST),
                        np.ones((5, 5), np.uint8)) > 0
    return ~m


def fuse_ref(z, fr, prefix, excl, idx, ref, step, w, h):
    """Median depth on the reference frame's grid over every frame of the cut (static points projected in)."""
    c2w = z[f"pred_{ref}_extrinsic"].reshape(4, 4).astype(np.float64)
    K = z[f"pred_{ref}_intrinsic"].astype(np.float64)
    w2c = np.linalg.inv(c2w)
    ys, xs = np.arange(0, h, step), np.arange(0, w, step)
    gh, gw = len(ys), len(xs)
    stack = np.full((len(idx), gh, gw), np.nan)
    for k, j in enumerate(idx):
        P = z[f"pred_{j}_pts"][0].astype(np.float64)[static_mask(z, fr, prefix, excl, j, w, h)]
        cc = P @ w2c[:3, :3].T + w2c[:3, 3]
        cc = cc[cc[:, 2] > 0.05]
        u = np.round((K[0, 0] * cc[:, 0] / cc[:, 2] + K[0, 2]) / step).astype(int)
        v = np.round((K[1, 1] * cc[:, 1] / cc[:, 2] + K[1, 2]) / step).astype(int)
        ins = (u >= 0) & (u < gw) & (v >= 0) & (v < gh)
        u, v, d = u[ins], v[ins], cc[ins, 2]
        o = np.argsort(-d)  # nearest written last
        stack[k, v[o], u[o]] = d[o]
    votes = np.isfinite(stack).sum(0)
    with np.errstate(all="ignore"):
        med = np.nanmedian(stack, 0)
    med[votes < 2] = np.nan
    X, Y = np.meshgrid(xs, ys)
    rays = np.stack([(X - K[0, 2]) / K[0, 0], (Y - K[1, 2]) / K[1, 1], np.ones_like(X, float)], -1)
    return {"median": med, "rays": rays, "c2w": c2w, "K": K}


def main() -> int:
    run, prefix, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]).resolve()  # noqa
    out.mkdir(parents=True, exist_ok=True)
    z = np.load(run / "4rc.npz")
    fr = json.loads((run / "frames.json").read_text(encoding="utf-8"))
    n = len(fr)
    h, w = z["pred_0_pts"].shape[1:3]
    excl = None
    fuse = "--fuse" in sys.argv
    allf = "--all-frames" in sys.argv or fuse
    skip = set()
    argv = sys.argv[1:]
    if "--skip" in argv:  # cuts that were not placed: left out of the scene (their place is unknown)
        k = argv.index("--skip")
        skip = {int(c) for c in argv[k + 1].split(",") if c}
        argv = argv[:k] + argv[k + 2:]
    args = [x for x in argv if x not in ("--all-frames", "--fuse")]
    if len(args) > 3:
        e = np.load(args[3])
        ids = json.loads(str(e["id_map"]))
        excl = np.isin(e["masks"], [int(k) for k, v in ids.items() if not str(v).startswith("obs_")])
    cuts = sorted({c for c, _ in fr} - skip)
    data = {"size": np.array([w, h])}
    films = {}
    step = 4 if allf else 2
    camcut = {}
    for c in cuts:
        idx = [i for i in range(n) if fr[i][0] == c]
        use = idx if allf else [idx[len(idx) // 2]]
        ref = idx[len(idx) // 2]
        Vs, Cs, Fs, off = [], [], [], 0
        if fuse:
            fz = fuse_ref(z, fr, prefix, excl, idx, ref, step, w, h)
        for i in ([ref] + [j for j in use if j != ref]) if fuse else use:
            t = fr[i][1]
            mk = np.load(f"{prefix}{c:02d}.masks.npz")["masks"]
            m = cv2.resize((mk[min(t, len(mk) - 1)] > 0).astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
            m = cv2.dilate(m, np.ones((5, 5), np.uint8)) > 0
            if excl is not None:
                m |= cv2.dilate(cv2.resize(excl[i].astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST),
                                np.ones((5, 5), np.uint8)) > 0
            P = z[f"pred_{i}_pts"][0].astype(np.float64)
            img = (np.transpose(z[f"view_{i}_img"][0], (1, 2, 0)) * 0.5 + 0.5).clip(0, 1)
            films[i] = img
            c2w = z[f"pred_{i}_extrinsic"].reshape(4, 4).astype(np.float64)
            w2c = np.linalg.inv(c2w)
            dep = (P @ w2c[:3, :3].T + w2c[:3, 3])[..., 2]
            ys, xs = np.arange(0, h, step), np.arange(0, w, step)
            G = P[np.ix_(ys, xs)]
            D = dep[np.ix_(ys, xs)]
            ok = ~m[np.ix_(ys, xs)] & (D > 0)
            if fuse and i == ref:  # the reference grid takes the median depth of every frame of the cut
                Dm = fz["median"]
                use_m = np.isfinite(Dm) & ok
                rays = fz["rays"]
                G = G.copy()
                G[use_m] = (rays[use_m] * Dm[use_m][:, None]) @ c2w[:3, :3].T + c2w[:3, 3]
                D = np.where(use_m, Dm, D)
            elif fuse:  # other frames add only what the reference view does not see
                rw2c = np.linalg.inv(fz["c2w"])
                cr = G @ rw2c[:3, :3].T + rw2c[:3, 3]
                Kr = fz["K"]
                with np.errstate(divide="ignore", invalid="ignore"):
                    ur = Kr[0, 0] * cr[..., 0] / cr[..., 2] + Kr[0, 2]
                    vr = Kr[1, 1] * cr[..., 1] / cr[..., 2] + Kr[1, 2]
                seen = (cr[..., 2] > 0.05) & (ur >= 0) & (ur < w) & (vr >= 0) & (vr < h)
                ok &= ~seen
            gh, gw = ok.shape
            vid = -np.ones((gh, gw), np.int64)
            vid[ok] = np.arange(ok.sum())
            for a, b, cc in (((0, 0), (1, 0), (0, 1)), ((1, 0), (1, 1), (0, 1))):
                A = vid[a[0]:gh - 1 + a[0], a[1]:gw - 1 + a[1]]
                B = vid[b[0]:gh - 1 + b[0], b[1]:gw - 1 + b[1]]
                C = vid[cc[0]:gh - 1 + cc[0], cc[1]:gw - 1 + cc[1]]
                DA = D[a[0]:gh - 1 + a[0], a[1]:gw - 1 + a[1]]
                DB = D[b[0]:gh - 1 + b[0], b[1]:gw - 1 + b[1]]
                DC = D[cc[0]:gh - 1 + cc[0], cc[1]:gw - 1 + cc[1]]
                mx, mn = np.maximum(np.maximum(DA, DB), DC), np.minimum(np.minimum(DA, DB), DC)
                good = (A >= 0) & (B >= 0) & (C >= 0) & (mx < 1.05 * mn)
                Fs.append(np.stack([A[good], B[good], C[good]], 1) + off)
            Vs.append(G[ok])
            Cs.append(img[np.ix_(ys, xs)][ok])
            off += int(ok.sum())
            # the person on this frame (people pixels, slightly eroded), shown only when this frame's camera renders
            pmk = cv2.erode(cv2.resize((mk[min(t, len(mk) - 1)] > 0).astype(np.uint8), (w, h),
                                       interpolation=cv2.INTER_NEAREST), np.ones((3, 3), np.uint8)) > 0
            ys2, xs2 = np.arange(0, h, 2), np.arange(0, w, 2)
            D2 = dep[np.ix_(ys2, xs2)]
            ok2 = pmk[np.ix_(ys2, xs2)] & (D2 > 0)
            if ok2.sum() > 10:
                vid2 = -np.ones(ok2.shape, np.int64)
                vid2[ok2] = np.arange(ok2.sum())
                gh2, gw2 = ok2.shape
                F2 = []
                for a, b, cc in (((0, 0), (1, 0), (0, 1)), ((1, 0), (1, 1), (0, 1))):
                    sl = lambda X, o: X[o[0]:gh2 - 1 + o[0], o[1]:gw2 - 1 + o[1]]
                    A, B, C = sl(vid2, a), sl(vid2, b), sl(vid2, cc)
                    mx = np.maximum(np.maximum(sl(D2, a), sl(D2, b)), sl(D2, cc))
                    mn = np.minimum(np.minimum(sl(D2, a), sl(D2, b)), sl(D2, cc))
                    good = (A >= 0) & (B >= 0) & (C >= 0) & (mx < 1.05 * mn)
                    F2.append(np.stack([A[good], B[good], C[good]], 1))
                data[f"person_{i}_verts"] = P[np.ix_(ys2, xs2)][ok2].astype(np.float32)
                data[f"person_{i}_cols"] = img[np.ix_(ys2, xs2)][ok2].astype(np.float32)
                data[f"person_{i}_faces"] = np.concatenate(F2).astype(np.int32)
            data[f"cam_{i}_c2w"] = c2w
            data[f"cam_{i}_K"] = z[f"pred_{i}_intrinsic"].astype(np.float64)
            data[f"cam_{i}_cut"] = np.array(c)
            camcut[i] = c
        data[f"verts_{c}"] = np.concatenate(Vs).astype(np.float32)
        data[f"cols_{c}"] = np.concatenate(Cs).astype(np.float32)
        data[f"faces_{c}"] = np.concatenate(Fs).astype(np.int32)
    np.savez(out / "mesh.npz", **data)
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", str(ROOT / "src/vrecon/scene/multicut_blend.py"), "--",
                        str(out / "mesh.npz"), str(out)], capture_output=True, encoding="utf-8", errors="replace")
    (out / "blender.log").write_text(r.stdout + r.stderr, encoding="utf-8")
    if r.returncode:
        print(r.stderr[-2000:])
        return 1
    for c in cuts:
        rows = []
        for i in [i for i in camcut if camcut[i] == c]:
            row = [films[i]]
            for tag in ("all", "others"):
                im = cv2.imdecode(np.fromfile(str(out / f"cam_{i}_{tag}.png"), np.uint8), cv2.IMREAD_COLOR)[..., ::-1] / 255.0
                row.append(cv2.resize(im, (w, h)))
            sheet = (np.concatenate(row, 1) * 255).astype(np.uint8)
            sheet = cv2.resize(sheet, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
            cv2.putText(sheet, f"cut {c} frame {fr[i][1]}: film | render, all cuts | render, other cuts only", (8, 22),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 0), 1)
            rows.append(sheet)
        mid = rows[len(rows) // 2]
        ok, buf = cv2.imencode(".jpg", mid[..., ::-1])
        buf.tofile(str(out / f"sheet_cut{c}.jpg"))
        if len(rows) > 1:
            sys.path.insert(0, str(ROOT / "src"))
            from vrecon.control.core import encode_mp4
            hh, ww = rows[0].shape[:2]
            frames = np.stack([r[: hh // 2 * 2, : ww // 2 * 2] for r in rows])
            encode_mp4(frames, out / f"sheet_cut{c}.mp4", fps=2)
    print("ok", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
