"""S3: Blender scene of a joint 4RC run (one mesh per cut, one camera per cut) and renders next to the film.

  python scripts/multicut_scene.py RUN_DIR SHOT_PREFIX OUT_DIR [EXCLUDE.masks.npz]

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


def main() -> int:
    run, prefix, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    z = np.load(run / "4rc.npz")
    fr = json.loads((run / "frames.json").read_text(encoding="utf-8"))
    n = len(fr)
    h, w = z["pred_0_pts"].shape[1:3]
    excl = None
    if len(sys.argv) > 4:
        e = np.load(sys.argv[4])
        ids = json.loads(str(e["id_map"]))
        excl = np.isin(e["masks"], [int(k) for k, v in ids.items() if not str(v).startswith("obs_")])
    cuts = sorted({c for c, _ in fr})
    data = {"size": np.array([w, h])}
    films = {}
    for c in cuts:
        idx = [i for i in range(n) if fr[i][0] == c]
        i = idx[len(idx) // 2]
        t = fr[i][1]
        mk = np.load(f"{prefix}{c:02d}.masks.npz")["masks"]
        m = cv2.resize((mk[min(t, len(mk) - 1)] > 0).astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
        m = cv2.dilate(m, np.ones((5, 5), np.uint8)) > 0
        if excl is not None:
            m |= cv2.dilate(cv2.resize(excl[i].astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST),
                            np.ones((5, 5), np.uint8)) > 0
        P = z[f"pred_{i}_pts"][0].astype(np.float64)
        img = (np.transpose(z[f"view_{i}_img"][0], (1, 2, 0)) * 0.5 + 0.5).clip(0, 1)
        films[c] = img
        c2w = z[f"pred_{i}_extrinsic"].reshape(4, 4).astype(np.float64)
        w2c = np.linalg.inv(c2w)
        dep = (P @ w2c[:3, :3].T + w2c[:3, 3])[..., 2]
        ys, xs = np.arange(0, h, 2), np.arange(0, w, 2)
        G = P[np.ix_(ys, xs)]
        D = dep[np.ix_(ys, xs)]
        ok = ~m[np.ix_(ys, xs)] & (D > 0)
        gh, gw = ok.shape
        vid = -np.ones((gh, gw), np.int64)
        vid[ok] = np.arange(ok.sum())
        faces = []
        for a, b, cc in (((0, 0), (1, 0), (0, 1)), ((1, 0), (1, 1), (0, 1))):
            A = vid[a[0]:gh - 1 + a[0], a[1]:gw - 1 + a[1]]
            B = vid[b[0]:gh - 1 + b[0], b[1]:gw - 1 + b[1]]
            C = vid[cc[0]:gh - 1 + cc[0], cc[1]:gw - 1 + cc[1]]
            DA = D[a[0]:gh - 1 + a[0], a[1]:gw - 1 + a[1]]
            DB = D[b[0]:gh - 1 + b[0], b[1]:gw - 1 + b[1]]
            DC = D[cc[0]:gh - 1 + cc[0], cc[1]:gw - 1 + cc[1]]
            mx, mn = np.maximum(np.maximum(DA, DB), DC), np.minimum(np.minimum(DA, DB), DC)
            good = (A >= 0) & (B >= 0) & (C >= 0) & (mx < 1.05 * mn)
            faces.append(np.stack([A[good], B[good], C[good]], 1))
        data[f"verts_{c}"] = G[ok].astype(np.float32)
        data[f"cols_{c}"] = img[np.ix_(ys, xs)][ok].astype(np.float32)
        data[f"faces_{c}"] = np.concatenate(faces).astype(np.int32)
        data[f"cam_{c}_c2w"] = c2w
        data[f"cam_{c}_K"] = z[f"pred_{i}_intrinsic"].astype(np.float64)
        data[f"cam_{c}_cut"] = np.array(c)
    np.savez(out / "mesh.npz", **data)
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", str(ROOT / "src/vrecon/scene/multicut_blend.py"), "--",
                        str(out / "mesh.npz"), str(out)], capture_output=True, encoding="utf-8", errors="replace")
    (out / "blender.log").write_text(r.stdout + r.stderr, encoding="utf-8")
    if r.returncode:
        print(r.stderr[-2000:])
        return 1
    for c in cuts:
        row = [films[c]]
        for tag in ("all", "others"):
            im = cv2.imdecode(np.fromfile(str(out / f"cam_{c}_{tag}.png"), np.uint8), cv2.IMREAD_COLOR)[..., ::-1] / 255.0
            row.append(cv2.resize(im, (w, h)))
        sheet = (np.concatenate(row, 1) * 255).astype(np.uint8)
        sheet = cv2.resize(sheet, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
        cv2.putText(sheet, f"cut {c}: film | render, all cuts | render, other cuts only", (8, 22),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 0), 1)
        ok, buf = cv2.imencode(".jpg", sheet[..., ::-1])
        buf.tofile(str(out / f"sheet_cut{c}.jpg"))
    print("ok", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
