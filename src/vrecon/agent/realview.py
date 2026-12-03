"""The run's current scene as the real .blend: the build command, and a still of it from the shot's camera.
(render.py only draws the backdrop as sparse dots, which looks much emptier than the scene is: PLAN_v1_1 12.23.)"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np

SCENE = Path(__file__).resolve().parents[1] / "scene"
BLENDER = os.environ.get("VRECON_BLENDER", r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe")


def write_spec(scene: dict, evidence: str, out: Path) -> None:
    ev = np.load(evidence)
    out.write_text(json.dumps({**scene, "up_R": ev["up_R"].tolist() if "up_R" in ev.files else None}),
                   encoding="utf-8")


def build_args(run: dict, prep: str, out: Path, size, fps: float, spec: Path) -> list[str]:
    return [str(Path(prep).resolve()), str(Path(out).resolve()), "--size", str(size[0]), str(size[1]),
            "--fps", str(fps), "--people-anim", run["people"], "--parts", run["parts"], "--spec", str(spec)]


def still(run: dict, scene: dict, frame: int, width: int, size) -> np.ndarray:
    """RGB picture of the scene built now; raises with Blender's last lines when it fails."""
    with tempfile.TemporaryDirectory(prefix="vrecon_still_") as t:
        t = Path(t)
        write_spec(scene, run["evidence"], t / "spec.json")
        cmd = [BLENDER, "-b", "--factory-startup", "-P", str(SCENE / "mave_blend.py"),
               "-P", str(SCENE / "shot_still.py"), "--"]
        cmd += build_args(run, run["prep"], t / "s.blend", size, run.get("fps") or 24.0, t / "spec.json")
        cmd += ["--still", str(t / "s.png"), str(frame), str(width)]
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
        if not (t / "s.png").exists():
            raise RuntimeError("Blender made no picture: " + (p.stdout + p.stderr)[-600:])
        return cv2.imdecode(np.fromfile(t / "s.png", np.uint8), cv2.IMREAD_COLOR)[:, :, ::-1]
