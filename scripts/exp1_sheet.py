"""Experiment-1 check picture: film | own parts (no agent) | own parts + agent | agent from empty.

    python exp1_sheet.py WORK SHOT OUT.jpg [--exp exp1] [--frames N] [--rep r1]
Run dirs: WORK/SHOT/<exp>_system_<rep>, <exp>_empty_<rep>. The experiment id, repeat and revision are written on
every tile, so a sheet from one experiment cannot pass for another.
Renders through vrecon.agent.session.Session on copies of the run dirs (the originals stay untouched).
own parts (no agent) = the system run's first revision (the scene the agent started from).
"""
import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

REPO = Path(r"C:\Users\kinos\OneDrive\デスクトップ\MyProject\Video-Reconstruction")
sys.path.insert(0, str(REPO / "src"))
from vrecon.agent.session import Session  # noqa: E402

a = argparse.ArgumentParser()
a.add_argument("work"); a.add_argument("shot"); a.add_argument("out")
a.add_argument("--exp", default="exp1"); a.add_argument("--frames", type=int, default=3); a.add_argument("--rep", default="r1")
args = a.parse_args()
W = Path(args.work) / args.shot
tmp = Path(tempfile.mkdtemp())


def copy_run(src: Path, scene: Path, name: str) -> Session:
    d = tmp / name
    d.mkdir()
    for f in ("run.json", "spec.json", "structures.json", "issues.json"):
        if (src / f).exists():
            shutil.copy(src / f, d / f)
    shutil.copy(scene, d / "scene.json")
    return Session(d)


sysd, empd = W / f"{args.exp}_system_{args.rep}", W / f"{args.exp}_empty_{args.rep}"
if not sysd.is_dir():
    sys.exit(f"missing run dir {sysd}")
variants = [("own parts, no agent (rev 0000)", copy_run(sysd, sysd / "revisions" / "scene_0000.json", "noagent")),
            (f"own parts + agent ({args.exp} {args.rep})", copy_run(sysd, sysd / "scene.json", "system"))]
if empd.is_dir():  # the from-empty run exists only in experiments that had one
    variants.append((f"agent from empty = MAVE ({args.rep})", copy_run(empd, empd / "scene.json", "empty")))
n = len(variants[0][1].c["ev"]["cam_T"])
frames = np.linspace(0, n - 1, args.frames + 2)[1:-1].astype(int)
rows = []
for f in frames:
    tiles = []
    for i, (label, s) in enumerate(variants):
        img = cv2.imdecode(np.fromfile(s.render("source", int(f), width=960)["path"], np.uint8), 1)
        h, w2 = img.shape[0], img.shape[1] // 2
        if i == 0:
            film = img[:, :w2].copy()
            cv2.putText(film, f"{args.exp} {args.shot} film f{f}", (6, 22), 0, 0.6, (0, 255, 255), 2)
            tiles.append(film)
        t = img[:, w2:].copy()
        cv2.putText(t, label, (6, 22), 0, 0.6, (0, 255, 255), 2)
        tiles.append(t)
    rows.append(np.hstack(tiles))
sheet = np.vstack(rows)
Path(args.out).write_bytes(cv2.imencode(".jpg", sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes())
shutil.rmtree(tmp, ignore_errors=True)
print(args.out, sheet.shape)
