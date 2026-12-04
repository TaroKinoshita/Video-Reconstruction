"""Watch a finished scene frame by frame: what twitches, pops up or wobbles, when, and which object it is.

  python scripts/stage_watch.py TRACKS.npz [...]      (TRACKS from src/vrecon/scene/stage_tracks.py; exit 1 if anything)

  camera   the picture's motion changes its speed from one frame to the next, far more than around it
  twitch   a part leaves the line through its neighbouring frames, far more than around it
  wobble   something worn (hair, gloves) shakes against the body part it sits on
  loose    something worn or held leaves the person it was on
  pop      something appears or goes in the middle of a cut, in the picture and not behind anything
Everything in pixels of a 1280 wide picture.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vrecon.metrics.watch import watch  # noqa: E402

left = 0
for f in sys.argv[1:]:
    rows = watch(dict(np.load(f, allow_pickle=True)))
    left += len(rows)
    print(f"== {f}: {len(rows)}")
    for r in sorted(rows, key=lambda r: -r["px"])[:40]:
        print(f"  {r['kind']:7s} cut {r['cut']} frames {r['frames']}  {r['px']:.1f} px  {r['what']}")
sys.exit(left > 0)
