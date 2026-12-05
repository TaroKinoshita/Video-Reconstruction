"""Pictures of a built scene coloured by LOD (from lod.json written by stage_check.py): to see at a glance whether care went where the film looks.

  blender -b SCENE.blend -P src/vrecon/scene/lod_view.py -- LOD.json OUT_PREFIX

Red = LOD 1 (seen large), orange = 2, yellow = 3, grey-blue = never seen, white = room shell. Film camera, and from above outside the room.
"""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

lod, out = json.loads(Path(sys.argv[-2]).read_text("utf-8")), sys.argv[-1]
sc = bpy.context.scene
SET = list(bpy.data.collections["Set"].all_objects)  # a list: iterating all_objects after a render crashes Blender 4.5
COL = {"1": (0.8, 0.05, 0.03), "2": (0.9, 0.4, 0.05), "3": (0.85, 0.8, 0.1), "U": (0.25, 0.35, 0.6)}
mats = {}
for k, c in list(COL.items()) + [("shell", (0.8, 0.8, 0.8))]:
    m = bpy.data.materials.new("lod_" + k)
    m.diffuse_color = (*c, 1)
    mats[k] = m


def top(o):
    while o.parent and o.parent.name != "SetRoot":
        o = o.parent
    return o


for o in SET:
    if o.type in ("MESH", "CURVE"):
        k = lod.get(top(o).name, ["shell"])[0]
        o.data.materials.clear() if o.type == "MESH" else None
        o.active_material = mats[k] if o.type == "MESH" else None
        if o.type == "MESH":
            o.data.materials.append(mats[k])
bpy.data.collections["People"].hide_render = True
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type, sh.show_shadows = "STUDIO", "MATERIAL", True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 960, 540, 100
sc.frame_set((sc.frame_start + sc.frame_end) // 2)
sc.render.filepath = out + "_film.png"
bpy.ops.render.render(write_still=True)
# from above: hide the ceiling-high things (anything whose bottom is above 2.4 m) so the inside shows
lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
for o in SET:
    if o.type == "MESH":
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo, hi = Vector(map(min, lo, w)), Vector(map(max, hi, w))
            if w.z > 2.4 and min((o.matrix_world @ Vector(b)).z for b in o.bound_box) > 2.4:
                o.hide_render = True
mid, size = (lo + hi) / 2, max(hi.x - lo.x, hi.y - lo.y)
cam = bpy.data.objects.new("top_view", bpy.data.cameras.new("top_view"))
sc.collection.objects.link(cam)
cam.data.type, cam.data.ortho_scale = "ORTHO", size * 1.05
cam.location, cam.rotation_euler = (mid.x, mid.y, hi.z + 5), (0, 0, 0)
cam.data.clip_end = hi.z - lo.z + 20
sc.camera = cam
for m in sc.timeline_markers:  # cuts switch cameras by markers: keep this one
    m.camera = None
sc.render.resolution_x = sc.render.resolution_y = 800
sc.render.filepath = out + "_top.png"
bpy.ops.render.render(write_still=True)
