"""Join cuts the joint DA3 run could not place, through the people: across a cut a person stays where they stand and
keeps facing the same way (continuity editing; in test clips the people stand still).

  python scripts/stage_place_people.py SHOTS.npz PLACE.json OUT.json

Reads s{k}_people from SHOTS.npz (scripts/stage_shots.py: floor spot and shoulder direction of each tracked person, in
the cut's own level metres). For each cut marked "measured": false, every pairing of one of its people with a person of
the placed cuts gives a turn (shoulder directions) and a shift (floor spots); the size stays as placed. A pairing counts
the cut's people that then land within NEAR m and TURN deg of a placed person. The best count wins; a tie goes to the
pairing whose turn is nearest DA3's. People are known only roughly (about 0.5 m, 30 deg in F062), so this places a cut
to within that; it is kept only when it puts all the cut's people, at least two, on placed people, else DA3's placement stays
(one person fits any pairing: in R224 such matches put cuts 2 m off).
Placed cuts join one at a time, most people first.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

NEAR, TURN = 0.8, 40.0


def rot(d):
    t = np.radians(d)
    return np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])


def ang(a):
    return (a + 180) % 360 - 180


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shots")
    ap.add_argument("place", type=Path)
    ap.add_argument("out", type=Path)
    a = ap.parse_args()
    S = np.load(a.shots, allow_pickle=True)
    place = json.loads(a.place.read_text("utf-8"))
    ref, C = int(place["ref"]), {int(k): v for k, v in place["cuts"].items()}
    ppl = {c: S[f"s{c}_people"] if f"s{c}_people" in S.files else np.zeros((0, 4)) for c in C}
    fixed = [c for c in C if c == ref or C[c].get("measured")]
    todo = sorted([c for c in C if c not in fixed and len(ppl[c])], key=lambda c: -len(ppl[c]))

    def placed_people():
        out = []
        for c in fixed:
            v = C[c]
            for x, y, f, _ in ppl[c]:
                out.append((v.get("scale", 1) * rot(v["yaw_deg"]) @ [x, y] + v["xy"], ang(f + v["yaw_deg"])))
        return out

    for c in todo:
        G = placed_people()
        if not G:
            break
        s = C[c].get("scale", 1)
        best = None
        for x, y, f, _ in ppl[c]:
            for g, gf in G:
                yaw = ang(gf - f)
                xy = g - s * rot(yaw) @ [x, y]
                hit = 0
                for x2, y2, f2, _ in ppl[c]:
                    p = s * rot(yaw) @ [x2, y2] + xy
                    hit += any(np.linalg.norm(p - q) < NEAR and abs(ang(f2 + yaw - qf)) < TURN for q, qf in G)
                key = (hit, -abs(ang(yaw - C[c]["yaw_deg"])))
                if best is None or key > best[0]:
                    best = (key, yaw, xy)
        (hit, _), yaw, xy = best
        print(f"cut {c}: {hit} of {len(ppl[c])} people on placed people, turn {yaw:.0f} (DA3 {C[c]['yaw_deg']:.0f}), "
              f"xy {np.round(xy, 2).tolist()} (DA3 {C[c]['xy']})", flush=True)
        if hit == len(ppl[c]) and hit >= 2:  # one person always fits somewhere: it proves nothing (R224 tests)
            C[c].update({"yaw_deg": round(float(yaw), 1), "xy": [round(float(v), 2) for v in xy], "measured": True,
                         "how": f"people across the cut ({hit} matched)"})
            fixed.append(c)
        else:
            C[c]["how"] = "people did not match; DA3 kept"
    place["cuts"] = {str(k): v for k, v in C.items()}
    a.out.write_text(json.dumps(place, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
