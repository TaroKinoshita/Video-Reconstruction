"""look at the man's costume pieces alone, at two frames"""
import sys, bpy, numpy as np
from mathutils import Matrix
P = np.load("runs/dance/people.npz"); bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; r = s.render; r.engine = "BLENDER_WORKBENCH"; r.resolution_x, r.resolution_y = 520, 900; s.display.shading.show_cavity = True; s.display.shading.color_type = "OBJECT"; s.display.shading.show_object_outline = True; s.view_settings.view_transform = "Standard"
cd = bpy.data.cameras.new("c"); cd.type = "ORTHO"; cd.ortho_scale = 2.15; cam = bpy.data.objects.new("c", cd); s.collection.objects.link(cam); s.camera = cam; O = {}
for n, c in (("jacket", (.35, .36, .42, 1)), ("trousers", (.5, .5, .55, 1)), ("lapels", (.7, .4, .4, 1)), ("front", (.4, .7, .4, 1)), ("body", (.8, .7, .6, 1)), ("coatcollar", (.8, .8, .3, 1)), ("flaps", (.3, .6, .8, 1))):
    F = P[f"man_0_{n}_f"]; m = bpy.data.meshes.new(n); m.from_pydata(P[f"man_0_{n}_v"][0].tolist(), [], F.tolist()); o = bpy.data.objects.new(n, m); o.color = c; s.collection.objects.link(o); O[n] = o
i = 0
for f in (241, 97):
    for ang in (0, 90, 180):
        for n, o in O.items(): o.data.vertices.foreach_set("co", P[f"man_0_{n}_v"][f - 1].ravel()); o.data.update()
        V = P["man_0_body_v"][f - 1]; K = np.linalg.norm(V[:, :2] - V[:, :2].mean(0), axis=1); c = V.mean(0); c[2] = 1.0; j = P["man_0_tie_v"][f - 1].mean(0) - c; yaw = np.arctan2(j[1], j[0]) + np.pi / 2
        M = Matrix.Translation(c.tolist()) @ Matrix.Rotation(yaw + np.radians(ang), 4, "Z") @ Matrix.Translation((0, -4, 0)) @ Matrix.Rotation(np.pi / 2, 4, "X"); cam.matrix_world = M; r.filepath = f"//"; r.image_settings.file_format = "JPEG"; r.filepath = __import__("os").path.abspath(f"runs/dance/pv/part{i}.jpg"); bpy.ops.render.render(write_still=True); i += 1
for n in ("jacket", "trousers"):
    F = P[f"man_0_{n}_f"]; E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, k = np.unique(E, axis=0, return_counts=True); V = P[f"man_0_{n}_v"][240]; L = np.linalg.norm(V[u[:, 0]] - V[u[:, 1]], axis=1); B = np.unique(u[k == 1]); print("PART", n, len(V), "border", len(B), "nonmanifold", (k > 2).sum(), "edge mm", np.round(np.percentile(L, [1, 50, 99]) * 1000, 1), "border z", np.round(np.percentile(V[B, 2], [0, 25, 50, 75, 100]), 2))
