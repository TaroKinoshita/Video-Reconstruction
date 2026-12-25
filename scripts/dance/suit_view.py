"""suit_view.py CLOTH.npz OUT-tag FRAME ... [--side DEG]: the man close up through the film's camera (.venv python); suit_view.sh puts the film's crop beside it"""
import argparse, os, bpy, numpy as np
from mathutils import Matrix
p = argparse.ArgumentParser(); p.add_argument("cloth"); p.add_argument("frames", nargs="+", type=int); p.add_argument("--side", type=float, default=0); a = p.parse_args()
P = np.load("runs/dance/people2.npz" if os.path.exists("runs/dance/people2.npz") else "runs/dance/people.npz"); U = np.load("runs/dance/" + a.cloth); W, H = P["size"]; M = {}
for n in P.files:
    if n.startswith("man") and n.endswith("_f"): M[n[:-2]] = (P[n[:-2] + "_v"], P[n])
for n in ("jacket", "trousers", "lapels", "coatcollar", "front", "flaps", "pocketsquare"): M.pop("man_0_" + n, None)
for n in U.files:
    if n.endswith("_f"): M[n[:-2]] = (U[n[:-2] + "_v"], U[n])
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; r = s.render; r.engine = "BLENDER_WORKBENCH"; r.resolution_x, r.resolution_y = int(W), int(H); h = s.display.shading; h.color_type = "OBJECT"; h.show_cavity = True; h.cavity_type = "WORLD"; h.show_shadows = True; h.light = "STUDIO"; s.view_settings.view_transform = "Standard"; r.image_settings.file_format = "JPEG"
cd = bpy.data.cameras.new("c"); cd.lens, cd.sensor_width = float(P["lens"]), float(P["sensor"]); cam = bpy.data.objects.new("c", cd); s.collection.objects.link(cam); s.camera = cam; O = []
for n, (v, f) in M.items():
    k = n[6:]; m = bpy.data.meshes.new(n); m.from_pydata(v[0].tolist(), [], f.tolist()); m.polygons.foreach_set("use_smooth", [True] * len(f)); o = bpy.data.objects.new(n, m); o.color = {"body": (.80, .72, .64, 1), "top": (.9, .9, .9, 1), "collar": (.92, .92, .92, 1), "pocketsquare": (.95, .95, .95, 1), "tie": (.10, .06, .08, 1), "buttons": (.06, .05, .05, 1), "shoes": (.25, .08, .06, 1)}.get(k, (.42, .36, .39, 1)); s.collection.objects.link(o); O.append((o, v))
B = P["man_0_body_v"]; box = []; from bpy_extras.object_utils import world_to_camera_view as wc; from mathutils import Vector
for i, f in enumerate(a.frames):
    for o, v in O: o.data.vertices.foreach_set("co", v[f - 1].astype(np.float32).ravel()); o.data.update()
    m = Matrix(P["cam"][f - 1].tolist()); c = Matrix.Translation(B[f - 1].mean(0).tolist())
    if a.side: m = c @ Matrix.Rotation(np.radians(a.side), 4, "Z") @ c.inverted() @ m
    cam.matrix_world = m; bpy.context.view_layer.update(); x = wc(s, cam, Vector(B[f - 1].mean(0).tolist())).x; box.append(int(np.clip(x * W - 300, 0, W - 600))); r.filepath = os.path.abspath(f"runs/dance/pv_suit/v{i:03d}.jpg"); bpy.ops.render.render(write_still=True)
open("runs/dance/pv_suit/box.txt", "w").write(" ".join(map(str, box)))
