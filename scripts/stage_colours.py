"""One clearly different colour per thing for the colour-coded clay (src/vrecon/scene/stage_control.py with "colours").

  python scripts/stage_colours.py THINGS.txt HITS.npz OUT.json [--people man_0 woman_0]

THINGS.txt: the scene's things (SetRoot's children), one name per line. HITS.npz: src/vrecon/scene/color_hits.py output
(which object each film-camera pixel sees). Things the film camera sees get colours first, chosen one by one as far as
possible (CIE Lab) from every colour already given, the biggest thing first; people get theirs before anything. Things
never seen take what is left (they may repeat). Writes {"colours": {thing or "person:<name>": [r, g, b]}, "order": [...]}.
"""
import argparse
import colorsys
import json
from pathlib import Path

import cv2
import numpy as np

PERSON_GAP = 45.0  # dE in Lab around each person's colour kept free


def lab(rgb):
    return cv2.cvtColor(np.array([[rgb]], np.float32), cv2.COLOR_RGB2LAB)[0, 0]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("things"); ap.add_argument("hits"); ap.add_argument("out")
    ap.add_argument("--people", nargs="*", default=[])
    a = ap.parse_args()
    things = [x.strip() for x in Path(a.things).read_text("utf-8").splitlines() if x.strip()]
    H = np.load(a.hits)
    names, hit = list(H["names"]), H["hit"]
    area = {}
    for i, n in enumerate(names):
        c = int((hit == i).sum())
        if not c:
            continue
        owner = max((t for t in things if n == t or n.startswith(t + "_")), key=len, default=None)
        if owner:
            area[owner] = area.get(owner, 0) + c
    seen = sorted(area, key=lambda t: -area[t])
    # candidates: many hues, three saturation/value levels that stay readable under clay shading
    cand = [colorsys.hsv_to_rgb(h / 36, s, v) for h in range(36) for s, v in ((.9, .95), (.5, .95), (.85, .7), (.45, .7), (.9, .45), (.25, .85))]
    cand_lab = np.array([lab(c) for c in cand])
    chosen, out, order, used = [], {}, [], np.zeros(len(cand), bool)
    fixed = [(1.0, .5, .05), (.95, .15, .65), (.1, .8, .95), (.55, .95, .1)]  # people: orange, magenta, cyan, lime
    for k, p in enumerate(a.people):
        c = fixed[k % len(fixed)]
        out[f"person:{p}"] = list(c); chosen.append(lab(c)); order.append(f"person:{p}")
    # no thing may look like a person: candidates near any person's colour are not used at all
    for k in range(len(a.people)):
        used |= np.linalg.norm(cand_lab - lab(fixed[k % len(fixed)]), axis=1) < PERSON_GAP
    for t in seen + [t for t in things if t not in area]:
        if not used.all():
            d = np.min(np.linalg.norm(cand_lab[:, None] - np.array(chosen)[None], axis=2), axis=1) if chosen else np.ones(len(cand))
            d[used] = -1
            j = int(np.argmax(d))
        else:
            j = len(out) % len(cand)
        out[t] = [round(float(x), 3) for x in cand[j]]
        chosen.append(cand_lab[j]); order.append(t)
        used[j] = True  # never twice
    Path(a.out).write_text(json.dumps({"colours": out, "order": order, "seen": seen}, indent=1), "utf-8")
    labs = [lab(out[k]) for k in order[:len(a.people) + len(seen)]]
    dmin = min(np.linalg.norm(x - y) for i, x in enumerate(labs) for y in labs[i + 1:])
    print(f"{len(a.people)} people, {len(seen)} things seen, {len(things) - len(seen)} unseen; closest pair among seen: dE {dmin:.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
