"""How somebody else built a Blender scene: parts, detail against size in the picture, lights, materials. Reads only, saves nothing.

  blender -b --factory-startup --disable-autoexec FILE.blend -P scripts/blend_report.py
"""
from collections import Counter

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sc = bpy.context.scene
objects = list(sc.objects)
meshes = [o for o in objects if o.type == "MESH" and not o.hide_render]
print("## version", bpy.data.version[:], "engine", sc.render.engine, "scenes", [s.name for s in bpy.data.scenes])
print("types", dict(Counter(o.type for o in objects)))


def tree(c, depth=0):
    if len(c.all_objects) and depth < 4:
        print("  " * depth + c.name, len(c.all_objects))
        for k in c.children:
            tree(k, depth + 1)


tree(sc.collection)
polys = np.array([len(o.data.polygons) for o in meshes] or [0])
print("meshes", len(meshes), "polygons", polys.sum(), "10/50/90/99 %", np.percentile(polys, [10, 50, 90, 99]).astype(int),
      "sharing a mesh", sum(o.data.users > 1 for o in meshes), "collection instances", sum(o.instance_type == "COLLECTION" for o in objects))
print("modifiers", Counter(m.type for o in meshes for m in o.modifiers).most_common(14))
mats = [m for m in bpy.data.materials if m.node_tree]
print("materials", len(mats), "with a picture", sum(any(n.type == "TEX_IMAGE" for n in m.node_tree.nodes) for m in mats))
print("view", sc.view_settings.view_transform, sc.view_settings.look, round(sc.view_settings.exposure, 2))
for o in objects:
    if o.type == "LIGHT" and not o.hide_render:
        size = getattr(o.data, "size", getattr(o.data, "shadow_soft_size", 0))
        print("light", o.name, o.data.type, round(o.data.energy, 1), [round(x, 2) for x in o.data.color], "size", round(size, 2),
              "at", [round(x, 1) for x in o.matrix_world.translation])
cam = sc.camera
if cam:
    print("camera lens", round(cam.data.lens, 1), "at", [round(x, 2) for x in cam.matrix_world.translation], "blur", cam.data.dof.use_dof)
    rows, unseen = [], 0
    for o in meshes:
        q = [world_to_camera_view(sc, cam, o.matrix_world @ Vector(c)) for c in o.bound_box]
        q = [p for p in q if p.z > 0]
        w = min(1, max(p.x for p in q)) - max(0, min(p.x for p in q)) if q else 0
        h = min(1, max(p.y for p in q)) - max(0, min(p.y for p in q)) if q else 0
        if w <= 0 or h <= 0:
            unseen += 1
        else:
            rows.append((w * h, len(o.data.polygons)))
    print("in the picture", len(rows), "outside it", unseen)
    r = np.array(rows or [(0, 0)])
    for lo, hi in ((0, 0.001), (0.001, 0.01), (0.01, 0.1), (0.1, 2)):
        on = (r[:, 0] > lo) & (r[:, 0] <= hi)
        if on.any():
            print(f"  share of picture {lo}-{hi}: {on.sum()} objects, polygons median {int(np.median(r[on, 1]))}, 90 % {int(np.percentile(r[on, 1], 90))}")
print("biggest", [(o.name, len(o.data.polygons)) for o in sorted(meshes, key=lambda o: -len(o.data.polygons))[:8]])
