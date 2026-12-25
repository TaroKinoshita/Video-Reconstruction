"""suit_look.py OUT.jpg: the cut suit on the neutral body from three sides (.venv python, Workbench)"""
import sys, os, bpy, numpy as np
from mathutils import Matrix
Z = np.load("runs/dance/suit_cut.npz"); bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; r = s.render; r.engine = "BLENDER_WORKBENCH"; r.resolution_x, r.resolution_y = 700, 900; h = s.display.shading; h.show_cavity = True; h.color_type = "OBJECT"; h.show_shadows = False; s.view_settings.view_transform = "Standard"; r.image_settings.file_format = "JPEG"
cd = bpy.data.cameras.new("c"); cd.type = "ORTHO"; cd.ortho_scale = 2.1; cam = bpy.data.objects.new("c", cd); s.collection.objects.link(cam); s.camera = cam
F = np.load("runs/dance/people.npz")["man_0_body_f"]
for n, V, T in [("body", Z["body"], F)] + [(q[:-2], Z[q], Z[q[:-2] + "_f"]) for q in Z.files if q.endswith("_v")]:
    m = bpy.data.meshes.new(n); m.from_pydata(V.tolist(), [], T.tolist()); m.polygons.foreach_set("use_smooth", [True] * len(T)); o = bpy.data.objects.new(n, m); o.color = {"body": (.8, .7, .62, 1), "lapels": (.42, .36, .40, 1), "buttons": (.05, .05, .05, 1), "pocketsquare": (.95, .95, .95, 1)}.get(n, (.36, .31, .35, 1)); s.collection.objects.link(o)
f = Z["axes"][1]; yaw = np.arctan2(f[1], f[0]) + np.pi / 2; c = Z["body"].mean(0); c[2] = 1
for i, a in enumerate((0, 90, 180)):
    cam.matrix_world = Matrix.Translation(c.tolist()) @ Matrix.Rotation(yaw + np.radians(a), 4, "Z") @ Matrix.Translation((0, -4, 0)) @ Matrix.Rotation(np.pi / 2, 4, "X"); r.filepath = os.path.abspath(f"runs/dance/pv_suit/look{i}.jpg"); bpy.ops.render.render(write_still=True)
