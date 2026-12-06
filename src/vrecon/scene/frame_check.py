"""Automatic check of a built frame: the faults a builder misses by eye, as a list to look up and fix.

  blender -b --factory-startup SCENE.blend -P src/vrecon/scene/frame_check.py -- OUT.json [CAMERA] [IMAGE.png]

No render. From the camera, a grid of rays (96 x 54) says which object covers how much of the frame. Then:
  floating   an object (not the room shell, not parented to a mesh) whose surface comes within 2 cm of no other
             object's surface (BVH of the evaluated meshes; boxes first to skip far pairs)
  plain      an object covering 3% or more of the frame whose material has no texture, image or noise node and a
             single base colour (reads as flat colour)
  shell      the room's largest objects (walls, floor) also count as plain when flat
With IMAGE (the render of that camera):
  burnt      share of pixels at or near white (any channel >= 0.98); over 2% is a fault
  dark       share of pixels nearly black (luminance < 0.02); over 35% is a fault
  flat       share of the frame in 32 px tiles with almost no variation (std < 0.008) and not dark; over 30% a fault
Writes OUT.json: {"camera", "coverage": {object: share}, "faults": [{"kind", "what", "value", "fix_words"}]}.
fix_words are search words for the knowledge look-up (scripts/knowledge/kq.py search ...).
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
out = Path(argv[0]).resolve()
sc = bpy.context.scene
cams = [o for o in sc.objects if o.type == "CAMERA"]
cam = bpy.data.objects[argv[1]] if len(argv) > 1 and argv[1] not in ("", "-") else (
    sc.camera or next((o for o in cams if "main" in o.name.lower()), None) or cams[0])
img_path = argv[2] if len(argv) > 2 else None
dg = bpy.context.evaluated_depsgraph_get()
faults = []

# what covers the frame
NX, NY = 96, 54
frame = [cam.matrix_world @ v for v in cam.data.view_frame(scene=sc)]  # tr, br, bl, tl
eye = cam.matrix_world.translation
cover = {}
for j in range(NY):
    for i in range(NX):
        u, v = (i + .5) / NX, (j + .5) / NY
        top = frame[3].lerp(frame[0], u)
        bot = frame[2].lerp(frame[1], u)
        p = top.lerp(bot, v)
        hit, loc, nrm, idx, ob, _ = sc.ray_cast(dg, eye, (p - eye).normalized(), distance=500)
        if hit:
            o = ob.original
            cover[o.name] = cover.get(o.name, 0) + 1
cover = {k: round(n / (NX * NY), 4) for k, n in sorted(cover.items(), key=lambda t: -t[1])}


def plain_material(o):
    mats = [s.material for s in o.material_slots if s.material]
    if not mats:
        return True
    if all(m.use_nodes and not any(l.to_socket.name == "Surface" for l in m.node_tree.links) for m in mats):
        return False  # volume only (haze): not a surface
    for m in mats:
        if not m.use_nodes:
            continue
        kinds = {n.bl_idname for n in m.node_tree.nodes}
        b = next((n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
        if (b and b.inputs["Transmission Weight"].default_value > .5) or "ShaderNodeBsdfGlass" in kinds:
            return False  # glass: what shows is what is behind it
        if any(k.startswith("ShaderNodeTex") for k in kinds) or "ShaderNodeAttribute" in kinds or "ShaderNodeVertexColor" in kinds:
            return False
    return True


for name, share in cover.items():
    o = bpy.data.objects.get(name)
    if o is None or o.type != "MESH" or share < .03:
        continue
    if plain_material(o):
        faults.append({"kind": "plain", "what": name, "value": share,
                       "fix_words": f"{name.split('_')[0].lower()} material variation texture wear"})

# floating things: an object whose surface comes within 2 cm of no other object's surface
from mathutils.bvhtree import BVHTree
seen = set(cover)
meshes = [o for o in sc.objects if o.type == "MESH" and not o.hide_render]
box = {}
for o in meshes:
    W = [o.matrix_world @ Vector(c) for c in o.bound_box]
    box[o.name] = (Vector(map(min, *W)), Vector(map(max, *W)))
_bvh = {}


def bvh(o):
    if o.name not in _bvh:
        e = o.evaluated_get(dg); me = e.to_mesh()
        _bvh[o.name] = (BVHTree.FromPolygons([o.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]),
                        [o.matrix_world @ v.co for v in me.vertices][::max(1, len(me.vertices) // 400)])
        e.to_mesh_clear()
    return _bvh[o.name]


def near(a, b, gap=.02):
    (la, ha), (lb, hb) = box[a.name], box[b.name]
    if any(la[i] > hb[i] + gap or lb[i] > ha[i] + gap for i in range(3)):
        return False
    ta, va = bvh(a); tb, vb = bvh(b)
    if ta.overlap(tb):
        return True
    return any((r := tb.find_nearest(v, gap))[0] is not None for v in va) or any((r := ta.find_nearest(v, gap))[0] is not None for v in vb)


shell = set(o.name for o in sorted(meshes, key=lambda o: -max(o.dimensions))[:6])  # walls, floor: never floating
for o in meshes:
    if o.name in shell or o.name not in seen or (o.parent and o.parent.type == "MESH"):
        continue
    if not any(near(o, n) for n in meshes if n is not o):
        lo_, hi_ = box[o.name]
        hit, loc, *_ = sc.ray_cast(dg, Vector(((lo_.x + hi_.x) / 2, (lo_.y + hi_.y) / 2, lo_.z - 1e-3)), Vector((0, 0, -1)), distance=5)
        faults.append({"kind": "floating", "what": o.name, "value": round((lo_.z - loc.z) if hit else 5, 3),
                       "fix_words": "contact support floating object rests on"})

# the picture itself
if img_path:
    im = bpy.data.images.load(str(Path(img_path).resolve()))
    w, h = im.size
    px = np.array(im.pixels[:], np.float32).reshape(h, w, im.channels)[..., :3]  # display values (sRGB PNG)
    lum = px @ np.array([.2126, .7152, .0722], np.float32)
    burnt = float((px.max(2) >= .98).mean())
    dark = float((lum < .02).mean())
    t = 32
    tiles = lum[: h // t * t, : w // t * t].reshape(h // t, t, w // t, t).transpose(0, 2, 1, 3).reshape(h // t, w // t, -1)
    flat = float(((tiles.std(-1) < .008) & (tiles.mean(-1) > .05)).mean())
    if burnt > .02:
        faults.append({"kind": "burnt", "what": "picture", "value": round(burnt, 3), "fix_words": "exposure window blown out highlights"})
    if dark > .35:
        faults.append({"kind": "dark", "what": "picture", "value": round(dark, 3), "fix_words": "fill light dark room exposure"})
    if flat > .30:
        faults.append({"kind": "flat", "what": "picture", "value": round(flat, 3), "fix_words": "surface variation stains texture"})
out.write_text(json.dumps({"camera": cam.name, "coverage": dict(list(cover.items())[:25]), "faults": faults}, indent=1), encoding="utf-8")
print(f"frame check: {len(faults)} faults -> {out}")
for f in faults:
    print(" ", f["kind"], f["what"], f["value"])
