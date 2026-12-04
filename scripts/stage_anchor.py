"""Place whole cuts (camera and people) in the drawn set from a few marks read off the film.

  python scripts/stage_anchor.py STAGE.npz MARKS.json SET.fit.json

For cuts too far off for dense matching (scripts/stage_fit.py), or whose windows and columns all look alike. MARKS.json:
{"points": {name: [x,y,z]}, "repeat": [dx,dy,dz] (the set's own rhythm, e.g. from column to column: every multiple is
tried), "cuts": {cut: [[frame in the cut, name, u, v or null], ...]},
"floor": lowest height of a camera,
"shifts": {cut: [dx,dy,dz]} (cuts without anything to mark, moved as said)}; u, v in pixels of a 1280 wide picture.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vrecon.analysis import set_fit  # noqa: E402


def project(X, cam, f, size):
    q = np.einsum("nj,njk->nk", X - cam[:, :3, 3], cam[:, :3, :3])
    z = np.where(-q[:, 2] > 0.1, -q[:, 2], np.nan)
    return np.stack([size[0] / 2 + f * q[:, 0] / z, size[1] / 2 - f * q[:, 1] / z], 1)


def place(cams, f, size, t, X, uv, start):
    """Steps (see set_fit.carry) and the miss in pixels, beginning from a shift of the whole cut."""
    steps = [{"about": [0, 0, 0], "shift": [list(map(float, start))], "turn": [[0, 0, 0]]}]
    has = np.isfinite(uv[:, 1])
    for k in range(40):
        C = cams
        for s in steps:
            C = set_fit.carry(np.arange(len(cams)), s) @ C
        p = project(X, C[t], f, size)
        e = np.where(has, np.linalg.norm(p - np.nan_to_num(uv), axis=1), np.abs(p[:, 0] - uv[:, 0]))
        if np.isnan(e).any():
            return steps, np.full(len(e), 999.0)
        if k == 39:
            return steps, e
        q = np.where(np.isfinite(uv), uv, p)
        n = len(X)
        _, cuts, _, _ = set_fit.solve(X, C[t], np.full(n, f), size, q, np.zeros(n), np.full(n, 4.0), 1.0, t, soft=60.0, most=0)
        steps.append(cuts[0])


def main() -> int:
    d, M, out = np.load(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text("utf-8")), Path(sys.argv[3])
    info = json.loads(str(d["info"]))
    size = [1280, 1280 * info.get("size", [1280, 534])[1] / info.get("size", [1280, 534])[0]]
    fit = json.loads(out.read_text("utf-8")) if out.exists() else {"fields": [], "cuts": {}}
    for c, marks in M["cuts"].items():
        X = np.array([M["points"][m[1]] for m in marks], float)
        uv = np.array([[m[2], np.nan if m[3] is None else m[3]] for m in marks], float)
        t = np.array([m[0] for m in marks])
        f = info["cuts"][c]["lens_35mm"] / 36 * 1280
        n, best = len(d[f"cam_{c}"]), None
        for k in (0, 1, -1, 2, -2) if "repeat" in M else (0,):
            steps, e = place(d[f"cam_{c}"], f, size, t, X, uv, k * np.array(M.get("repeat", [0, 0, 0]), float))
            E = np.tile(np.eye(4), (n, 1, 1))
            for s in steps:
                E = set_fit.carry(np.arange(n), s) @ E
            turn = np.degrees(np.arccos(np.clip((np.trace(E[t[0], :3, :3]) - 1) / 2, -1, 1)))
            if best is None or np.mean(e) + 2 * turn < best[0]:  # the measured level and direction are mostly right
                best = np.mean(e) + 2 * turn, e, steps, E, turn, k
        _, e, steps, E, turn, k = best
        a = d[f"cam_{c}"][t[0], :3, 3]
        b = (E[t[0]] @ np.r_[a, 1])[:3]
        print(f"cut {c}: {np.median(e):.0f} px from {len(marks)} marks; moved {(b - a).round(2).tolist()} m (rhythm {k}), turned {turn:.1f} deg;",
              " ".join(f"{m[1]}@{m[0]}:{x:.0f}" for m, x in zip(marks, e)))
        if "floor" in M:  # a camera under the floor sees nothing: the cut is lifted there
            z = (E @ d[f"cam_{c}"])[:, 2, 3]
            up = np.maximum(M["floor"] - z, 0)
            g = np.exp(-0.5 * (np.arange(-18, 19) / 6.0) ** 2)
            if up.any():
                top = np.array([up[max(0, i - 12):i + 13].max() for i in range(n)])
                up = np.convolve(np.pad(top, 18, mode="edge"), g / g.sum(), "valid")
                steps.append({"about": [0, 0, 0], "shift": np.c_[0 * up, 0 * up, up].round(4).tolist(), "turn": np.zeros((n, 3)).tolist()})
        fit["cuts"][c] = steps
    for c, by in M.get("shifts", {}).items():
        fit["cuts"][c] = [{"about": [0, 0, 0], "shift": [by], "turn": [[0, 0, 0]]}]
    out.write_text(json.dumps(fit), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
