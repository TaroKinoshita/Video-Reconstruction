"""Make the joint placement of cuts (stage_place.py) agree with the walls: one space, not a bent one.

  python scripts/stage_place_refine.py SHOTS.npz PLACE.json OUT.json [--ref K]

1. Walls: rooms are built at right angles. Each cut knows the direction of its own walls (stage_shots.py "wall_yaw", mod 90).
   Its turn is moved by the smallest amount (at most 15 degrees) that puts its walls on the axes most placed cuts agree on.
   A larger correction means the measured turn and the walls disagree: the cut is left as it was and marked.
2. Shift: each cut's wall points (0.3 to 2.2 m high, seen from above) are slid onto the walls of the cuts already placed,
   nearest point by nearest point, trimmed, tightening from 1 m to 0.25 m. Turn and size stay. Cuts are added in the order of
   how much they share with what is placed; a cut that shares too little keeps the joint placement and is marked.
Each cut's "why" says what was done. Sizes come from the people in each cut (stage_place.py --body).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np

CELL = 0.05  # metres per grid cell for the nearest-point search


def turn2(p, yaw, xy, s=1.0):
    t = np.radians(yaw)
    return s * p @ np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]]) + np.asarray(xy)


def wrap(a, m):
    return (a + m / 2) % m - m / 2


class Target:
    """Nearest placed wall point to any point on the floor plan."""

    def __init__(self, pts):
        self.lo = pts.min(0) - 2
        g = np.ceil((pts.max(0) + 2 - self.lo) / CELL).astype(int)
        occ = np.ones(g[::-1], np.uint8)
        ij = ((pts - self.lo) / CELL).astype(int)
        occ[ij[:, 1], ij[:, 0]] = 0
        self.d, lab = cv2.distanceTransformWithLabels(occ, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        zeros = np.argwhere(occ == 0)  # label k -> k-th zero pixel in scan order
        self.at = np.zeros((lab.max() + 1, 2))
        self.at[lab[zeros[:, 0], zeros[:, 1]]] = zeros[:, ::-1] * CELL + self.lo + CELL / 2
        self.lab = lab

    def near(self, q):
        ij = np.floor((q - self.lo) / CELL).astype(int)
        h, w = self.lab.shape
        ok = (ij[:, 0] >= 0) & (ij[:, 0] < w) & (ij[:, 1] >= 0) & (ij[:, 1] < h)
        out = np.full_like(q, np.nan)
        out[ok] = self.at[self.lab[ij[ok, 1], ij[ok, 0]]]
        return out


def slide(q, target):
    """Shift that lays points q on the target, and the share of q that ends within 0.25 m."""
    shift = np.zeros(2)
    for far in (1.0, 0.7, 0.5, 0.35, 0.25, 0.25):
        n = target.near(q + shift)
        d = n - (q + shift)
        r = np.linalg.norm(d, axis=1)
        ok = r < far
        if ok.sum() < 30:
            return None, 0.0
        shift += np.median(d[ok], 0)
    n = target.near(q + shift)
    return shift, float(np.mean(np.linalg.norm(n - (q + shift), axis=1) < 0.25))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shots")
    ap.add_argument("place", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--ref", type=int)
    a = ap.parse_args()
    S = np.load(a.shots, allow_pickle=True)
    info = json.loads(str(S["info"]))["shots"]
    doc = json.loads(a.place.read_text("utf-8"))
    P = doc["cuts"]
    ref = a.ref if a.ref is not None else int(doc.get("ref", 0))
    walls = {}
    for c in map(int, P):
        p = S[f"s{c}_pts"]
        walls[c] = p[(p[:, 2] > 0.3) & (p[:, 2] < 2.2)][:, :2]
    w = [np.radians(4 * (info[int(c)]["wall_yaw"] + q["yaw_deg"])) for c, q in P.items() if q.get("measured", True)]
    axis = np.degrees(np.angle(np.mean(np.exp(1j * np.array(w))))) / 4  # the direction most cuts' walls agree on (mod 90)
    for c, q in P.items():
        d = wrap(axis - (info[int(c)]["wall_yaw"] + q["yaw_deg"]), 90)
        if abs(d) <= 15:
            q["yaw_deg"] = round(q["yaw_deg"] + d, 1)
            q["why"] += f"; walls squared to the common axes ({d:+.0f} deg)"
        else:
            q["measured"] = False
            q["why"] += f"; walls disagree with the turn by {d:+.0f} deg: turn not trusted"
    done = [ref]
    todo = [int(c) for c in P if int(c) != ref and P[c].get("measured", True)]
    while todo:
        target = Target(np.concatenate([turn2(walls[c], P[str(c)]["yaw_deg"], P[str(c)]["xy"], P[str(c)].get("scale", 1)) for c in done]))
        best = None
        for c in todo:
            q = turn2(walls[c], P[str(c)]["yaw_deg"], P[str(c)]["xy"], P[str(c)].get("scale", 1))
            shift, share = slide(q, target)
            if shift is not None and (best is None or share > best[2]):
                best = (c, shift, share)
        if best is None or best[2] < 0.15:
            for c in todo:
                P[str(c)]["why"] += "; shares too little wall with the placed cuts: joint placement kept"
            break
        c, shift, share = best
        P[str(c)]["xy"] = [round(float(v), 2) for v in np.asarray(P[str(c)]["xy"]) + shift]
        P[str(c)]["why"] += f"; slid {np.linalg.norm(shift):.2f} m onto the walls of cuts {done} ({share:.0%} of its wall points within 25 cm)"
        print(f"cut {c}: slid {np.round(shift, 2).tolist()} m, {share:.0%} on the walls", flush=True)
        done.append(c)
        todo.remove(c)
    a.out.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
