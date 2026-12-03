"""Build a stage (scripts/stage_prep.py + a set script) and put its renders beside the film.

  python scripts/stage_sheet.py STAGE.npz SET.py OUT.blend VIDEO_PREFIX SHEET.jpg cut:frame[:turn[:dolly]] ...

Each row: film frame | render from the film's camera | render orbited by `turn` degrees about the person (when given)."""
import os
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vrecon.control.core import read_video_rgb  # noqa: E402

BL = os.environ.get("VRECON_BLENDER", r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe")


def main() -> int:
    stage, sets, blend, vp, sheet, *views = sys.argv[1:]
    tmp = Path(blend).resolve().parent / "stills"
    tmp.mkdir(parents=True, exist_ok=True)
    for f in tmp.glob("*.png"):
        f.unlink()
    want = []
    for v in views:
        p = v.split(":")
        want += [":".join(p[:2])] + ([v] if len(p) > 2 else [])
    want = list(dict.fromkeys(want))
    r = subprocess.run([BL, "-b", "--factory-startup", "-P", str(ROOT / "src/vrecon/scene/stage_blend.py"), "--",
                        str(Path(stage).resolve()), str(Path(sets).resolve()), str(Path(blend).resolve()), "--stills",
                        str(tmp), *want], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if "Traceback" in r.stdout + r.stderr or not any(tmp.glob("*.png")):
        print((r.stdout + r.stderr)[-2500:])
        return 1
    rd = lambda s: cv2.imdecode(np.fromfile(tmp / (s.replace(":", "_") + ".png"), np.uint8), 1)[:, :, ::-1]  # noqa: E731
    vids, rows = {}, []
    for v in views:
        p = v.split(":")
        c, t = int(p[0]), int(p[1])
        if c not in vids:
            vids[c] = read_video_rgb(f"{vp}{c:02d}.mp4")
        own = rd(f"{c}:{t}")
        row = [cv2.resize(vids[c][t], own.shape[1::-1], interpolation=cv2.INTER_AREA), own]
        row.append(rd(v) if len(p) > 2 else np.zeros_like(own))
        rows.append(np.concatenate(row, 1))
    cv2.imencode(".jpg", np.concatenate(rows)[:, :, ::-1], [1, 90])[1].tofile(sheet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
