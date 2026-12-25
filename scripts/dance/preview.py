"""Quick look (Workbench) of the mannequins and the cloth next to the film.
.venv/Scripts/python.exe scripts/dance/preview.py OUT.jpg FRAME [FRAME ...] [--cloth dress.npz suit.npz] [--tag FOLDER in runs/dance] [--side DEG] [--who man|woman]"""
import argparse, sys, subprocess
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix
p = argparse.ArgumentParser(); p.add_argument("out"); p.add_argument("frames", nargs="+", type=int); p.add_argument("--cloth", nargs="*", default=[]); p.add_argument("--tag", default="pv"); p.add_argument("--people", default=""); p.add_argument("--who", default=""); p.add_argument("--side", type=float, default=0); a = p.parse_args()
D = Path("runs/dance"); P = np.load(D / (a.people or ("people2.npz" if (D / "people2.npz").exists() else "people.npz"))); CL = []; T = D / a.tag; T.mkdir(exist_ok=True); W, H = P["size"]
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; r = s.render; r.engine = "BLENDER_WORKBENCH"; r.resolution_x, r.resolution_y = 640, round(640 * H / W)
sh = s.display.shading; sh.light, sh.color_type, sh.show_cavity, sh.show_shadows = "STUDIO", "OBJECT", True, True; s.view_settings.view_transform = "Standard"; r.image_settings.file_format = "JPEG"
cd = bpy.data.cameras.new("c"); cd.lens, cd.sensor_width = float(P["lens"]), float(P["sensor"]); cam = bpy.data.objects.new("c", cd); s.collection.objects.link(cam); s.camera = cam; cam.rotation_mode = "QUATERNION"
def mesh(n, F, col):
    m = bpy.data.meshes.new(n); m.from_pydata(np.zeros((F.max() + 1, 3)).tolist(), [], F.tolist()); m.polygons.foreach_set("use_smooth", [True] * len(F)); o = bpy.data.objects.new(n, m); o.color = (*col, 1); s.collection.objects.link(o); return o
O = {}; g, d, k = (.62, .62, .64), (.22, .23, .26), (.80, .52, .60)
for n in P.files:
    if n.endswith("_f") and n.startswith(a.who) and not any(q in n for q in ("skirt", "petticoat", "front", "square", "pendant", "sashbow")): O[n[:-2]] = mesh(n, P[n], k if n.startswith("woman") and "body" not in n and "shoes" not in n else g if "body" in n else (.8, .8, .8) if "top" in n or "man_0_collar" in n else d)
for c in a.cloth:                    # costume files: NAME_v (frames, N, 3), NAME_f; a name that exists in people.npz is replaced, "hide" lists names to leave out
    U = np.load(D / c)
    for n in U.files:
        if n.endswith("_v"):
            q = n[:-2]; O.pop(q, None) and bpy.data.objects.remove(bpy.data.objects[q + "_f"]); CL.append((mesh(q, U[q + "_f"], (.93, .93, .93) if "petti" in q else k if q.startswith("woman") else d), U[n]))
        if n == "hide":
            for q in U[n]: O.pop(str(q), None) and bpy.data.objects.remove(bpy.data.objects[str(q) + "_f"])
for i, f in enumerate(a.frames):
    for n, o in O.items(): o.data.vertices.foreach_set("co", P[n + "_v"][f - 1].ravel()); o.data.update()
    for o, q in CL: o.data.vertices.foreach_set("co", q[f - 1].astype(np.float32).ravel()); o.data.update()
    M = Matrix(P["cam"][f - 1].tolist())
    if a.side: c = Matrix.Translation(P["man_0_body_v" if a.who == "man" else "woman_0_body_v"][f - 1].mean(0).tolist()); M = c @ Matrix.Rotation(np.radians(a.side), 4, "Z") @ c.inverted() @ M
    cam.location, cam.rotation_quaternion = M.to_translation(), M.to_quaternion(); r.filepath = str((T / f"{i:03d}.jpg").resolve()); bpy.ops.render.render(write_still=True)
    if not (D / f"film/{f:04d}.jpg").exists(): (D / "film").mkdir(exist_ok=True); subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(Path(__import__("os").environ["LOCALAPPDATA"]) / "vrecon/work/F062/F062_shot00.mp4"), "-vf", f"select=eq(n\\,{f - 1}),scale=640:-1", "-frames:v", "1", str(D / f"film/{f:04d}.jpg")])
print("PREVIEW done")
