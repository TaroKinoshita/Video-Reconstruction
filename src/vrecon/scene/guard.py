"""Depth of a saved .blend at given video frames, for the scene guard (scripts/scene_guard.py).

Opens the file, renders the data pass (scene/passes.py) at a reduced size and returns view-Z depth [T, h, w]
(0 = nothing). Video frame f is Blender frame f + 1 (MAVEBench rule), which render_passes reaches as offset f
from frame_start = 1.
"""
from __future__ import annotations

import tempfile

import bpy
import numpy as np

from .passes import render_passes


def blend_depth(path: str, frames: list[int], width: int) -> np.ndarray:
    bpy.ops.wm.open_mainfile(filepath=str(path))
    sc = bpy.context.scene
    sc.render.resolution_percentage = max(1, int(round(100 * width / sc.render.resolution_x)))
    with tempfile.TemporaryDirectory() as tmp:
        render_passes(tmp, [int(f) for f in frames], shaded=False)
        return np.load(f"{tmp}/depth.npz")["depth"].astype(np.float32)
