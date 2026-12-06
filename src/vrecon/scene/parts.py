"""Tested building parts for things bare builders get wrong (cards: scripts/knowledge/sample_cards/*.md).

Inside Blender:
    import sys; sys.path.insert(0, r"<repo>/src")
    from vrecon.scene import parts
    parts.houseplant("Plant", (x, y, z), height=0.9)
    parts.rug("Rug", (x, y, z), size=(2.4, 1.6))
    parts.aged_wall_material("Plaster", size_m=(4, 2.7), paint=(.62, .55, .45))   # then assign to a wall box along X
    parts.window_view("WindowView", (x, y, z), rotation=(pi/2, 0, 0), size=(12, 9))

Every part returns its objects (or material), separate and named, sizes in metres. Images are saved as PNG next to
the .blend (or in IMAGE_DIR) because a generated image that is not saved renders grey. Each was rendered and looked
at (sample_cards/*.png); seed changes the variation, not the kind.
"""
import math
import os
import random

import bpy
import numpy as np
from mathutils import Quaternion, Vector

IMAGE_DIR = None  # where painted images go; default: the .blend's folder or the current folder


def _dir():
    d = IMAGE_DIR or (os.path.dirname(bpy.data.filepath) if bpy.data.filepath else os.getcwd())
    os.makedirs(d, exist_ok=True)
    return d


def _link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o)
    return o


def _mat(name, col, rough=.5, sss=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Subsurface Weight"].default_value = sss
    return m


def _noise(H, W, scale, seed):
    g = np.random.default_rng(seed).random((int(H / scale) + 2, int(W / scale) + 2)).astype(np.float32)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    yi, xi = y / scale, x / scale
    y0, x0 = yi.astype(int), xi.astype(int)
    fy, fx = yi - y0, xi - x0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    return (g[y0, x0] * (1 - fx) + g[y0, x0 + 1] * fx) * (1 - fy) + (g[y0 + 1, x0] * (1 - fx) + g[y0 + 1, x0 + 1] * fx) * fy


def _image(name, arr):
    """arr: H x W x 3, row 0 = top. Saved as PNG and loaded (unsaved generated images render grey)."""
    H, W = arr.shape[:2]
    im = bpy.data.images.new(name, W, H)
    im.pixels.foreach_set(np.concatenate([np.clip(arr, 0, 1)[::-1], np.ones((H, W, 1))], 2).astype(np.float32).ravel())
    im.filepath_raw = os.path.join(_dir(), name + ".png")
    im.file_format = "PNG"
    im.save()
    return im


def _tube(name, pts, r0, r1, m, coll):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", r0, 2
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    sp.use_endpoint_u, sp.order_u = True, 3
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
        sp.points[i].radius = 1 + (r1 / r0 - 1) * i / (len(pts) - 1)
    o = bpy.data.objects.new(name, cu)
    o.data.materials.append(m)
    return _link(o, coll)


def houseplant(name, location, height=0.9, pot_radius=0.16, pot_height=0.3, stems=26, seed=3, coll=None,
               pot_color=(.35, .14, .07)):
    """Potted plant: pot + rim + soil, tapered arching stems, one broad leaf per stem (pointed outline, V-fold,
    drooping tip), all leaves one mesh with 4 greens. location = floor point under the pot centre."""
    rng = random.Random(seed)
    X, Y, Z = location
    R, PH = pot_radius, pot_height
    LEAF = [_mat(f"{name}_Leaf{i}", c, .45, .15) for i, c in enumerate([(.03, .12, .03), (.05, .17, .04), (.08, .2, .05), (.04, .1, .035)])]
    STEM, POT, SOIL = _mat(f"{name}_Stem", (.12, .2, .06), .6), _mat(f"{name}_Pot", pot_color, .8), _mat(f"{name}_Soil", (.05, .035, .02), 1)
    out = []
    me = bpy.data.meshes.new(f"{name}_Pot")
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=R * .85, radius2=R, depth=PH)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, PH / 2))
    bm.to_mesh(me); bm.free()
    pot = _link(bpy.data.objects.new(f"{name}_Pot", me), coll); pot.location = (X, Y, Z); me.materials.append(POT)
    pot.modifiers.new("Bevel", "BEVEL").width = .008
    out.append(pot)
    for nm, r, z, m in ((f"{name}_PotRim", None, PH, POT), (f"{name}_Soil", R * .93, PH - .03, SOIL)):
        if r is None:
            bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=.014, location=(X, Y, Z + PH))
        else:
            bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=.01, location=(X, Y, Z + z), vertices=48)
        o = bpy.context.object; o.name = nm; o.data.materials.append(m)
        if coll:
            for c in o.users_collection: c.objects.unlink(o)
            coll.objects.link(o)
        out.append(o)
    V, F, FM = [], [], []

    def leaf(p0, d, length, width, mi, roll, droop, fold=.18, n=6):
        d = d.normalized()
        side = d.cross(Vector((0, 0, 1)))
        side = (side if side.length > 1e-3 else d.cross(Vector((1, 0, 0)))).normalized()
        side = Quaternion(d, roll) @ side
        up = side.cross(d).normalized()
        b = len(V)
        for i in range(n + 1):
            t = i / n
            w = width * math.sin(math.pi * min(t * 1.15, 1)) ** .8 * (1 - .15 * t)
            c = p0 + d * (length * t) - Vector((0, 0, 1)) * (droop * length * t * t)
            V.extend([c - side * w / 2 + up * (fold * w), c, c + side * w / 2 + up * (fold * w)])
        for i in range(n):
            for j in range(2):
                a = b + i * 3 + j
                F.append((a, a + 1, a + 4, a + 3)); FM.append(mi)
    soil = Vector((X, Y, Z + PH - .03))
    for k in range(stems):
        a = k * 2.39996 + rng.uniform(-.3, .3)
        o_ = Vector((math.cos(a), math.sin(a), 0))
        h = height * rng.uniform(.3, 1.0)
        p0 = soil + o_ * .02
        mid = p0 + o_ * R * .4 + Vector((0, 0, h * .6))
        tip = p0 + o_ * R * rng.uniform(1.0, 2.2) + Vector((0, 0, h))
        out.append(_tube(f"{name}_Stem{k}", [p0, mid, tip], .006, .003, STEM, coll))
        L = height * rng.uniform(.28, .42)
        leaf(tip, o_ * .9 + Vector((0, 0, rng.uniform(-.1, .5))), L, L * rng.uniform(.6, .8), rng.randrange(4),
             rng.uniform(-.4, .4), rng.uniform(.15, .45))
    me = bpy.data.meshes.new(f"{name}_Leaves")
    me.from_pydata(V, [], F)
    for m in LEAF:
        me.materials.append(m)
    for f, mi in zip(me.polygons, FM):
        f.material_index, f.use_smooth = mi, True
    lv = _link(bpy.data.objects.new(f"{name}_Leaves", me), coll)
    lv.modifiers.new("Solidify", "SOLIDIFY").thickness = .0015
    lv.modifiers.new("Subsurf", "SUBSURF").levels = 1
    out.append(lv)
    return out


PALETTE = dict(field=(128, 32, 30), navy=(28, 36, 62), cream=(222, 205, 170), rust=(170, 74, 38), gold=(196, 150, 70))


def rug(name, location, size=(2.4, 1.6), rotation_z=0.0, seed=4, palette=None, px_per_m=600, coll=None):
    """Ornamental rug: painted image (dye bands, floret lattice, scalloped medallion, spandrels, 3-band border, knot
    grain), wool by sheen and fine bump, 12 mm thick. location = floor point under the rug centre."""
    C = {k: np.array(c, np.float32) / 255 for k, c in (palette or PALETTE).items()}
    W, H = int(size[0] * px_per_m) // 2 * 2, int(size[1] * px_per_m) // 2 * 2
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = x / W, y / H
    asp = W / H
    img = np.ones((H, W, 3), np.float32) * C["field"]
    img *= (.88 + .16 * (.5 + .5 * np.sin(v * math.tau * 5 + _noise(H, W, 120, seed) * 4)))[..., None]

    def put(mask, col, a=1.0):
        nonlocal img
        m = (np.clip(mask.astype(np.float32), 0, 1) * a)[..., None]
        img = img * (1 - m) + col * m
    bd = np.minimum(np.minimum(u, 1 - u) * asp, np.minimum(v, 1 - v))
    nx, ny = max(6, round(18 * size[0] / 2.4)), max(4, round(12 * size[1] / 1.6))
    gx, gy = (u * nx) % 1 - .5, (v * ny + .5 * (np.floor(u * nx) % 2)) % 1 - .5
    r, a = np.hypot(gx, gy), np.arctan2(gy, gx)
    put((r < .22 * (.6 + .4 * np.abs(np.cos(2 * a)))) & (bd > .14), C["navy"], .8)
    put((r < .08) & (bd > .14), C["gold"], .9)
    put((np.abs(np.abs(gx) + np.abs(gy) - .45) < .03) & (bd > .14), C["cream"], .35)
    cx, cy = (u - .5) * asp, v - .5
    rr, t = np.hypot(cx / .3, cy / .22), np.arctan2(cy, cx)
    for s, col in [(1, "navy"), (.88, "cream"), (.8, "rust"), (.62, "navy"), (.45, "gold"), (.3, "field"), (.15, "cream")]:
        put(rr * (1 + .05 * np.sin(t * 28)) < s, C[col], .95)
    for sx in (0, 1):
        for sy in (0, 1):
            put((np.hypot(np.abs(u - sx) * asp / .3, np.abs(v - sy) / .2) < 1) & (bd > .12), C["navy"], .9)
    put(bd < .12, C["navy"]); put((bd > .025) & (bd < .035), C["cream"]); put((bd > .095) & (bd < .105), C["cream"])
    along = np.where(np.minimum(u, 1 - u) * asp < np.minimum(v, 1 - v), v * 14, u * 21)
    m = np.hypot((along % 1) - .5, (bd - .065) / .03 * .5)
    put((m < .32) & (bd > .035) & (bd < .095), C["rust"], .9); put((m < .12) & (bd > .035) & (bd < .095), C["gold"])
    img *= (.85 + .3 * _noise(H, W, 3, seed + 3))[..., None] * (.93 + .1 * _noise(H, W, 40, seed + 5))[..., None]
    im = _image(f"{name}_Pattern", img)
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = im
    nt.links.new(tx.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Sheen Weight"].default_value = .95, .3
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 900
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .25
    nt.links.new(nz.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    me = bpy.data.meshes.new(name)
    hx, hy = size[0] / 2, size[1] / 2
    me.from_pydata([(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0)], [], [(0, 1, 2, 3)])
    me.uv_layers.new().data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
    me.materials.append(mt)
    o = _link(bpy.data.objects.new(name, me), coll)
    o.location = (location[0], location[1], location[2] + .012)
    o.rotation_euler.z = rotation_z
    sol = o.modifiers.new("Solidify", "SOLIDIFY"); sol.thickness = .012
    o.modifiers.new("Bevel", "BEVEL").width = .004
    return [o]


def aged_wall_material(name, size_m=(4.0, 2.7), paint=(.62, .55, .45), stains=3, corner="left", seed=1, px_per_m=256):
    """Old plaster/paint: mottling, faint water stains, dirt toward the floor (and one corner). Mapped by Generated
    coordinates x -> across, z -> up, so it fits a wall box along X (for a wall along Y, rotate the object or swap
    in the mapping). Returns the material; append it to the wall AFTER clearing its slots."""
    W, H = int(size_m[0] * px_per_m), int(size_m[1] * px_per_m)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    v, u = y / H, x / W
    rng = np.random.default_rng(seed)
    base = sum(_noise(H, W, s, seed + i) / (i + 1) for i, s in enumerate((180, 60, 20))) / (1 + 1 / 2 + 1 / 3)
    wall = np.array(paint, np.float32) * (.86 + .22 * base[..., None])
    for _ in range(stains):
        cx, cy, rx, ry = rng.uniform(.05, .95), rng.uniform(.05, .6), rng.uniform(.05, .2), rng.uniform(.06, .25)
        m = np.exp(-(((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2)) * np.clip((_noise(H, W, 30, seed + 7) - .3) * 3, 0, 1)
        wall *= (1 - .14 * m[..., None])
    wall *= (1 - .3 * np.clip((v - .75) / .25, 0, 1) ** 2)[..., None]
    if corner:
        d = u if corner == "left" else 1 - u
        wall *= (1 - .12 * np.exp(-d / .05))[..., None]
    wall += (_noise(H, W, 3, seed + 9) - .5)[..., None] * .03
    im = _image(f"{name}_Plaster", wall)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = im
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); cmb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs[0], cmb.inputs[0])
    nt.links.new(sep.outputs[2], cmb.inputs[1]); nt.links.new(cmb.outputs[0], tx.inputs[0])
    nt.links.new(tx.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .9
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .05
    nt.links.new(nz.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m


def window_view(name, location, rotation=(math.pi / 2, 0, 0), size=(12.0, 9.0), sun_x=.2, strength=1.5, seed=2, coll=None):
    """City view behind a window: sky gradient with a low-sun glow at sun_x (0..1 across), three building layers
    fading with haze, per-building window grids with some lit, soft focus. An emissive plane that casts no shadow;
    put it 5-10 m behind the window, facing the room. The sun light still makes the room's sun patch."""
    VH, VW = 900, int(900 * size[0] / size[1])
    y, x = np.mgrid[0:VH, 0:VW].astype(np.float32)
    t = y / VH
    sky = np.array([.42, .5, .62]) * (1 - t[..., None]) + np.array([.95, .78, .55]) * t[..., None]
    sky += np.array([1, .8, .5]) * np.exp(-(((x - VW * sun_x) / VW) ** 2 + ((y - VH * .55) / VH) ** 2) / .04)[..., None] * .5
    view = sky.astype(np.float32)
    rng = np.random.default_rng(seed)
    for top, col, haze in [(.30, (.55, .5, .48), .55), (.42, (.42, .32, .25), .3), (.55, (.30, .2, .14), .08)]:
        xs = np.concatenate([[0], np.cumsum(rng.uniform(.08, .2, 30)) * VW])
        for i in range(len(xs) - 1):
            x0, x1 = int(xs[i]), int(min(xs[i + 1], VW))
            if x0 >= VW:
                break
            ty = int(VH * (top + rng.uniform(-.06, .06)))
            blk = np.broadcast_to(np.array(col) * rng.uniform(.85, 1.15), (VH - ty, x1 - x0, 3)).copy()
            sy, sx = int(rng.integers(16, 26)), int(rng.integers(12, 20))
            yy, xx = np.mgrid[0:VH - ty, 0:x1 - x0]
            win = ((yy % sy) > sy * .35) & ((yy % sy) < sy * .8) & ((xx % sx) > sx * .3) & ((xx % sx) < sx * .75) & (yy > 14)
            lit = rng.random(((VH - ty) // sy + 1, (x1 - x0) // sx + 1)) < .12
            blk[win] *= .45
            blk[win & lit[yy // sy, xx // sx]] = (1., .78, .45)
            view[ty:, x0:x1] = blk * (1 - haze) + sky[ty:, x0:x1] * haze
    for _ in range(3):
        view = (view + np.roll(view, 2, 0) + np.roll(view, -2, 0) + np.roll(view, 2, 1) + np.roll(view, -2, 1)) / 5
    im = _image(f"{name}_Image", view)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = im
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[1].default_value = strength
    nt.links.new(tx.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs[0])
    me = bpy.data.meshes.new(name)
    hx, hy = size[0] / 2, size[1] / 2
    me.from_pydata([(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0)], [], [(0, 1, 2, 3)])
    me.uv_layers.new().data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
    me.materials.append(m)
    o = _link(bpy.data.objects.new(name, me), coll)
    o.location, o.rotation_euler = location, rotation
    o.visible_shadow = False
    return [o]
