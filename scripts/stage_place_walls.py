"""Join cuts the joint DA3 run could not place, by their walls seen from above.

  python scripts/stage_place_walls.py SHOTS.npz PLACE.json OUT.json [--all]

Every cut is already level and in metres on its own (scripts/stage_shots.py). Seen from above, the points of its walls
make lines; a cut seen from another place shows the same walls. For each cut marked "measured": false (--all: every
cut but the reference), try the turns that make its walls run with the placed ones (its wall direction +0/90/180/270
deg, and DA3's own turn, each +-4 deg) and, per turn, the shift that lays the most of its wall map on the placed cuts'
walls (FFT cross-correlation, 0.1 m grid). The size stays as placed when it came from people; a size from DA3 is
searched too (0.6-1.6x). Kept only when the best match is clearly better than the second-best distinct one, else the
DA3 placement stays. Placed cuts join the map one at a time, best match first.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

CELL = 0.1


def walls(P: np.ndarray) -> np.ndarray:
    """Top-view points of the walls: above the floor and below the ceiling, where tall things stand."""
    return P[(P[:, 2] > 0.4) & (P[:, 2] < 2.2), :2]


def turn_pts(p, yaw, s, xy):
    t = np.radians(yaw)
    R = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
    return s * p @ R.T + xy


def grid(p, lo, shape):
    g = np.zeros(shape)
    i = np.floor((p - lo) / CELL).astype(int)
    ok = (i[:, 0] >= 0) & (i[:, 0] < shape[0]) & (i[:, 1] >= 0) & (i[:, 1] < shape[1])
    np.add.at(g, (i[ok, 0], i[ok, 1]), 1)
    g = np.minimum(g, 3)  # many points on one cell (a close wall) do not outweigh the rest
    k = np.array([0.25, 0.5, 0.25])  # a little blur: walls measured a few cm apart still meet
    g = np.apply_along_axis(lambda r: np.convolve(r, k, "same"), 0, g)
    return np.apply_along_axis(lambda r: np.convolve(r, k, "same"), 1, g)


def best_shift(A, B):
    """Shift (cells) of B that lays it most on A, and how much lies on A (normalised)."""
    F = np.fft.irfft2(np.fft.rfft2(A) * np.conj(np.fft.rfft2(B)), A.shape)
    i = np.unravel_index(np.argmax(F), F.shape)
    sh = np.array([i[0] if i[0] <= A.shape[0] // 2 else i[0] - A.shape[0], i[1] if i[1] <= A.shape[1] // 2 else i[1] - A.shape[1]])
    return sh, float(F[i] / max(np.sqrt((A ** 2).sum() * (B ** 2).sum()), 1e-9))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shots")
    ap.add_argument("place", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--margin", type=float, default=1.15, help="best match must beat the second distinct one by this factor")
    a = ap.parse_args()
    S = np.load(a.shots, allow_pickle=True)
    info = json.loads(str(S["info"]))["shots"]
    place = json.loads(a.place.read_text("utf-8"))
    ref, C = int(place["ref"]), {int(k): v for k, v in place["cuts"].items()}
    W = {c: walls(S[f"s{c}_pts"]) for c in C}
    todo = [c for c in C if c != ref and (a.all or not C[c].get("measured"))]
    fixed = [c for c in C if c not in todo]
    while todo:
        base = np.concatenate([turn_pts(W[c], C[c]["yaw_deg"], C[c].get("scale", 1), np.array(C[c]["xy"])) for c in fixed])
        lo = base.min(0) - 12
        shape = tuple((np.ceil((base.max(0) + 12 - lo) / CELL)).astype(int))
        A = grid(base, lo, shape)
        found = {}
        for c in todo:
            sizes = [C[c].get("scale", 1)] if C[c].get("size_from") == "people" else list(np.round(np.geomspace(0.6, 1.6, 11) * C[c].get("scale", 1), 3))
            wy = info[c].get("wall_yaw")
            base_turns = [C[c]["yaw_deg"]] + ([((info[ref].get("wall_yaw") or 0) - wy + 90 * k) for k in range(4)] if wy is not None and not np.isnan(wy) else [])
            cand = []
            for y0 in base_turns:
                for dy in range(-4, 5, 2):
                    for s in sizes:
                        p = turn_pts(W[c], y0 + dy, s, 0)
                        B = grid(p - p.mean(0) + (lo + np.array(shape) * CELL / 2), lo, shape)
                        sh, sc = best_shift(A, B)
                        xy = sh * CELL - p.mean(0) + (lo + np.array(shape) * CELL / 2)
                        cand.append((sc, (y0 + dy) % 360, s, xy))
            cand.sort(key=lambda x: -x[0])
            top = cand[0]
            other = next((x for x in cand[1:] if abs((x[1] - top[1] + 180) % 360 - 180) > 20 or np.linalg.norm(x[3] - top[3]) > 1.0), None)
            ratio = top[0] / max(other[0], 1e-9) if other else 9.9
            found[c] = (top, ratio)
            print(f"cut {c}: best match {top[0]:.3f} at turn {top[1]:.0f} deg, xy {np.round(top[3], 2).tolist()}, size {top[2]}; "
                  f"next other {other[0] if other else 0:.3f} (x{ratio:.2f}); DA3 had turn {C[c]['yaw_deg']:.0f}, xy {C[c]['xy']}", flush=True)
        c = max(found, key=lambda k: found[k][1])
        (sc, yaw, s, xy), ratio = found[c]
        if ratio >= a.margin:
            C[c].update({"yaw_deg": round(float((yaw + 180) % 360 - 180), 1), "xy": [round(float(v), 2) for v in xy], "scale": float(s),
                         "measured": True, "how": f"walls from above (match {sc:.2f}, x{ratio:.2f} over the next)"})
            fixed.append(c)
        else:
            C[c]["how"] = f"walls from above unsure (x{ratio:.2f}); DA3 kept"
        todo.remove(c)
    place["cuts"] = {str(k): v for k, v in C.items()}
    a.out.write_text(json.dumps(place, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
