"""Simple low-poly things for set scripts: closed from every side, one object per part, plain materials.

Reached as h.props.<name>(h, ...) in SET.py. Everything stands on z = 0 at its own origin, its front towards -y, and is put in place with
at=(x, y, z) and yaw (degrees). A thing of several parts hangs on one empty, so that it moves as a whole.
"""
import math
import random

import bpy


def whole(h, name, at, yaw, parts):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.2
    h.col.objects.link(e)
    e.parent, e.location, e.rotation_euler = h.root, at, (0, 0, math.radians(yaw))
    for p in parts:
        p.parent = e
    return e


def pattern(h, name, kind, colours, scale, rough=0.7):
    """kind "checker": two colours, scale = tiles per metre. "flowers": the first colour strewn with blots of the others."""
    m = h.mat(name, colours[0], rough)
    nt, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if kind == "checker":
        t = nt.nodes.new("ShaderNodeTexChecker")
        t.inputs["Scale"].default_value = scale
        for i in (1, 2):
            t.inputs[i].default_value = (*colours[i - 1], 1)
        nt.links.new(tc.outputs["Object"], t.inputs["Vector"])
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        return m
    t, lt, ramp, sp, mx = (nt.nodes.new("ShaderNode" + k) for k in ("TexVoronoi", "Math", "ValToRGB", "SeparateColor", "Mix"))
    t.inputs["Scale"].default_value = scale
    lt.operation, lt.inputs[1].default_value = "LESS_THAN", 0.42
    mx.data_type, ramp.color_ramp.interpolation = "RGBA", "CONSTANT"
    el = ramp.color_ramp.elements
    while len(el) < len(colours) - 1:
        el.new(0.5)
    for i, c in enumerate(colours[1:]):
        el[i].position, el[i].color = i / (len(colours) - 1), (*c, 1)
    mx.inputs[6].default_value = (*colours[0], 1)
    no, add = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeVectorMath")  # ragged blots, not dots
    no.inputs["Scale"].default_value, add.operation = scale * 1.6, "MULTIPLY_ADD"
    add.inputs[1].default_value = (2.2 / scale,) * 3
    for a, z in ((tc.outputs["Object"], no.inputs["Vector"]), (no.outputs["Color"], add.inputs[0]), (tc.outputs["Object"], add.inputs[2]), (add.outputs[0], t.inputs["Vector"]), (t.outputs["Distance"], lt.inputs[0]), (t.outputs["Color"], sp.inputs[0]),
                 (sp.outputs[0], ramp.inputs[0]), (lt.outputs[0], mx.inputs["Factor"]), (ramp.outputs[0], mx.inputs[7]), (mx.outputs[2], b.inputs["Base Color"])):
        nt.links.new(a, z)
    return m


def lathe(h, name, profile, mat, n=16, at=(0, 0, 0)):
    """A turned thing from [(radius, height)], bottom to top, closed at both ends."""
    V = [(at[0] + r * math.cos(2 * math.pi * i / n), at[1] + r * math.sin(2 * math.pi * i / n), at[2] + z) for r, z in profile for i in range(n)]
    F = [(k * n + i, k * n + (i + 1) % n, k * n + n + (i + 1) % n, k * n + n + i) for k in range(len(profile) - 1) for i in range(n)]
    F += [tuple(range(n))[::-1], tuple(range(len(V) - n, len(V)))]
    ob = h.mesh(name, V, F, mat)
    for p in ob.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    return ob


def leaves(h, name, at, size, mat, count=120, leaf=0.16, seed=1):
    """A bush: leaves (two bent triangles each) filling a rounded space of size (x, y, z) around at."""
    r, V, F = random.Random(seed), [], []
    for _ in range(count):
        a, u, k = r.uniform(0, 2 * math.pi), r.uniform(-1, 1), r.uniform(0.55, 1)
        c = math.sqrt(1 - u * u)
        d = (c * math.cos(a), c * math.sin(a), u)
        p = [at[i] + d[i] * k * size[i] / 2 for i in range(3)]
        o = [d[0] + r.uniform(-.5, .5), d[1] + r.uniform(-.5, .5), r.uniform(-.7, .4)]
        n = math.sqrt(sum(x * x for x in o))
        o, l = [x / n for x in o], leaf * r.uniform(.7, 1.3)
        s = (-o[1], o[0], r.uniform(-.3, .3))
        i = len(V)
        mid = [p[j] + o[j] * l * .5 for j in range(3)]
        V += [p, [mid[j] + s[j] * l * .3 for j in range(3)], [p[j] + o[j] * l for j in range(3)], [mid[j] - s[j] * l * .3 for j in range(3)], [mid[0], mid[1], mid[2] + .12 * l]]
        F += [(i, i + 1, i + 4), (i + 1, i + 2, i + 4), (i + 2, i + 3, i + 4), (i + 3, i, i + 4)]
    ob = h.mesh(name, V, F, mat)
    ob["hard"] = True
    return ob


def potted(h, name, at, pot, pot_r, pot_h, size, leaf_mat, count=130, leaf=.16, stems=5, seed=1):
    """A plant in a pot; size: how wide, deep and tall the green is, above the pot."""
    soil = h.mat("soil", (.03, .02, .012), .95)
    parts = [lathe(h, name + "_pot", [(pot_r * .68, 0), (pot_r * .95, pot_h * .82), (pot_r * 1.08, pot_h * .83), (pot_r * 1.08, pot_h), (pot_r * .9, pot_h), (pot_r * .88, pot_h * .9)], pot),
             lathe(h, name + "_soil", [(pot_r * .88, pot_h * .85), (pot_r * .88, pot_h * .91)], soil),
             leaves(h, name + "_leaves", (0, 0, pot_h + size[2] / 2), size, leaf_mat, count, leaf, seed)]
    r = random.Random(seed)
    lines = [[(0, 0, pot_h * .9), (r.uniform(-.1, .1) * size[0], r.uniform(-.1, .1) * size[1], pot_h + size[2] * .4),
              (r.uniform(-.35, .35) * size[0], r.uniform(-.35, .35) * size[1], pot_h + size[2] * .85)] for _ in range(stems)]
    parts.append(h.tube(name + "_stems", lines, .008, h.mat("stem", (.05, .07, .02), .8)))
    return whole(h, name, at, 0, parts)


def curtain(h, name, at, yaw, width, height, mat, folds=7, deep=.07, thick=.012):
    """A hanging curtain with folds, thick enough to have a back."""
    n = folds * 8 + 1
    V = []
    for z in (0, height * .5, height):
        for s in (-thick, thick):
            for i in range(n):
                u = i / (n - 1)
                V.append((width * (u - .5), deep * math.sin(2 * math.pi * folds * u) * (1.1 - .3 * z / height) + s, z))
    F = []
    for k in (0, 2):
        a, b = k * n, (k + 1) * n
        F += [(a + i, a + i + 1, a + i + 1 + 2 * n, a + i + 2 * n) for i in range(n - 1)]
        F += [(b + i + 1, b + i, b + i + 2 * n, b + i + 1 + 2 * n) for i in range(n - 1)]
        F += [(b, a, a + 2 * n, b + 2 * n), (a + n - 1, b + n - 1, b + 3 * n - 1, a + 3 * n - 1)]
    F += [(n + i, n + i + 1, i + 1, i) for i in range(n - 1)] + [(4 * n + i, 4 * n + i + 1, 5 * n + i + 1, 5 * n + i) for i in range(n - 1)]
    ob = h.mesh(name, V, F, mat)
    ob["hard"] = True
    for p in ob.data.polygons:
        p.use_smooth = True
    ob.location, ob.rotation_euler = at, (0, 0, math.radians(yaw))
    return ob


def picture(h, name, at, yaw, w, t, frame, inside, rim=.06, mount=None):
    """A framed picture; at: the middle of its back, on the wall."""
    a, b = w / 2, t / 2
    parts = [h.boxes(name + "_frame", [(-a, -.04, -b, a, 0, -b + rim), (-a, -.04, b - rim, a, 0, b), (-a, -.04, -b + rim, -a + rim, 0, b - rim), (a - rim, -.04, -b + rim, a, 0, b - rim)], frame, bevel=.005),
             h.box(name + "_sheet", (-a + rim, -.02, -b + rim, a - rim, -.002, b - rim), mount or inside)]
    if mount:
        parts.append(h.box(name + "_image", (-a + 2 * rim, -.024, -b + 2 * rim, a - 2 * rim, -.018, b - 2 * rim), inside))
    return whole(h, name, at, yaw, parts)


def chair(h, name, at, yaw, wood, seat, w=.56, d=.5, sit=.46, tall=1.05, arms=True):
    a, b, l = w / 2, d / 2, .024
    legs = [(x - l, y - l, 0, x + l, y + l, sit if y < 0 else tall - .06) for x in (-a + l, a - l) for y in (-b + l, b - l)]
    bars = [(-a, b - .05, tall - .1, a, b, tall), (-.09, b - .04, sit, .09, b - .01, tall - .08), (-a, b - .045, sit + .1, a, b - .005, sit + .15), (-a, -b, sit - .07, a, b, sit)]
    if arms:
        bars += [(s - .02, -b + .06, sit + .2, s + .02, b, sit + .24) for s in (-a + .02, a - .02)] + [(s - .016, -b + .08, sit, s + .016, -b + .11, sit + .2) for s in (-a + .02, a - .02)]
    return whole(h, name, at, yaw, [h.boxes(name + "_frame", legs + bars, wood, bevel=.008), h.box(name + "_seat", (-a + .03, -b + .02, sit, a - .03, b - .05, sit + .05), seat, bevel=.02)])


def sofa(h, name, at, yaw, w, cloth, wood, d=.9):
    a = w / 2
    n = max(1, round(w / .7))
    c = (w - .4) / n
    return whole(h, name, at, yaw, [
        h.boxes(name + "_body", [(-a, -d / 2, .12, a, d / 2, .36), (-a, d / 2 - .22, .36, a, d / 2, .88), (-a, -d / 2, .36, -a + .2, d / 2 - .22, .62), (a - .2, -d / 2, .36, a, d / 2 - .22, .62)], cloth, bevel=.05),
        h.boxes(name + "_cushions", [(-a + .2 + i * c + .01, -d / 2 + .01, .36, -a + .2 + (i + 1) * c - .01, d / 2 - .23, .5) for i in range(n)], cloth, bevel=.04),
        h.boxes(name + "_feet", [(x - .03, y - .03, 0, x + .03, y + .03, .12) for x in (-a + .08, a - .08) for y in (-d / 2 + .08, d / 2 - .08)], wood)])


def table(h, name, at, yaw, w, d, tall, top, legs, thick=.04, leg=.05):
    a, b = w / 2, d / 2
    return whole(h, name, at, yaw, [h.box(name + "_top", (-a, -b, tall - thick, a, b, tall), top, bevel=.008),
                                    h.boxes(name + "_legs", [(x - leg / 2, y - leg / 2, 0, x + leg / 2, y + leg / 2, tall - thick) for x in (-a + leg, a - leg) for y in (-b + leg, b - leg)]
                                            + [(-a + .04, -b + .04, tall - thick - .09, a - .04, b - .04, tall - thick)], legs, bevel=.006)])


def wall(h, name, p, q, tall, mat, holes=(), thick=.15, z0=0.0):
    """A wall from p to q (x, y), standing to the left of that way; holes: (from, to, bottom, top) along it."""
    n = math.hypot(q[0] - p[0], q[1] - p[1])
    B, x = [], 0.0
    for a, b, lo, hi in sorted(holes):
        B.append((x, 0, z0, a, thick, tall))
        if lo > z0:
            B.append((a, 0, z0, b, thick, lo))
        if hi < tall:
            B.append((a, 0, hi, b, thick, tall))
        x = b
    B.append((x, 0, z0, n, thick, tall))
    ob = h.boxes(name, [b for b in B if b[3] - b[0] > .001], mat)
    ob["hard"] = True  # made of touching blocks: rounded, the joints would show
    ob.location, ob.rotation_euler = (*p, 0), (0, 0, math.atan2(q[1] - p[1], q[0] - p[0]))
    return ob


def strips(h, name, p, q, items, mat):
    """Mouldings on a wall's face (the side right of the way p to q): items (from, to, bottom, top, how far out)."""
    ob = h.boxes(name, [(a, -out, lo, b, 0, hi) for a, b, lo, hi, out in items], mat, bevel=.006)
    ob.location, ob.rotation_euler = (*p, 0), (0, 0, math.atan2(q[1] - p[1], q[0] - p[0]))
    return ob


def glazed(h, name, at, yaw, w, tall, frame, glass, rows=4, cols=2, bar=.05, panel=0.0, deep=.05):
    """A window or glazed door in one leaf; panel: height of the solid part at the bottom. at: its lower middle."""
    a, t = w / 2, deep / 2
    B = [(-a, -t, 0, -a + .08, t, tall), (a - .08, -t, 0, a, t, tall), (-a, -t, tall - .08, a, t, tall), (-a, -t, 0, a, t, max(.09, panel))]
    z0 = max(.09, panel)
    B += [(-a, -t * .6, z0 + (tall - z0) * i / rows - bar / 4, a, t * .6, z0 + (tall - z0) * i / rows + bar / 4) for i in range(1, rows)]
    B += [(-a + w * i / cols - bar / 4, -t * .6, z0, -a + w * i / cols + bar / 4, t * .6, tall) for i in range(1, cols)]
    return whole(h, name, at, yaw, [h.boxes(name + "_frame", B, frame), h.box(name + "_glass", (-a + .05, -.004, z0, a - .05, .004, tall - .05), glass)])


def wall_light(h, name, at, yaw, arms, metal, shade, power=12, colour=(1, .72, .42)):
    """A wall lamp with candle shades; arms: [(sideways, out, up)] of each shade."""
    parts = [lathe(h, name + "_plate", [(.05, -.1), (.06, 0), (.03, .12)], metal, 10)]
    parts.append(h.tube(name + "_arms", [[(0, 0, 0), (x * .6, -y, -.06), (x, -y, z)] for x, y, z in arms], .008, metal))
    for i, (x, y, z) in enumerate(arms):
        parts.append(lathe(h, f"{name}_shade{i}", [(.055, z + .04), (.035, z + .14)], shade, 12, (x, -y, 0)))
        li = bpy.data.lights.new(f"{name}_light{i}", "POINT")
        li.energy, li.color, li.shadow_soft_size = power, colour, .06
        o = bpy.data.objects.new(li.name, li)
        o.location = (x, -y - .09, z + .12)
        h.col.objects.link(o)
        parts.append(o)
    return whole(h, name, at, yaw, parts)


def lamp(h, name, at, size, power, colour=(1, .9, .78), aim=(0, 0, -1)):
    """A soft area light (size in metres) shining along aim."""
    from mathutils import Vector
    li = bpy.data.lights.new(name, "AREA")
    li.energy, li.color, li.size = power, colour, size
    o = bpy.data.objects.new(name, li)
    o.location, o.rotation_euler = at, Vector(aim).to_track_quat("-Z", "Y").to_euler()
    h.col.objects.link(o)
    o.parent = h.root
    return o


def books(h, name, at, yaw, width, mats, tall=.22, deep=.15, seed=1):
    """A row of books, one object per colour."""
    r, x, rows = random.Random(seed), -width / 2, [[] for _ in mats]
    while x < width / 2 - .03:
        w, t = r.uniform(.018, .045), tall * r.uniform(.72, 1)
        rows[r.randrange(len(mats))].append((x, -deep * r.uniform(.8, 1), 0, x + w - .002, 0, t))
        x += w
    return whole(h, name, at, yaw, [h.boxes(f"{name}_{i}", b, m, bevel=.002) for i, (b, m) in enumerate(zip(rows, mats)) if b])


def bookcase(h, name, at, yaw, w, tall, wood, mats, shelves=5, deep=.3, seed=1):
    a, t = w / 2, .03
    gap = (tall - .1 - t) / shelves
    e = whole(h, name, at, yaw, [h.boxes(name + "_case", [(-a, -deep, 0, -a + t, 0, tall), (a - t, -deep, 0, a, 0, tall), (-a + t, -.015, 0, a - t, 0, tall), (-a - .02, -deep - .02, tall - t, a + .02, 0, tall + .02)]
                                        + [(-a + t, -deep + .01, .08 + gap * i, a - t, -.015, .08 + gap * i + t) for i in range(shelves)], wood, bevel=.004)])
    for i in range(shelves):
        books(h, f"{name}_books{i}", (0, -.04, .08 + gap * i + t), 0, w - .1 - .25 * ((i + seed) % 3 == 0), mats, min(.24, gap * .8), .18, seed + i).parent = e
    return e


def candlestick(h, name, at, metal, wax, tall=.28):
    return whole(h, name, at, 0, [lathe(h, name + "_stick", [(.05, 0), (.045, .015), (.012, .04), (.018, tall * .4), (.01, tall * .55), (.022, tall * .62), (.018, tall * .65)], metal, 12),
                                  lathe(h, name + "_candle", [(.011, tall * .65), (.010, tall)], wax, 8)])


def standing_lamp(h, name, at, tall, metal, shade, power=25, colour=(1, .72, .42), r=.2):
    """A floor lamp, or a table lamp when tall is small."""
    parts = [lathe(h, name + "_foot", [(r * .7, 0), (r * .65, .02), (.014, .05), (.012, tall - .2)], metal, 14),
             lathe(h, name + "_shade", [(r, tall - .3), (r * .62, tall)], shade, 18)]
    li = bpy.data.lights.new(name + "_light", "POINT")
    li.energy, li.color, li.shadow_soft_size = power, colour, .1
    o = bpy.data.objects.new(li.name, li)
    o.location = (0, 0, tall + .08)
    h.col.objects.link(o)
    return whole(h, name, at, 0, parts + [o])
