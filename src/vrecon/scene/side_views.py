"""Views of a known scene toward its four sides, and what stands on each side: the answer for the unseen-side check.

  blender -b --factory-startup --disable-autoexec SCENE.blend -P src/vrecon/scene/side_views.py -- OUT_DIR X Y [Z] [YAW]

From the eye (X, Y, Z = 1.5 m above the floor there) renders side_+x.png, side_+y.png, side_-x.png, side_-y.png
(wide lens, level; YAW deg turns the four sides, e.g. a plan.json yaw_deg so they are the plan's sides), and writes things.json: per side, the objects whose middle lies in that quarter (within 45 deg of
the side's direction, within 15 m), with their size in m. docs/PHASE3_UNSEEN.md: some views are shown to whoever
guesses, the others and things.json are the answer.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
out = Path(argv[0]).resolve()  # Blender renders a relative path from the drive root
out.mkdir(parents=True, exist_ok=True)
x, y = float(argv[1]), float(argv[2])
sc = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()
hit, at, *_ = sc.ray_cast(dg, Vector((x, y, 50)), Vector((0, 0, -1)), distance=200)
yaw0 = float(argv[4]) if len(argv) > 4 else 0.0
z = float(argv[3]) if len(argv) > 3 and argv[3] != "-" else (at.z if hit else 0.0) + 1.5
eye = Vector((x, y, z))
cam = bpy.data.objects.new("side_cam", bpy.data.cameras.new("side_cam"))
sc.collection.objects.link(cam)
sc.camera = cam
for m in sc.timeline_markers:  # markers that switch to the film's cameras would override ours
    m.camera = None
cam.data.lens, cam.data.sensor_width = 16, 36
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 720, 100
sc.render.image_settings.file_format = "PNG"
if sc.render.engine != "BLENDER_EEVEE_NEXT":
    sc.render.engine = "BLENDER_EEVEE_NEXT"
sc.eevee.taa_render_samples = min(sc.eevee.taa_render_samples, 32)
SIDES = {"+x": 0, "+y": 90, "-x": 180, "-y": 270}
for name, a in SIDES.items():
    d = Vector((math.cos(math.radians(a + yaw0)), math.sin(math.radians(a + yaw0)), 0))
    cam.matrix_world = Matrix.Translation(eye) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4()
    sc.render.filepath = str(out / f"side_{name}.png")
    bpy.ops.render.render(write_still=True)
things = {k: [] for k in SIDES}
for o in sc.objects:
    if o.type != "MESH" or o.hide_render:
        continue
    W = np.array([o.matrix_world @ Vector(c) for c in o.bound_box])
    mid, size = W.mean(0), W.max(0) - W.min(0)
    v = mid[:2] - np.array([x, y])
    dist = float(np.linalg.norm(v))
    if dist > 15 or dist < 0.3 or size.max() > 20:
        continue
    a = (math.degrees(math.atan2(v[1], v[0])) - yaw0) % 360
    side = min(SIDES, key=lambda k: abs((a - SIDES[k] + 180) % 360 - 180))
    things[side].append({"name": o.name, "size_m": np.round(size, 2).tolist(), "dist_m": round(dist, 1), "height_m": round(float(mid[2] - z + 1.5), 2)})
for k in things:
    things[k].sort(key=lambda t: t["dist_m"])
(out / "things.json").write_text(json.dumps({"eye": [x, y, z], "sides": things}, indent=1), encoding="utf-8")
print("views and things:", out)
