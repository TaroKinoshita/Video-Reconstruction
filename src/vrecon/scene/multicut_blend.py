"""Blender-side builder for the S3 multi-cut check (run inside Blender, not imported by vrecon):

    blender -b --factory-startup -P src/vrecon/scene/multicut_blend.py -- MESH.npz OUT_DIR

MESH.npz (scripts/multicut_scene.py): per cut c, verts_c [N,3] (OpenCV world), cols_c [N,3] (0..1), faces_c [F,3];
per camera j, cam_j_c2w [4,4], cam_j_K [3,3], cam_j_cut; size [w, h].
Builds one collection per cut ("Cut_c", vertex colours from the film) and one camera per entry, saves
OUT_DIR/multicut.blend and renders, for each camera, (a) every cut and (b) every cut except its own, with Workbench
(flat, attribute colour) to OUT_DIR/cam_j_all.png and cam_j_others.png.
"""
import sys

import bpy
import numpy as np
from mathutils import Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
d = np.load(argv[0])
out = argv[1]
w, h = (int(v) for v in d["size"])
cuts = sorted(int(k.split("_")[1]) for k in d.files if k.startswith("verts_"))
cams = sorted(int(k.split("_")[1]) for k in d.files if k.startswith("cam_") and k.endswith("_c2w"))
CV2BL = np.diag([1.0, -1.0, -1.0])  # OpenCV camera (x right, y down, z forward) -> Blender camera (-z forward, y up)
WORLD = np.array([[1.0, 0, 0], [0, 0, 1.0], [0, -1.0, 0]])  # OpenCV world (y down) -> Blender world (z up)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
colls = {}
for c in cuts:
    V = d[f"verts_{c}"].astype(np.float64) @ WORLD.T
    F = d[f"faces_{c}"].astype(np.int64)
    C = d[f"cols_{c}"].astype(np.float32)
    me = bpy.data.meshes.new(f"Cut_{c}")
    me.from_pydata(V.tolist(), [], F.tolist())
    attr = me.color_attributes.new("film", "FLOAT_COLOR", "POINT")
    attr.data.foreach_set("color", np.c_[C, np.ones(len(C), np.float32)].ravel())
    ob = bpy.data.objects.new(f"Cut_{c}", me)
    col = bpy.data.collections.new(f"Cut_{c}")
    sc.collection.children.link(col)
    col.objects.link(ob)
    colls[c] = col
people = {}  # frame -> collection with the person surface of that frame (shown only with its own camera)
pcol = bpy.data.collections.new("People")
sc.collection.children.link(pcol)
for k in d.files:
    if k.startswith("person_") and k.endswith("_verts"):
        j = int(k.split("_")[1])
        me = bpy.data.meshes.new(f"Person_{j}")
        me.from_pydata((d[k].astype(np.float64) @ WORLD.T).tolist(), [], d[f"person_{j}_faces"].astype(np.int64).tolist())
        C = d[f"person_{j}_cols"].astype(np.float32)
        attr = me.color_attributes.new("film", "FLOAT_COLOR", "POINT")
        attr.data.foreach_set("color", np.c_[C, np.ones(len(C), np.float32)].ravel())
        col = bpy.data.collections.new(f"Person_{j}")
        pcol.children.link(col)
        col.objects.link(bpy.data.objects.new(f"Person_{j}", me))
        people[j] = col
camobs = []
for j in cams:
    M = d[f"cam_{j}_c2w"].astype(np.float64)
    K = d[f"cam_{j}_K"].astype(np.float64)
    cd = bpy.data.cameras.new(f"Cam_{j}")
    cd.sensor_fit = "HORIZONTAL"
    cd.sensor_width = 36.0
    cd.lens = K[0, 0] * 36.0 / w
    cd.shift_x = (w / 2 - K[0, 2]) / w
    cd.shift_y = (K[1, 2] - h / 2) / w
    cd.clip_start, cd.clip_end = 0.01, 1e4
    ob = bpy.data.objects.new(f"Cam_{j}_cut{int(d[f'cam_{j}_cut'])}", cd)
    R = WORLD @ M[:3, :3] @ CV2BL
    T = np.eye(4)
    T[:3, :3] = R
    T[:3, 3] = WORLD @ M[:3, 3]
    ob.matrix_world = Matrix(T.tolist())
    sc.collection.objects.link(ob)
    camobs.append((j, int(d[f"cam_{j}_cut"]), ob))
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "FLAT"
sc.display.shading.color_type = "VERTEX"
sc.render.resolution_x, sc.render.resolution_y = w, h
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/multicut.blend")
for j, c, ob in camobs:
    sc.camera = ob
    for tag, hide_own in (("all", False), ("others", True)):
        for cc, col in colls.items():
            col.hide_render = hide_own and cc == c
        for jj, col in people.items():  # the person of this frame only, and only in the render of every cut
            col.hide_render = hide_own or jj != j
        sc.render.filepath = f"{out}/cam_{j}_{tag}.png"
        bpy.ops.render.render(write_still=True)
