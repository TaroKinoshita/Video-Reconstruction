"""A test clip of several cuts from a known Blender scene, with the true cameras (src/vrecon/scene/synth_cuts.py), as one video.

  python scripts/synth_make.py SCENE.blend OUT_DIR [--cuts 4] [--frames 48] [--seed 1]

Writes OUT_DIR/clip.mp4 (24 fps, hard cuts) and OUT_DIR/truth.json. Then measure it like a film:
  python scripts/stage_measure.py OUT_DIR/clip.mp4 WORK_DIR TAG
Scenes from outside the project are opened with --factory-startup --disable-autoexec (their scripts never run).
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vrecon.control.core import encode_mp4  # noqa: E402

BLENDER = os.environ.get("VRECON_BLENDER", r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("scene")
    ap.add_argument("out", type=Path)
    ap.add_argument("--cuts", default="4")
    ap.add_argument("--frames", default="48")
    ap.add_argument("--seed", default="1")
    ap.add_argument("--eevee", default="0", help="1: render with Eevee even if the scene uses Cycles (fast)")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    if not (a.out / "truth.json").exists():
        r = subprocess.run([BLENDER, "-b", "--factory-startup", "--disable-autoexec", a.scene, "-P", str(ROOT / "src/vrecon/scene/synth_cuts.py"), "--",
                            str(a.out.resolve()), "--cuts", a.cuts, "--frames", a.frames, "--seed", a.seed, "--eevee", a.eevee],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        print("\n".join(x for x in r.stdout.splitlines() if x.startswith(("cut ", "no place"))))
        if not (a.out / "truth.json").exists():
            raise SystemExit((r.stdout + r.stderr)[-2000:])
    F = [cv2.imdecode(np.fromfile(f, np.uint8), 1)[:, :, ::-1] for d in sorted(a.out.glob("cut_*")) for f in sorted(d.glob("*.png"))]
    encode_mp4(np.stack(F), str(a.out / "clip.mp4"), fps=24.0)
    print("clip:", a.out / "clip.mp4", len(F), "frames")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
