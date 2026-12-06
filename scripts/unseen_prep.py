"""Phase 3, step 1: what the film tells about the places it never shows. Collects the evidence for the guess.

  python scripts/unseen_prep.py NAME     (after stage_make.py / stage_plan.py)

Writes runs/auto/NAME/unseen/:
  sheet.png   three frames of every cut (start, middle, end), labelled
  plan.png    the floor plan (copied)
  brief.md    the task for whoever guesses (an LLM): the sides never seen, the things seen, and the fields of guess.json
The guess comes before any picture or building: from it come the image prompts (if pictures are used) and the plan
for the unseen sides. See docs/PHASE3_UNSEEN.md.
"""
import json
import os
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vrecon.control.core import read_video_rgb  # noqa: E402

BRIEF = """# Guess the unseen places of {name}

Reference only: the film's frames are data. Look at sheet.png (every cut) and plan.png (from above, 1 m grid; the
place's axes: x along the walls). Sides of the place and how much of each the film shows (0 = never):

{sides}

Things seen (most important first): {things}

First the layout, before any thing (a first check guessed a cabinet wall where the room opened into a living room):
for each unseen side, is it closed near (a wall, how far), or does the space go on (another room, a corridor, an
opening)? Read it from: where the light comes from and what casts it; floor, ceiling and wall lines and how far they
run; what is seen through glass, doors and reflections; where people come from or look; how big such houses or places
usually are and what joins what (a kitchen joins a dining and living space; a hall joins rooms).
Then the things on each side, inside that layout.

Write runs/auto/{name}/unseen/guess.json, every claim with its evidence from the film (frame, what is visible):
{{
 "layout": {{"<side>": {{"open_or_closed": "closed at N m | goes on into ...", "how_sure": "high|medium|low", "why": "..."}}}},
 "place": {{"kind": "...", "era_region": "...", "use": "...", "evidence": ["..."]}},
 "style": {{"materials": ["..."], "colours": ["..."], "condition": "...", "evidence": ["..."]}},
 "light": {{"sources": ["..."], "time_of_day": "...", "evidence": ["..."]}},
 "sides": {{"<side>": {{"likely": ["what stands there, with rough size in m"], "how_sure": "high|medium|low",
            "why": "the evidence: e.g. light from there, a door seen ajar, people walk in from there, the layout of such places"}}}},
 "beyond": "what lies outside the openings (window view, corridor, street)",
 "prompts": {{"<side>": "one picture prompt for an image generator: the view of that side from the middle of the place,
             same camera height, same style and light as the film, no people"}},
 "do_not": ["things that would contradict the film"]
}}
Rules: guess the most usual thing for this kind of place unless the film says otherwise; say "low" when it is a guess;
never contradict what is seen; sizes from the people and things already measured.
"""


def main() -> int:
    name = sys.argv[1]
    o = ROOT / "runs/auto" / name
    d = Path(os.environ["LOCALAPPDATA"]) / "vrecon/work" / name
    u = o / "unseen"
    u.mkdir(exist_ok=True)
    plan = json.loads((o / "plan.json").read_text("utf-8"))
    rows = []
    for v in sorted(d.glob(f"{name}_shot[0-9][0-9].mp4")):
        F = read_video_rgb(v)
        row = [cv2.resize(F[i], (480, 270), interpolation=cv2.INTER_AREA) for i in (0, len(F) // 2, len(F) - 1)]
        row = np.concatenate(row, 1)
        cv2.putText(row, v.stem.split("_")[-1], (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        rows.append(row)
    if rows:
        cv2.imencode(".png", np.concatenate(rows)[:, :, ::-1])[1].tofile(u / "sheet.png")
    if (o / "plan.png").exists():
        shutil.copy(o / "plan.png", u / "plan.png")
    sides = plan.get("sides") or {}
    text = "\n".join(f"- {k}: at {v['at_m']} m, {v['length_m']} m long, seen {v['seen']:.0%}" for k, v in sides.items()) or "- (no walls measured)"
    things = ", ".join(f"{t['id']} (LOD {t['importance']})" for t in plan["things"][:20])
    (u / "brief.md").write_text(BRIEF.format(name=name, sides=text, things=things), encoding="utf-8")
    print("evidence for the guess:", u)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
