"""Phase 3 in one go for a built place (docs/PHASE3_UNSEEN.md): evidence -> guess -> build rules -> trim -> pictures.

  python scripts/unseen_run.py NAME      (after stage_plan.py and stage_check.py; the set is runs/auto/NAME/scene.blend)

Steps, each skipped when its output exists (never redone):
  1 unseen/brief.md, sheet.png          scripts/unseen_prep.py
  2 unseen/guess.json                   written by an LLM from brief.md (this script stops and says so when missing)
  3 unseen/build.json, build.md         scripts/unseen_plan.py (how much each side may hold, from how sure the guess is)
  4 unseen/scene_trimmed.blend          src/vrecon/scene/unseen_trim.py (only never-seen things are touched)
  5 unseen/views_full, views_trimmed, compare_unseen.png: from the middle of the place toward the two least seen sides
No image generation and no outside service.
"""
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
BLENDER = os.environ.get("VRECON_BLENDER", r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe")


def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=ROOT)
    if r.returncode:
        raise RuntimeError((r.stdout + r.stderr)[-2000:])
    return r.stdout


def main() -> int:
    name = sys.argv[1]
    o = ROOT / "runs/auto" / name
    u = o / "unseen"
    if not (u / "brief.md").exists():
        print(run(PY + ["scripts/unseen_prep.py", name]))
    if not (u / "guess.json").exists():
        print(f"step 2: write {u / 'guess.json'} following {u / 'brief.md'} (an LLM, from the film's frames), then run again")
        return 1
    if not (u / "build.json").exists():
        print(run(PY + ["scripts/unseen_plan.py", name]))
    if not (u / "scene_trimmed.blend").exists():
        print(run([BLENDER, "-b", o / "scene.blend", "-P", "src/vrecon/scene/unseen_trim.py", "--", o, u / "scene_trimmed.blend"]))
    plan = json.loads((o / "plan.json").read_text("utf-8"))
    S = plan.get("sides") or {}
    if not S:
        print("no sides in plan.json: pictures skipped")
        return 0
    cx = np.mean([v["at_m"] for k, v in S.items() if k[1] == "x"])
    cy = np.mean([v["at_m"] for k, v in S.items() if k[1] == "y"])
    t = math.radians(plan["yaw_deg"])
    wx = plan["origin"][0] + cx * math.cos(t) - cy * math.sin(t)
    wy = plan["origin"][1] + cx * math.sin(t) + cy * math.cos(t)
    for tag, blend in (("full", o / "scene.blend"), ("trimmed", u / "scene_trimmed.blend")):
        if not (u / f"views_{tag}" / "things.json").exists():
            run([BLENDER, "-b", blend, "-P", "src/vrecon/scene/side_views.py", "--", u / f"views_{tag}", wx, wy, 1.6, plan["yaw_deg"]])
    least = sorted(S, key=lambda k: S[k]["seen"])[:2]
    rows = []
    for tag in ("full", "trimmed"):
        ims = [cv2.resize(cv2.imdecode(np.fromfile(u / f"views_{tag}" / f"side_{k}.png", np.uint8), 1), (560, 315)) for k in least]
        r = np.concatenate(ims, 1)
        cv2.putText(r, f"{tag}: {' / '.join(least)}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)
        rows.append(r)
    cv2.imencode(".png", np.concatenate(rows))[1].tofile(u / "compare_unseen.png")
    print("pictures:", u / "compare_unseen.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
