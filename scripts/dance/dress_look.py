"""Close look at the woman and her dress, same cut-out as dress_film.py. .venv python: dress_look.py FRAME... [--cloth dress.npz] [--side DEG] [--man]
writes runs/dance/pv_dress/look_SIDE_FRAME.jpg"""
import argparse, os, colorsys
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix
p = argparse.ArgumentParser(); p.add_argument("frames", nargs="+", type=int); p.add_argument("--cloth", default=""); p.add_argument("--side", type=float, default=0); p.add_argument("--man", action="store_true"); p.add_argument("--zoom", default=""); a = p.parse_args()
D = Path("runs/dance"); P = np.load(D / ("people2.npz" if (D / "people2.npz").exists() else "people.npz")); W, H = map(int, P["size"]); O = {}
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; r = s.render; r.engine = "BLENDER_WORKBENCH"; K = 1.5; r.resolution_x, r.resolution_y = int(W * K), int(H * K); r.use_border = r.use_crop_to_border = True
sh = s.display.shading; sh.light, sh.color_type, sh.show_cavity, sh.show_shadows, sh.cavity_type = "STUDIO", "VERTEX", True, True, "BOTH"; s.view_settings.view_transform = "Standard"; r.image_settings.file_format = "JPEG"
cd = bpy.data.cameras.new("c"); cd.lens, cd.sensor_width = float(P["lens"]), float(P["sensor"]); cam = bpy.data.objects.new("c", cd); s.collection.objects.link(cam); s.camera = cam; cam.rotation_mode = "QUATERNION"
def mesh(n, V, F, col, stripe=None):
    m = bpy.data.meshes.new(n); m.from_pydata(V[0].tolist(), [], F.tolist()); m.polygons.foreach_set("use_smooth", [True] * len(F)); o = bpy.data.objects.new(n, m); s.collection.objects.link(o)
    c = np.tile(np.array([*col, 1.0], np.float32), (len(V[0]), 1)); at = m.color_attributes.new("c", "FLOAT_COLOR", "POINT")
    if stripe is not None: k = np.exp(-(((stripe[:, 1] / .028) % 1 - .5) / .13) ** 2)[:, None]; c[:, :3] = c[:, :3] * (1 - k) + np.array([.30, .06, .16]) * k
    at.data.foreach_set("color", c.ravel()); O[n] = (o, V)
G, I, J = (.55, .55, .56), (.72, .30, .46), (.12, .03, .06); U = np.load(D / a.cloth) if a.cloth else {}; names = list(getattr(U, "files", [])); hide = set(map(str, U["hide"])) if "hide" in names else set()
for n in P.files:
    q = n[:-2]
    if n.endswith("_f") and (q.startswith("woman") or (a.man and "body" in q)) and q not in hide and q + "_v" not in names: mesh(q, P[q + "_v"], P[n], G if "body" in q else I if q.endswith(("top", "skirt")) else (.85, .85, .85) if "petti" in q else J)
for n in names:
    if n.endswith("_v"): q = n[:-2]; mesh(q, U[n], U[q + "_f"], (.85, .85, .85) if "petti" in q or "lace" in q else I if q.endswith(("top", "skirt", "ruffles", "pink")) else J, U[q + "_uv"] if q + "_uv" in names and q.endswith(("top", "skirt")) else None)
for f in a.frames:
    for o, V in O.values(): o.data.vertices.foreach_set("co", V[f - 1].astype(np.float32).ravel()); o.data.update()
    M = Matrix(P["cam"][f - 1].tolist()); B = P["woman_0_body_v"][f - 1]
    if a.side: c = Matrix.Translation(B.mean(0).tolist()); M = c @ Matrix.Rotation(np.radians(a.side), 4, "Z") @ c.inverted() @ M
    m = np.array(M.inverted()); x = B @ m[:3, :3].T + m[:3, 3]; k = P["lens"] / P["sensor"] * W; u = W / 2 - x[:, 0] / x[:, 2] * k; v = H / 2 + x[:, 1] / x[:, 2] * k; c = (u.min() + u.max()) / 2; t = v.min() - 10; hh = v.max() - v.min() + 30; ww = hh * .8; y0, y1 = t, t + hh
    if a.zoom == "top": y1 = t + hh * .5; ww = hh * .5
    cd.shift_x = cd.shift_y = 0; sx, sy = W / 2 - c, (y0 + y1) / 2 - H / 2; cd.shift_x, cd.shift_y = -sx / W, -sy / W; ox, oy = W / 2, H / 2
    if (y1 - y0) > H or ww > W: z = max((y1 - y0) / H, ww / W); cd.lens = float(P["lens"]) / z; cd.shift_x /= z; cd.shift_y /= z
    else: z = 1; cd.lens = float(P["lens"])
    r.border_min_x, r.border_max_x = (ox - ww / 2 / z) / W, (ox + ww / 2 / z) / W; r.border_min_y, r.border_max_y = (oy - (y1 - y0) / 2 / z) / H, (oy + (y1 - y0) / 2 / z) / H
    cam.location, cam.rotation_quaternion = M.to_translation(), M.to_quaternion(); r.filepath = os.path.abspath(D / "pv_dress" / f"look_{int(a.side)}{a.zoom}_{f}.jpg"); bpy.ops.render.render(write_still=True)
print("LOOK done")
