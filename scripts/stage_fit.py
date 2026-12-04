"""Fit the drawn set to the film, or say how far render and film are apart.

  python scripts/stage_fit.py PAIR.mp4 SCENE.blend OUT.json [--fit SET.fit.json] [--cuts] [--frames 12] [--skip 1]

PAIR.mp4: film on the left, our picture on the right (other columns between are ignored), one picture per scene frame.
Dense matches (gpu/match/run_roma.py), then which object every spot of ours belongs to. OUT.json: per cut, frame and
object how many pixels (of a 1280 wide picture) it is away from the film. --fit: also work out the corrections and put
them on top of those already in SET.fit.json, which stage_blend.py applies. --cuts: whole cuts may move that far too.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import zlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vrecon.analysis import set_fit  # noqa: E402
from vrecon.control.core import read_video_rgb  # noqa: E402

BLENDER = os.environ.get("VRECON_BLENDER", r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe")
LOCAL = Path(os.environ["LOCALAPPDATA"]) / "vrecon"


def call(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env=dict(os.environ, PYTHONUTF8="1"), cwd=ROOT)
    return r.stdout + r.stderr


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pair")
    ap.add_argument("blend", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--fit", type=Path)
    ap.add_argument("--cuts", type=float, default=0.0, metavar="METRES")
    ap.add_argument("--frames", type=int, default=12, help="per cut")
    ap.add_argument("--ours", type=int, default=640, help="width of one column")
    ap.add_argument("--still-cuts", type=int, nargs="*", default=[], help="cuts left out of the fit (close-ups placed by hand)")
    a = ap.parse_args()
    work = LOCAL / "work" / ("fit_" + str(zlib.crc32(str(a.blend.resolve()).encode())))
    work.mkdir(parents=True, exist_ok=True)
    v = read_video_rgb(a.pair)
    tr = work / "cuts.txt"
    log = call([BLENDER, "-b", a.blend, "--python-expr",
                f"import bpy;open(r'{tr}','w').write(' '.join(str(m.frame) for m in bpy.context.scene.timeline_markers if m.camera))"])
    if not tr.exists():
        raise SystemExit(log[-1500:])
    starts = sorted(int(x) for x in tr.read_text().split()) + [len(v) + 1]
    frames = np.unique(np.concatenate([np.linspace(s + 1, e - 2, min(a.frames, max(2, (e - s) // 5))).round().astype(int)
                                       for s, e in zip(starts, starts[1:])]))  # scene frames, from 1
    pairs, mat, hit = work / "pairs.npz", work / "m.npz", work / "hits.npz"
    w = a.ours
    np.savez(pairs, a=v[frames - 1][:, :, :w], b=v[frames - 1][:, :, -w:])
    for f in (mat, hit):
        f.unlink(missing_ok=True)
    log = call([LOCAL / "envs/match/Scripts/python.exe", "gpu/match/run_roma.py", pairs, mat])
    if not mat.exists():
        raise SystemExit(log[-1500:])
    z = np.load(mat)
    m, c = z["m"], z["c"]
    h = v.shape[1]
    ok = (m[..., 2] > 2) & (m[..., 2] < w - 2) & (m[..., 3] > 2) & (m[..., 3] < h - 2)
    ok &= ~((m[..., 1] < 34) & (m[..., 0] < 90))  # the written label
    i, j = np.nonzero(ok)
    np.savez(work / "px.npz", frame=frames[i], xy=m[i, j][:, 2:] / [w, h])
    log = call([BLENDER, "-b", a.blend, "-P", ROOT / "src/vrecon/scene/stage_hits.py", "--", work / "px.npz", hit])
    if not hit.exists():
        raise SystemExit(log[-1500:])
    H = np.load(hit)
    W, HH = H["size"]
    q = m[i, j][:, :2] / [w, h] * [W, HH]
    p = m[i, j][:, 2:] / [w, h] * [W, HH]
    off = (p - q) * 1280 / W
    n, sure = np.linalg.norm(off, axis=1), c[i, j] > 0.15
    name, cut, still = H["name"], H["cut"], set(H["still"].tolist())
    isset = np.isfinite(H["X"][:, 0]) & np.isin(name, list(still))
    rows = []
    for g in sorted(set(name[isset])):  # big things nothing could be said about: to be looked at by eye
        s = name == g
        if s.sum() > 0.01 * len(name) and sure[s].mean() < 0.02:
            print(f"not checked (blurred or plain): {g}, {100 * s.mean():.0f} % of the pictures")
    share = {g: float((name == g).mean()) for g in sorted(set(name[isset]))}
    seen = work / "seen.json"  # what the set showed before any fit: nothing may get lost behind something else
    if a.fit and not (a.fit.exists() and json.loads(a.fit.read_text("utf-8"))["fields"]):
        seen.write_text(json.dumps(share), encoding="utf-8")
    elif seen.exists():
        for g, was in json.loads(seen.read_text("utf-8")).items():
            if was > 0.0015 and share.get(g, 0) < 0.4 * was:
                print(f"LOST since the fit: {g}, {100 * was:.2f} -> {100 * share.get(g, 0):.2f} % of the pictures")
    isset &= sure
    every = np.isfinite(H["X"][:, 0]) & sure
    for cu in np.unique(cut):
        for who in np.unique(name[cut == cu]):
            s = (cut == cu) & (name == who) & every
            if s.sum() < 12 or not who:
                continue
            per = [(int(f), round(float(np.median(n[s & (frames[i] == f)])), 1)) for f in np.unique(frames[i][s]) if (s & (frames[i] == f)).sum() >= 6]
            rows.append({"cut": int(cu), "what": str(who), "set": bool(who in still), "matches": int(s.sum()),
                         "px": round(float(np.median(n[s])), 1), "right": round(float(np.median(off[s, 0])), 1),
                         "down": round(float(np.median(off[s, 1])), 1), "worst": max(per, key=lambda r: r[1]) if per else None})
        s = (cut == cu) & isset
        if s.any():
            print(f"cut {cu}: set {np.median(n[s]):.1f} px off (worst tenth over {np.percentile(n[s], 90):.1f}), {s.sum()} matches; "
                  f"people {np.median(n[(cut == cu) & every & ~isset]) if ((cut == cu) & every & ~isset).any() else float('nan'):.1f} px", flush=True)
    a.out.write_text(json.dumps(sorted(rows, key=lambda r: -r["px"]), indent=0), encoding="utf-8")
    for r in sorted((r for r in rows if r["matches"] >= 30), key=lambda r: -r["px"])[:8]:
        print("  ", r)
    if a.fit:
        s = isset & ~np.isin(cut, a.still_cuts)
        for cu in np.unique(cut[s]):  # far off, the matches are mostly mistaken (windows and columns all look alike)
            t = s & (cut == cu)
            if np.median(n[t]) > 12 or t.sum() < 300:
                print(f"cut {cu}: {np.median(n[t]):.0f} px off with {t.sum()} matches: not fitted, place its camera first (scripts/stage_anchor.py)")
                s &= cut != cu
        if not s.any():
            return 0
        f = H["lens"][s] * W
        field, cuts, e0, e1 = set_fit.solve(H["X"][s], H["cam"][s], f, (W, HH), q[s], cut[s], np.clip(c[i, j][s], 0, 1), a.cuts,
                                          frames[i][s] - np.array(starts)[np.searchsorted(starts, frames[i][s], "right") - 1])
        print(f"fit: {np.median(e0) * 1280 / W:.1f} -> {np.median(e1) * 1280 / W:.1f} px expected")
        old = json.loads(a.fit.read_text("utf-8")) if a.fit.exists() else {"fields": [], "cuts": {}}
        old["fields"].append(field)
        for k, E in cuts.items():
            old["cuts"].setdefault(str(k), []).append(E)
        a.fit.write_text(json.dumps(old), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
