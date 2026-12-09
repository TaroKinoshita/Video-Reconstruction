"""Which object every pixel of the film camera sees, and the render, for chosen frames (input of scripts/color_check.py).

  blender -b --factory-startup scene.blend -P color_hits.py -- OUT_DIR FRAMES(comma, film index from 0) [W=320] [SAMPLES=32]

Writes OUT_DIR/hits.npz (hit [T,H,W] object index, -1 = nothing; names; frames) and OUT_DIR/render_<film frame>.png (W wide).
Film frame f is scene frame frame_start + f.
"""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
out = Path(a[0]).resolve(); out.mkdir(parents=True, exist_ok=True)
frames = [int(x) for x in a[1].split(",")]
W = int(a[2]) if len(a) > 2 else 320
samples = int(a[3]) if len(a) > 3 else 32
sc = bpy.context.scene
cam = sc.camera
H = round(W * sc.render.resolution_y / sc.render.resolution_x)
sc.render.engine = "CYCLES"; sc.cycles.samples = samples
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W * 2, H * 2, 100
names = [o.name for o in sc.objects if o.type == "MESH"]
idx = {n: i for i, n in enumerate(names)}
hits = np.full((len(frames), H, W), -1, np.int32)
for t, f in enumerate(frames):
    sc.frame_set(sc.frame_start + f)
    dg = bpy.context.evaluated_depsgraph_get()
    mw = cam.matrix_world
    fr = [mw @ v for v in cam.data.view_frame(scene=sc)]  # top-right, bottom-right, bottom-left, top-left
    o = mw.translation
    for y in range(H):
        for x in range(W):
            u, v = (x + .5) / W, (y + .5) / H
            top = fr[3].lerp(fr[0], u); bot = fr[2].lerp(fr[1], u)
            p = top.lerp(bot, v)
            ok, _, _, _, ob, _ = sc.ray_cast(dg, o, (p - o).normalized())
            if ok and ob.name in idx:
                hits[t, y, x] = idx[ob.name]
    sc.render.filepath = str(out / f"render_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
np.savez_compressed(out / "hits.npz", hit=hits, names=np.array(names), frames=np.array(frames))
print("HITS_DONE", out)
