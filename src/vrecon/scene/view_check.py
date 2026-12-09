"""Check a built scene from four sides: what a builder misses when it only looks through the film camera.

  blender -b --factory-startup SCENE.blend -P src/vrecon/scene/view_check.py -- OUTDIR [CAMERA|-] [SAMPLES]

Writes to OUTDIR:
  view_main.png, view_side.png, view_back.png, view_top.png   quick renders (480x360, few samples, GPU if any)
  view_check.json  machine findings, each with fix_words, plus the yes/no questions to answer by looking
Machine findings (no render needed):
  open        directions from inside the room (from the main camera and the room centre) where a ray meets nothing:
              the room is not closed there ("open up", "open back", ...)
  intersect   two objects that pass deeply into each other (a vertex sample of the smaller lies inside the larger
              closed mesh, 20% or more): books in books, a chair leg through the rug is fine below 20%
  hidden_from_main  share of objects that the main camera never sees (big ones are fine; reported for the builder)
The four views are placed around the room's bounding box from the main camera's side, right, back and above, inside
the room, so walls do not block them. Read the PNGs and answer the questions in view_check.json; every "no" is a
fault to fix (search with its fix words).
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
out = Path(argv[0]).resolve(); out.mkdir(parents=True, exist_ok=True)
sc = bpy.context.scene
cams = [o for o in sc.objects if o.type == "CAMERA"]
cam = bpy.data.objects[argv[1]] if len(argv) > 1 and argv[1] not in ("", "-") else (
    sc.camera or next((o for o in cams if "main" in o.name.lower()), None) or cams[0])
samples = int(argv[2]) if len(argv) > 2 else 16
dg = bpy.context.evaluated_depsgraph_get()
meshes = [o for o in sc.objects if o.type == "MESH" and not o.hide_render]
find = []

# room box: the largest meshes (walls, floor, ceiling) bound the room
W = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo = Vector(map(min, *W)); hi = Vector(map(max, *W))
shell = sorted(meshes, key=lambda o: -max(o.dimensions))[:6]
S = [o.matrix_world @ Vector(c) for o in shell for c in o.bound_box]
rlo = Vector(map(min, *S)); rhi = Vector(map(max, *S))
centre = (rlo + rhi) / 2
eye = cam.matrix_world.translation.copy()

# open: rays from inside in 6 directions plus 8 diagonals
dirs = {"up": (0, 0, 1), "down": (0, 0, -1)}
fwd = cam.matrix_world.to_3x3() @ Vector((0, 0, -1)); fwd.z = 0; fwd.normalize()
right = Vector((fwd.y, -fwd.x, 0))
for n, v in (("front (behind the scene)", fwd), ("back (behind the camera)", -fwd), ("right", right), ("left", -right)):
    dirs[n] = tuple(v)
open_dirs = []
# second start: halfway to what the camera looks at (inside the room even when a backdrop outside widens the box)
fw3 = cam.matrix_world.to_3x3() @ Vector((0, 0, -1))
hit, loc, *_ = sc.ray_cast(dg, eye, fw3.normalized(), distance=1000)
mid = (eye + loc) / 2 if hit else eye + fw3.normalized()
for start_name, start in (("camera", eye), ("middle of the view", mid)):
    for n, d in dirs.items():
        hits = 0
        for k in range(9):  # a small fan around the direction
            a = (k - 4) * math.radians(6)
            dv = Vector(d)
            if abs(dv.z) < .5:
                dv = Vector((dv.x * math.cos(a) - dv.y * math.sin(a), dv.x * math.sin(a) + dv.y * math.cos(a), math.sin((k % 3 - 1) * .3)))
            else:
                dv = Vector((math.sin(a) * .4, math.cos(a) * .4, dv.z)).normalized()
            hit, *_ = sc.ray_cast(dg, start, dv.normalized(), distance=1000)
            hits += hit
        if hits < 9:
            open_dirs.append(f"{n} from the {start_name} ({9 - hits}/9 rays escape)")
for d in open_dirs:
    find.append({"kind": "open", "what": d, "fix_words": "closed room wall ceiling missing back wall"})

# intersect: sample points of the smaller object that are inside the larger closed mesh
_t = {}


def tree(o):
    if o.name not in _t:
        e = o.evaluated_get(dg); me = e.to_mesh()
        vs = [o.matrix_world @ v.co for v in me.vertices]
        _t[o.name] = (BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in me.polygons]), vs[::max(1, len(vs) // 200)])
        e.to_mesh_clear()
    return _t[o.name]


def inside(t, p):
    hits, q = 0, p.copy()
    for _ in range(20):
        loc, nrm, i, dist = t.ray_cast(q, Vector((0.0123, 0.0217, 1)))
        if loc is None:
            break
        hits += 1; q = loc + Vector((0, 0, 1e-4))
    return hits % 2 == 1


box = {}
for o in meshes:
    V = [o.matrix_world @ Vector(c) for c in o.bound_box]
    box[o.name] = (Vector(map(min, *V)), Vector(map(max, *V)))
shell_names = {o.name for o in shell}
small = [o for o in meshes if o.name not in shell_names and len(o.data.polygons) > 0]
for i, a in enumerate(small):
    for b in small[i + 1:]:
        (la, ha), (lb, hb) = box[a.name], box[b.name]
        if any(la[k] > hb[k] or lb[k] > ha[k] for k in range(3)):
            continue
        if a.parent == b or b.parent == a:
            continue
        if a.name.split("_")[0].split(".")[0].lower() == b.name.split("_")[0].split(".")[0].lower() and "_" in a.name + b.name:
            continue  # parts of one assembly (Armchair_Arm / Armchair_Back) are joined on purpose
        va, vb = [max(1e-9, (h - l).x * (h - l).y * (h - l).z) for l, h in ((la, ha), (lb, hb))]
        s, g = (a, b) if va < vb else (b, a)
        ts, ps = tree(s); tg, _ = tree(g)
        if not ts.overlap(tg):
            continue
        ins = [p for p in ps if inside(tg, p)]
        share = len(ins) / max(1, len(ps))
        if share < .2:
            continue
        depth = sorted(tg.find_nearest(p)[3] for p in ins)[len(ins) // 2]  # median depth below the surface
        if depth < max(.015, .15 * min(s.dimensions)):
            continue  # a leg in a thin rug, a band set into a spine, a joint: built that way on purpose
        if share >= .2:
            find.append({"kind": "intersect", "what": f"{s.name} inside {g.name}",
                         "value": {"share": round(share, 2), "depth_m": round(depth, 3)},
                         "fix_words": "objects intersect overlap placement collision stack"})

# seen from the main camera (a coarse ray grid)
seen = set()
frame = [cam.matrix_world @ v for v in cam.data.view_frame(scene=sc)]
for j in range(27):
    for i in range(48):
        p = frame[3].lerp(frame[0], (i + .5) / 48).lerp(frame[2].lerp(frame[1], (i + .5) / 48), (j + .5) / 27)
        hit, loc, nrm, idx, ob, _ = sc.ray_cast(dg, eye, (p - eye).normalized(), distance=1000)
        if hit:
            seen.add(ob.original.name)
unseen = [o.name for o in meshes if o.name not in seen]

# four quick views from inside the room
sc.render.engine = "CYCLES"; sc.cycles.samples = samples
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.get_devices()
    for t in ("OPTIX", "CUDA"):
        if any(d.type == t for d in prefs.devices):
            prefs.compute_device_type = t
            for d in prefs.devices:
                d.use = True
            sc.cycles.device = "GPU"
            break
except Exception:
    pass
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 480, 360, 100
sc.render.image_settings.file_format = "PNG"
# the room as seen from inside: first hits of rays from the camera (a backdrop outside the window does not count)
P = [eye.copy()]
for k in range(24):
    a = k * math.pi / 12
    for z in (-.25, 0, .25):
        hit, loc, *_ = sc.ray_cast(dg, eye, Vector((math.cos(a), math.sin(a), z)).normalized(), distance=50)
        if hit:
            P.append(loc)
for z in (1, -1):
    hit, loc, *_ = sc.ray_cast(dg, eye, Vector((0, 0, z)), distance=50)
    if hit:
        P.append(loc)
rlo = Vector(map(min, *P)); rhi = Vector(map(max, *P))
inset = (rhi - rlo) * .08
r_lo, r_hi = rlo + inset, rhi - inset
target = Vector((mid.x, mid.y, rlo.z + (rhi.z - rlo.z) * .35))  # where the film camera looks
look = (target - eye); look.z = 0; look.normalize()
side = Vector((look.y, -look.x, 0))


def clamp(p):
    return Vector((min(max(p.x, r_lo.x), r_hi.x), min(max(p.y, r_lo.y), r_hi.y), min(max(p.z, r_lo.z), r_hi.z)))


h = rlo.z + (rhi.z - rlo.z) * .55
views = {"main": None,
         "side": clamp(Vector((target.x + side.x * 9, target.y + side.y * 9, h))),
         "back": clamp(Vector((target.x - look.x * .8, target.y - look.y * .8, h))),  # stands at the set, looks back
         "top": clamp(Vector((target.x - look.x * .5, target.y - look.y * .5, rhi.z)))}
qc = bpy.data.objects.new("_ViewCheckCam", bpy.data.cameras.new("_ViewCheckCam")); sc.collection.objects.link(qc)
qc.data.lens = 16
bound = [(m, m.camera) for m in sc.timeline_markers if m.camera]  # camera markers would switch back to the film camera at render
for m, _ in bound:
    m.camera = None
for n, pos in views.items():
    if pos is None:
        sc.camera = cam
    else:
        qc.location = pos
        aim = (eye - target) * 2 + eye if n == "back" else target  # back: what is behind the film camera
        aim = Vector((aim.x, aim.y, pos.z - .3)) if n == "back" else aim
        qc.rotation_euler = (aim - pos).to_track_quat("-Z", "Y").to_euler()
        sc.camera = qc
    sc.render.filepath = str(out / f"view_{n}.png")
    bpy.ops.render.render(write_still=True)
bpy.data.objects.remove(qc)
for m, c in bound:
    m.camera = c
sc.camera = cam

questions = [
    "side/back/top: is the room closed (walls, floor, ceiling) with no holes or missing walls?",
    "side/back: do the backs and sides of furniture and props exist (not open shells or single planes)?",
    "all views: does every object stand on, hang on or rest against something (nothing floating, nothing sunk)?",
    "all views: are objects free of passing through each other (books, cushions, legs, cables)?",
    "side/back: does the room still read as the same place (style, materials, light) as the main view?",
    "top: are sizes and spacing plausible (chair to table, path to the door, nothing absurdly large or small)?",
    "all views: are there no stray objects far outside the room or under the floor?",
]
res = {"camera": cam.name, "views": [f"view_{n}.png" for n in views], "findings": find,
       "unseen_from_main": unseen[:40], "unseen_share": round(len(unseen) / max(1, len(meshes)), 2),
       "questions": questions}
(out / "view_check.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
print(f"view check: {len(find)} findings -> {out}")
for f in find:
    print(" ", f["kind"], f["what"], f.get("value", ""))
