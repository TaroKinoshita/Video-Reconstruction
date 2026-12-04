"""Lamps and colours of a scene against the film: how strong and which colour every lamp has to be, how light every material.

  python scripts/stage_tone.py NAME [--rounds 1]

Each lamp is rendered alone (light adds up), the film says what the sum has to look like, so the lamps follow by least squares; what is left
over on a material in all frames is the material's own colour. Only numbers are written (set.tone.json beside the recipe), never pictures.
The scene has to use the "Standard" view.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from vrecon.control.core import read_video_rgb  # noqa: E402

BLENDER = os.environ.get("VRECON_BLENDER", r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe")


def solve(P, F, M, ids, people, names, n, keep, steps=30, hard=1.0):
    """P [frames, lamps, h, w, 3] light as rendered, F film (linear), M 0 ignore / 1 set / 2 person. hard: contrast of the film stock (the picture is light ** hard).
    Returns lamp [l, 3] and material [m, 3] factors, what was seen, how far off, and how well light and dark are spread."""
    L, A = np.ones((len(names), 3)), np.ones((n, 3))
    person = np.isin(ids, people)
    ok = (M > 0) & (ids >= 0) & (person == (M == 2))
    e = np.ones((7, 7), np.uint8)  # not near the edge of a thing: there the film already shows its neighbour
    ok &= np.array(keep)[ids] | np.array([cv2.erode(i.astype(np.float32), e) == cv2.dilate(i.astype(np.float32), e) for i in ids])
    X, y, own = np.moveaxis(P, 1, -1)[ok].astype(float), F[ok].astype(float) ** (1 / hard), ids[ok]
    f, r, c = np.nonzero(ok)
    h, w = ids.shape[1:]
    cell = own + n * (f + len(ids) * (r * 5 // h + 5 * (c * 7 // w)))  # means over patches: the film and the scene are never a pixel apart
    _, cell, size = np.unique(cell, return_inverse=True, return_counts=True)
    mean = lambda v: np.stack([np.bincount(cell, q) for q in v.reshape(len(v), -1).T], 1).reshape(len(size), *v.shape[1:]) / size.reshape(-1, *[1] * (v.ndim - 1))
    X, y, own = mean(X)[size > 11], mean(y)[size > 11], mean(own.astype(float))[size > 11].round().astype(int)
    size = size[size > 11]
    share = np.bincount(own, size, minlength=n) / size.sum()
    seen = share > 0.002
    trust = (share / (share + 0.02))[:, None]
    w = size**0.5 / (y.mean(1) + 0.03)
    for _ in range(steps):
        for c in range(3):  # lamps: least squares, held near one common change, never negative
            B = X[:, c] * A[own, c][:, None]
            G, t = (B * w[:, None]).T @ (B * w[:, None]), (B * w[:, None]).T @ (y[:, c] * w)
            common = t.sum() / max(G.sum(), 1e-9)
            k = 0.35 * np.diag(G) + 0.03 * np.trace(G) / len(G)
            for _ in range(60):
                for i in range(len(G)):
                    L[i, c] = max((t[i] - G[i] @ L[:, c] + G[i, i] * L[i, c] + k[i] * common) / (G[i, i] + k[i]), 0.25 * common)
        tint = L / L.mean(1, keepdims=True)  # a lamp may be warm or cold, not green
        L = L.mean(1, keepdims=True) * np.clip(tint, 0.93, 1.08)
        S = np.einsum("pcl,lc->pc", X, L)
        for m in np.flatnonzero(seen):
            on = own == m
            r = (size[on] @ y[on]) / np.maximum(size[on] @ S[on], 1e-6)
            if not keep[m]:
                A[m] = np.clip(0.5 * A[m] + 0.5 * r ** (0.8 * trust[m]), 0.5, 2.0)
        own_colour = seen & ~np.array(keep)
        A[own_colour] /= np.exp((share[own_colour] * np.log(A[own_colour]).mean(1)).sum() / share[own_colour].sum())  # as a whole the lamps decide how light it is
    S = np.einsum("pcl,lc->pc", X, L) * A[own]
    room = ~np.isin(own, people)
    L *= (size[room] @ y[room]).mean() / (size[room] @ S[room]).mean()
    for m in np.flatnonzero(seen & np.array(keep)):  # skin and hair: the contrast would turn them orange and burn them out
        s = size[own == m] @ np.einsum("pcl,lc->pc", X[own == m], L) / size[own == m].sum()
        A[m] = (s / s.max() * min(s.max() ** hard, 0.6)) ** (1 / hard) / s
    err = np.abs(np.einsum("pcl,lc->pc", X, L) * A[own] - y).mean() / y.mean()
    q = np.linspace(2, 98, 33)
    ok &= ~person
    tones = lambda v: np.percentile(np.clip(v.mean(1), 0, 1) ** 0.45, q)  # the spread does not mind things standing a little elsewhere
    spread = np.abs(tones((np.einsum("pcl,lc->pc", np.moveaxis(P, 1, -1)[ok].astype(float), L) * A[ids[ok]]) ** hard) - tones(F[ok])).mean()
    return L, A, seen, err, spread


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--rounds", type=int, default=1)
    a = ap.parse_args()
    d, o = Path(os.environ["LOCALAPPDATA"]) / "vrecon/work" / a.name, ROOT / "runs/auto" / a.name
    recipe = ROOT / f"evaluation/recipes/{a.name}/set.py"
    out = recipe.with_suffix(".tone.json")
    total = json.loads(out.read_text("utf-8")) if out.exists() else {"lights": {}, "materials": {}}
    cuts = json.loads(str(np.load(o / "stage.npz")["info"]))["cuts"]
    start, where = 1, []
    for c in sorted(cuts, key=int):
        where.append((start, int(c)))
        start += cuts[c]["frames"]
    blend, npz = o / "tone.blend", o / "tone.npz"
    for k in range(a.rounds):
        for cmd in ([BLENDER, "-b", "--factory-startup", "-P", ROOT / "src/vrecon/scene/stage_blend.py", "--", o / "stage.npz", recipe, blend],
                    [BLENDER, "-b", blend, "-P", ROOT / "src/vrecon/scene/tone_passes.py", "--", npz]):
            r = subprocess.run([str(x) for x in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace")
            if "Traceback" in r.stdout + r.stderr or r.returncode:
                raise SystemExit((r.stdout + r.stderr)[-3000:])
        with np.load(npz) as q:
            z = {k_: q[k_] for k_ in q.files}
        F, M = [], []
        for f in z["frames"]:
            s, c = max(q for q in where if q[0] <= f)
            h, w = z["ids"].shape[1:]
            x = read_video_rgb(d / f"{a.name}_shot{c:02d}.mp4")[f - s]
            x = cv2.resize(x, (w, h), interpolation=cv2.INTER_AREA) / 255.0
            F.append(np.where(x < 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4))
            m = np.load(d / f"{a.name}_shot{c:02d}.masks.npz")
            m = (m[m.files[0]][f - s] > 0).astype(np.uint8)
            m = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA)
            e = np.ones((3, 3), np.uint8)
            M.append(np.where(cv2.erode(m, e) > 0, 2, np.where(cv2.dilate(m, e) > 0, 0, 1)))
        mats = [str(x) for x in z["materials"]]
        people = [mats.index(str(x)) for x in z["people"]]
        if os.environ.get("TONE_KEEP"):
            np.savez(os.environ["TONE_KEEP"], F=np.array(F), M=np.array(M), people=people, **{k_: v for k_, v in z.items() if k_ != "people"})
        keep = [re.search(r"_(body|face|hair)$", m) is not None for m in mats]  # skin and hair: lighter or darker, but the wardrobe's colour
        tries = {e: solve(z["passes"], np.array(F), np.array(M), z["ids"], people, z["names"], len(mats), keep, hard=e) for e in (1.0, 1.1, 1.2, 1.3, 1.4)}
        for e, r in tries.items():
            print(f"contrast {e:.2f}: off by {r[3]:.2f}, light and dark off by {r[4]:.3f}")
        hard = min(tries, key=lambda e: tries[e][4])
        L, A, seen, err, _ = tries[hard]
        total["contrast"] = hard
        for n, v in zip(z["names"], L):
            if n != "glow":
                v = v * total["lights"].get(str(n), 1)
                total["lights"][str(n)] = np.round(v.mean() * np.clip(v / v.mean(), 0.93, 1.08), 4).tolist()
        for m in np.flatnonzero(seen):
            v = A[m] * total["materials"].get(mats[m], 1)
            total["materials"][mats[m]] = np.round(np.clip(v.mean(), 0.45, 2.2) * (v / v.mean() if keep[m] else np.clip(v / v.mean(), 0.85, 1.2)), 4).tolist()
        out.write_text(json.dumps(total, indent=1, ensure_ascii=False), encoding="utf-8")
    for p in (blend, npz, blend.with_suffix(".blend1")):
        p.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
