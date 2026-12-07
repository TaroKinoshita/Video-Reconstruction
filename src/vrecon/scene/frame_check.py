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
  colour     an object (30+ grid cells, lit) whose colour in the picture has lost the hue or saturation its material
             asks for (base colour read back through RGB, ramp, mix and adjust nodes; for a masked mix the richer
             colour is the intent). Catches a wrong node link turning covers white, a wear mask leaving bare metal,
             a dark velvet rendering pale. Half of the overall light cast is removed first; shadowed parts are skipped.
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
cells = {}  # object -> [(u, v, face index)] of the ray grid, for the colour check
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
            cells.setdefault(o.name, []).append((u, v, idx))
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

def intended_color(m):
    """Linear RGB the material asks for at its surface, read back through simple colour nodes; None if a texture,
    attribute or unknown node decides it (then nothing is claimed)."""
    if not m.use_nodes:
        return np.array(m.diffuse_color[:3], np.float32)
    nt = m.node_tree
    b = next((n for n in nt.nodes if n.bl_idname in ("ShaderNodeBsdfPrincipled", "ShaderNodeBsdfDiffuse")), None)
    if b is None:
        return None
    return socket_color(b.inputs["Base Color" if "Base Color" in b.inputs else "Color"], 0)


def socket_color(s, depth):
    if depth > 6:
        return None
    if not s.is_linked:
        dv = s.default_value
        return np.array(dv[:3], np.float32) if hasattr(dv, "__len__") and len(dv) >= 3 else None
    n = s.links[0].from_node
    k = n.bl_idname
    if k == "ShaderNodeRGB":
        return np.array(n.outputs[0].default_value[:3], np.float32)
    if k == "ShaderNodeValToRGB":
        return np.mean([np.array(e.color[:3], np.float32) for e in n.color_ramp.elements], 0)
    if k == "ShaderNodeMix":
        # the colours the author put in A/B are the intent, also when the node is set to a float mix by mistake
        # (then the picture loses them: exactly what this check is for)
        a, c = socket_color(n.inputs[6], depth + 1), socket_color(n.inputs[7], depth + 1)
        known = [x for x in (a, c) if x is not None]
        if not known:
            return None
        if n.data_type == "RGBA" and not n.inputs[0].is_linked and len(known) == 2:
            f = n.inputs[0].default_value
            return a * (1 - f) + c * f
        return max(known, key=lambda x: hue_sat(to_srgb(x))[1])  # a mask (wear, dirt): the main colour is the rich one
    if k in ("ShaderNodeHueSaturation", "ShaderNodeBrightContrast", "ShaderNodeGamma"):
        return socket_color(n.inputs["Color"], depth + 1)
    return None


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def hue_sat(rgb):
    r, g, b = [float(x) for x in rgb[:3]]
    mx, mn = max(r, g, b), min(r, g, b)
    s = 0 if mx <= 1e-6 else (mx - mn) / mx
    if mx - mn < 1e-6:
        return 0.0, s
    hh = (g - b) / (mx - mn) % 6 if mx == r else (b - r) / (mx - mn) + 2 if mx == g else (r - g) / (mx - mn) + 4
    return hh / 6, s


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
    # colour drift: the colour an object shows in the picture against the base colour its material asks for
    # (a wrong node link turning covers white, a wear mask leaving bare metal, a velvet that renders pale)
    lit = px[lum > .05]
    cast = (lit.mean(0) / max(1e-6, lit.mean())) if len(lit) else np.ones(3, np.float32)
    for name, cs in cells.items():
        o = bpy.data.objects.get(name)
        if o is None or o.type != "MESH" or len(cs) < 30:
            continue
        me = o.evaluated_get(dg).data
        by_mat = {}
        for u, v, f in cs:
            mi = me.polygons[f].material_index if f < len(me.polygons) else 0
            slot = o.material_slots[mi] if mi < len(o.material_slots) else None
            if slot and slot.material:
                by_mat.setdefault(slot.material, []).append(px[min(h - 1, int((1 - v) * h)), min(w - 1, int(u * w))])
        for m, ps in by_mat.items():
            want = intended_color(m)
            if want is None or len(ps) < 30:
                continue
            seen = np.mean(ps, 0)
            if seen @ np.array([.2126, .7152, .0722], np.float32) < .12:
                continue  # in shadow: colour too weak to judge
            hw, sw = hue_sat(to_srgb(want))
            ho, so = hue_sat(seen / np.sqrt(cast))  # half of the warm or cool light cast removed (grey-world)
            if sw < .25:
                continue  # a grey, white or black material: nothing to drift from
            dh = min(abs(hw - ho), 1 - abs(hw - ho)) * 360
            if so < .45 * sw or (so >= .12 and dh > 45):
                faults.append({"kind": "colour", "what": f"{name} ({m.name})",
                               "value": {"want_hue": round(hw * 360), "want_sat": round(sw, 2),
                                         "seen_hue": round(ho * 360), "seen_sat": round(so, 2)},
                               "fix_words": f"{m.name.split('_')[0].lower()} base colour washed out material node link wear mask"})
out.write_text(json.dumps({"camera": cam.name, "coverage": dict(list(cover.items())[:25]), "faults": faults}, indent=1), encoding="utf-8")
print(f"frame check: {len(faults)} faults -> {out}")
for f in faults:
    print(" ", f["kind"], f["what"], f["value"])
