"""Strict blind comparison of two scenes of the same film (after SceneAnything's protocol): every view is shown in
both orders, a view counts only when the judge picks the same scene in both orders, and a scene is called better only
if it wins the film camera's view, loses no view, and wins a one-sided sign test over all decided (judge, view) pairs.

    python scripts/judge_pairs.py prepare A.blend B.blend FILM.png OUT [--frame N]
    python scripts/judge_pairs.py score OUT

prepare: renders each scene with src/vrecon/scene/view_check.py (film camera, side, back, top), then writes for every
view two pictures OUT/show/<code>.png = film | first | second, once A first and once B first, under random codes, in a
shuffled order. OUT/key.json (which scene is first in which picture) is for score only: a judge must never read it.
OUT/JUDGE.md is the brief for a judge (an LLM sub-agent of this session, or a person): look at OUT/show only, write
OUT/answers/<judge>.json = {"<code>": "first" | "second" | "same", ...}.
score: reads all answers, writes OUT/verdict.json and prints the verdict.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
VIEWS = ["main", "side", "back", "top"]
P_MAX = 0.05

BRIEF = """# Which rebuilt scene is better?

Every picture in `show/` has three panels: left a frame of the film, then two 3D scenes rebuilt from that film,
"first" (middle) and "second" (right), seen from the same kind of view. Views other than the film camera (side, back,
from above) show parts the film never shows: there, judge whether it is a believable, closed, solid place that fits
the film, not whether it matches the film's picture.

For each picture decide which scene is better: closer to the film (layout, sizes, shapes, colours, light), solid
separate objects, nothing floating or passing through, no holes or paper-thin shells. Plain colours are fine.
Answer "same" only when you really cannot choose. Do not try to recognise the same scene across pictures; judge each
picture on its own. Do not open any file outside `show/`.

Write your answers as JSON to `answers/<your name>.json`: {"<picture code>": "first" | "second" | "same", ...}
for every picture.
"""


def read(p: Path) -> np.ndarray:
    return cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_COLOR)


def panel(img: np.ndarray, h: int = 360) -> np.ndarray:
    return cv2.resize(img, (round(img.shape[1] * h / img.shape[0]), h), interpolation=cv2.INTER_AREA)


def prepare(a: argparse.Namespace) -> None:
    out = Path(a.out).resolve()
    (out / "show").mkdir(parents=True, exist_ok=True)
    (out / "answers").mkdir(exist_ok=True)
    for tag, blend in (("A", a.a), ("B", a.b)):
        d = out / "renders" / tag
        if not (d / "view_top.png").exists():
            cmd = [BLENDER, "-b", "--factory-startup", str(Path(blend).resolve())]
            if a.frame is not None:
                cmd += ["--python-expr", f"import bpy; bpy.context.scene.frame_set({a.frame})"]
            cmd += ["-P", str(ROOT / "src/vrecon/scene/view_check.py"), "--", str(d)]
            subprocess.run(cmd, check=True, capture_output=True, encoding="utf-8", errors="replace")
    film = panel(read(Path(a.film)))
    rng = random.Random()
    items = []
    for v in VIEWS:
        ra, rb = panel(read(out / "renders/A" / f"view_{v}.png")), panel(read(out / "renders/B" / f"view_{v}.png"))
        for first in ("A", "B"):
            x, y = (ra, rb) if first == "A" else (rb, ra)
            items.append((v, first, np.concatenate([film, x, y], 1)))
    rng.shuffle(items)
    key = {}
    for n, (v, first, im) in enumerate(items):
        code = f"p{n + 1:02d}_{rng.randrange(16**4):04x}"
        cv2.imencode(".png", im)[1].tofile(str(out / "show" / f"{code}.png"))
        key[code] = {"view": v, "first": first}
    (out / "key.json").write_text(json.dumps({"A": str(a.a), "B": str(a.b), "pictures": key}, indent=1), encoding="utf-8")
    (out / "JUDGE.md").write_text(BRIEF, encoding="utf-8")
    print(f"{len(key)} pictures in {out / 'show'}; brief {out / 'JUDGE.md'}")


def sign_p(wins: int, losses: int) -> float:
    n = wins + losses
    return sum(math.comb(n, k) for k in range(wins, n + 1)) / 2**n if n else 1.0


def score(a: argparse.Namespace) -> None:
    out = Path(a.out).resolve()
    key = json.loads((out / "key.json").read_text(encoding="utf-8"))["pictures"]
    per = {}  # (judge, view) -> list of picked scene per order
    for f in sorted((out / "answers").glob("*.json")):
        ans = json.loads(f.read_text(encoding="utf-8"))
        for code, k in key.items():
            pick = ans.get(code, "same")
            scene = None if pick == "same" else (k["first"] if pick == "first" else ("B" if k["first"] == "A" else "A"))
            per.setdefault((f.stem, k["view"]), []).append(scene)
    decided = {jv: (p[0] if len(p) == 2 and p[0] == p[1] and p[0] else None) for jv, p in per.items()}
    views = {}
    for v in VIEWS:
        got = [s for (j, vv), s in decided.items() if vv == v]
        views[v] = {"A": got.count("A"), "B": got.count("B"), "undecided": got.count(None)}
    wa = sum(x["A"] for x in views.values())
    wb = sum(x["B"] for x in views.values())
    verdict = {}
    for s, o in (("A", "B"), ("B", "A")):
        win_main = views["main"][s] > views["main"][o]
        lose_none = all(views[v][s] >= views[v][o] for v in VIEWS)
        p = sign_p(wa if s == "A" else wb, wb if s == "A" else wa)
        verdict[s] = {"wins_film_view": win_main, "loses_no_view": lose_none, "sign_p": round(p, 4),
                      "better": bool(win_main and lose_none and p <= P_MAX)}
    res = {"judges": sorted({j for j, _ in per}), "views": views, "verdict": verdict,
           "rule": "a (judge, view) counts only if both orders pick the same scene; better = wins the film view, loses "
                   f"no view, one-sided sign test p <= {P_MAX}"}
    (out / "verdict.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("film")
    p.add_argument("out")
    p.add_argument("--frame", type=int)
    s = sub.add_parser("score")
    s.add_argument("out")
    a = ap.parse_args()
    prepare(a) if a.cmd == "prepare" else score(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
