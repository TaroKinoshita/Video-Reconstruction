"""Add a far sky dome to a saved MAVEBench scene so that no pixel is left without a surface (run inside Blender):

    blender -b IN.blend -P src/vrecon/scene/add_dome.py -- OUT.blend [--factor 3]

The dome is an inward-facing UV sphere centred on the mean camera position, radius = factor x the largest distance
from that centre to any scene vertex (so it lies behind everything), grey, in its own "Sky" collection. The
evaluator counts every pixel; open sky in an agent's scene otherwise has no depth at all.
"""
import sys

import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
out = argv[0]
factor = float(argv[argv.index("--factor") + 1]) if "--factor" in argv else 3.0
sc = bpy.context.scene
cam = sc.camera
pos = []
for f in range(sc.frame_start, sc.frame_end + 1, max(1, (sc.frame_end - sc.frame_start) // 20)):
    sc.frame_set(f)
    pos.append(np.array(cam.matrix_world.translation))
C = np.mean(pos, 0)
far = 1.0
for ob in sc.objects:
    if ob.type == "MESH":
        for corner in ob.bound_box:
            far = max(far, float(np.linalg.norm(np.array(ob.matrix_world @ Vector(corner)) - C)))
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=factor * far, location=tuple(C))
dome = bpy.context.active_object
dome.name = "SkyDome"
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.flip_normals()
bpy.ops.object.mode_set(mode="OBJECT")
mat = bpy.data.materials.new("SkyDome")
mat.diffuse_color = (0.6, 0.65, 0.7, 1.0)
dome.data.materials.append(mat)
col = bpy.data.collections.new("Sky")
sc.collection.children.link(col)
for c in list(dome.users_collection):
    c.objects.unlink(dome)
col.objects.link(dome)
bpy.ops.wm.save_as_mainfile(filepath=out)
