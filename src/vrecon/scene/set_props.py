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


def swept(h, name, pts, radii, mat, n=10, flat=1.0, steps=6):
    """A thing that grows along a bent line and gets thicker and thinner: carved legs, arms, scrolls, animals. flat < 1: not round."""
    from mathutils import Vector
    P = [Vector(p) for p in pts]
    C, R = [], []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for k in range(steps + (i == len(P) - 2)):
            t = k / steps
            C.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
            R.append(radii[i] + (radii[i + 1] - radii[i]) * t * t * (3 - 2 * t))
    V, F, x = [], [], None
    for i, (p, r) in enumerate(zip(C, R)):
        z = (C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]).normalized()
        x = z.orthogonal() if x is None else x - z * x.dot(z)
        x = x.normalized()
        y = z.cross(x)
        V += [p + r * (math.cos(2 * math.pi * k / n) * x + flat * math.sin(2 * math.pi * k / n) * y) for k in range(n)]
    for i in range(len(C) - 1):
        F += [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for k in range(n)]
    F += [tuple(range(n))[::-1], tuple(range(len(V) - n, len(V)))]
    ob = h.mesh(name, V, F, mat)
    ob["hard"] = True
    for p in ob.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    return ob


def joined(h, name, parts):
    """Several meshes become one object (the legs of a chair)."""
    me = parts[0].data
    V, F, M = [], [], []
    for o in parts:
        k = len(V)
        V += [o.matrix_local @ v.co for v in o.data.vertices]
        F += [tuple(i + k for i in p.vertices) for p in o.data.polygons]
        M += [p.use_smooth for p in o.data.polygons]
    ob = h.mesh(name, V, F, me.materials[0])
    ob.data.polygons.foreach_set("use_smooth", M)
    ob["hard"] = True
    for o in parts:
        bpy.data.objects.remove(o)
    return ob


def cutout(h, name, shapes, deep=.002):
    """Flat drawn shapes in front of a picture or a sign: [(material, [(x, z), ...])], in the plane y = 0, one a little before the other."""
    return [h.mesh(f"{name}_{i}", [(x, y, z) for y in (-deep * (i + 2), -deep * (i + 1)) for x, z in pts],
                   [tuple(range(len(pts))), tuple(range(len(pts), 2 * len(pts)))[::-1]] + [(k, (k + len(pts)), (k + 1) % len(pts) + len(pts), (k + 1) % len(pts)) for k in range(len(pts))], m)
            for i, (m, pts) in enumerate(shapes)]


def leaf_at(V, F, p, way, long, wide, droop=.3, up=(0, 0, 1)):
    """One leaf: pointed, folded along its middle vein, its tip hanging. Adds to V and F."""
    from mathutils import Vector
    p, d = Vector(p), Vector(way).normalized()
    s = d.cross(Vector(up))
    s = (s if s.length > 1e-3 else d.orthogonal()).normalized()
    n, k = s.cross(d), len(V)
    V.append(p)
    for t, w in ((.22, .72), (.5, 1), (.78, .62)):
        c = p + d * long * t - Vector((0, 0, droop * long * t * t))
        V += [c - s * wide * w / 2 + n * wide * .16 * w, c, c + s * wide * w / 2 + n * wide * .16 * w]
    V.append(p + d * long - Vector((0, 0, droop * long)))
    F += [(k, k + 2, k + 1), (k, k + 3, k + 2)] + [(k + 3 * r + a, k + 3 * r + a + 1, k + 3 * r + a + 4, k + 3 * r + a + 3) for r in (0, 1) for a in (1, 2)] + [(k + 7, k + 8, k + 10), (k + 8, k + 9, k + 10)]


def foliage(h, name, V, F, mat):
    ob = h.mesh(name, V, F, mat)
    ob["hard"] = True
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def leaves(h, name, at, size, mat, count=120, leaf=0.16, seed=1, broad=.3):
    """A bush, a hedge or a bunch of petals: leaves filling a rounded space of size (x, y, z) around at."""
    r, V, F = random.Random(seed), [], []
    for _ in range(count):
        a, u, k = r.uniform(0, 2 * math.pi), r.uniform(-1, 1), r.uniform(0.55, 1)
        c = math.sqrt(1 - u * u)
        d = (c * math.cos(a), c * math.sin(a), u)
        l = leaf * r.uniform(.7, 1.3)
        leaf_at(V, F, [at[i] + d[i] * k * size[i] / 2 for i in range(3)], (d[0] + r.uniform(-.5, .5), d[1] + r.uniform(-.5, .5), r.uniform(-.5, .5)), l, l * broad * 2, r.uniform(.1, .5))
    return foliage(h, name, V, F, mat)


def potted(h, name, at, pot, pot_r, pot_h, size, leaf_mat, count=130, leaf=.16, stems=5, seed=1, broad=.3):
    """A plant in a pot: stems that branch out of the soil, leaves along them. size: how wide, deep and tall the green is, above the pot."""
    from mathutils import Vector
    soil = h.mat("soil", (.03, .02, .012), .95)
    r, V, F, lines = random.Random(seed), [], [], []
    each = 9
    n = max(stems, round(count / each))
    for i in range(n):  # the tips of the stems fill the plant's outline evenly
        u, a = (i + .5) / n, i * 2.39996
        z = -.35 + 1.35 * u
        c = math.sqrt(max(.04, 1 - z * z)) * r.uniform(.75, 1)
        tip = Vector((size[0] / 2 * c * math.cos(a), size[1] / 2 * c * math.sin(a), pot_h + size[2] * (.35 + .65 * z) * r.uniform(.9, 1)))
        root = Vector((pot_r * .5 * math.cos(a), pot_r * .5 * math.sin(a), pot_h * .9))
        mid = Vector((tip.x * .35, tip.y * .35, max(tip.z, pot_h) * .62 + pot_h * .38 + size[2] * .08))
        P = [(1 - t) ** 2 * root + 2 * t * (1 - t) * mid + t * t * tip for t in [k / 8 for k in range(9)]]
        lines.append([tuple(p) for p in P])
        for k in range(each):
            t = .42 + .58 * k / (each - 1)
            j = min(7, int(t * 8))
            p, g = P[j].lerp(P[j + 1], t * 8 - j), (P[j + 1] - P[j]).normalized()
            side = g.cross(Vector((0, 0, 1)))
            side = (side if side.length > .05 else Vector((math.cos(a), math.sin(a), 0))).normalized()
            q = Vector((side.x, side.y, 0)) * (1 if k % 2 else -1)
            l = leaf * r.uniform(.7, 1.15) * (1 - .25 * (t > .95))
            leaf_at(V, F, p, g * (.5 + 1.4 * (k == each - 1)) + q * .9 + Vector((r.uniform(-.3, .3), r.uniform(-.3, .3), r.uniform(-.05, .5))), l, l * broad * 1.5, r.uniform(.15, .55))
    parts = [lathe(h, name + "_pot", [(pot_r * .68, 0), (pot_r * .95, pot_h * .82), (pot_r * 1.08, pot_h * .83), (pot_r * 1.08, pot_h), (pot_r * .9, pot_h), (pot_r * .88, pot_h * .9)], pot, 28),
             lathe(h, name + "_soil", [(pot_r * .88, pot_h * .85), (pot_r * .88, pot_h * .91)], soil),
             foliage(h, name + "_leaves", V, F, leaf_mat), h.tube(name + "_stems", lines, max(.003, leaf * .025), h.mat("stem", (.05, .07, .02), .8))]
    return whole(h, name, at, 0, parts)


def curtain(h, name, at, yaw, width, height, mat, folds=7, deep=.07, thick=.004):
    """A hanging curtain: pinched at the rail, deep folds that bend over themselves, wandering towards the hem. Its UVs are metres of cloth."""
    n, rows, r = folds * 12 + 1, 26, random.Random(name)
    way, big = [r.uniform(-1, 1) for _ in range(folds + 2)], [r.uniform(.7, 1.25) for _ in range(folds + 2)]
    mix = lambda q, a: q[int(a)] * (1 - a % 1) + q[int(a) + 1] * (a % 1)
    V, U = [], []
    for j in range(rows + 1):
        z = height * j / rows
        low = 1 - j / rows
        full = min(1, .45 + 4 * low)
        x0, y0, u = None, None, 0
        for i in range(n):
            a = i / (n - 1) * folds
            g = 2 * math.pi * (a + .20 * low * mix(way, a) + .05 * math.sin(5 * low + 3 * mix(way, a)))
            x = width * (a / folds - .5) * (1 + .06 * low) - .16 * width / folds * full * math.sin(2 * g)
            y = deep * full * mix(big, a) * math.sin(g) + .12 * deep * math.sin(2.7 * g + 4 * low)
            u += 0 if x0 is None else math.hypot(x - x0, y - y0)
            x0, y0 = x, y
            V.append((x, y, z + .010 * (j == 0) * math.sin(g)))
            U.append((u, z))
    F = [(j * n + i, j * n + i + 1, j * n + n + i + 1, j * n + n + i) for j in range(rows) for i in range(n - 1)]
    ob = h.mesh(name, V, F, mat)
    ob["hard"] = True
    uv = ob.data.uv_layers.new(name="cloth")
    for l in ob.data.loops:
        uv.data[l.index].uv = U[l.vertex_index]
    for p in ob.data.polygons:
        p.use_smooth = True
    s = ob.modifiers.new("thickness", "SOLIDIFY")
    s.thickness, s.offset = 2 * thick, 0
    ob.location, ob.rotation_euler = at, (0, 0, math.radians(yaw))
    return ob


def moulding(h, name, b, profile, mat):
    """A moulded slab round a thing's top, waist or foot: b = (x0, y0, x1, y1); profile: [(how far out, height)] from below."""
    V = [p for o, z in profile for p in ((b[0] - o, b[1] - o, z), (b[2] + o, b[1] - o, z), (b[2] + o, b[3], z), (b[0] - o, b[3], z))]
    n = len(profile)
    F = [(4 * k + i, 4 * k + (i + 1) % 4, 4 * k + 4 + (i + 1) % 4, 4 * k + 4 + i) for k in range(n - 1) for i in range(4)] + [(3, 2, 1, 0), tuple(range(4 * n - 4, 4 * n))]
    ob = h.mesh(name, V, F, mat)
    ob["hard"] = True
    return ob


CROWN = [(0, 0), (.012, .004), (.012, .016), (.018, .022), (.030, .030), (.050, .050), (.058, .062), (.058, .078), (.066, .082), (.066, .096)]
FOOT = [(.028, 0), (.028, .05), (.022, .062), (.012, .070), (.008, .082), (0, .088)]
EDGE = [(0, 0), (.010, .003), (.022, .012), (.026, .020), (.026, .030), (.018, .036)]


def raised(h, name, at, w, t, mat, field=None, rim=.07, deep=.022, arch=0.0):
    """A door or drawer front with a moulded, raised panel; at: its lower middle, on the face of the case (front towards -y).
    field: what the panel is made of when it is not the same; arch: how high the panel's top is bowed, metres."""
    n = 14

    def ring(inset, y, bow):
        a, top = w / 2 - inset, t - inset
        X = [a - 2 * a * i / n for i in range(n + 1)]
        c = lambda x: math.cos(math.pi * x / a) * .5 + .5 if a else 0  # shoulders, then a rounded head
        return [(at[0] - a, at[1] + y, at[2] + inset), (at[0] + a, at[1] + y, at[2] + inset)] + [(at[0] + x, at[1] + y, at[2] + top - bow * (1 - c(x))) for x in X]

    rim = min(rim, .3 * min(w, t))
    R = [(0, 0, 0), (0, -deep * .8, 0), (.004, -deep, 0), (rim - .012, -deep, arch), (rim - .008, -deep * 1.45, arch), (rim, -deep * 1.45, arch), (rim + .006, -deep * .35, arch), (rim + .012, -deep * .30, arch), (rim * 1.45 + .012, -deep * .95, arch)]
    V = [p for q in R for p in ring(*q)]
    m = n + 3
    F = [(k * m + i, k * m + (i + 1) % m, k * m + m + (i + 1) % m, k * m + m + i) for k in range(len(R) - 1) for i in range(m)]
    F += [tuple(range(len(V) - m, len(V))), tuple(range(m))[::-1]]
    ob = h.mesh(name, V, F, mat)
    ob["hard"] = True
    if field:
        ob.data.materials.append(field)
        for p in ob.data.polygons[(len(R) - 2) * m:-1]:
            p.material_index = 1
    return ob


def carving(h, name, at, w, t, mat, n=5):
    """A carved band on a board: scrolls curling to both sides of a leaf, n times; at: its middle, on the face (front towards -y)."""
    parts, u = [], w / n
    for i in range(n):
        x, y, z = at[0] - w / 2 + u * (i + .5), at[1], at[2]
        for s in (-1, 1):
            P = [(.04, -.42), (.20, -.10), (.36, .22), (.46, .02), (.38, -.12), (.31, .02)]
            parts.append(swept(h, f"{name}_s{i}{s}", [(x + s * a * u, y - .006, z + b * t) for a, b in P], [t * k for k in (.05, .09, .10, .08, .06, .04)], mat, 6, steps=3))
        for a in (-.9, 0, .9):
            parts.append(swept(h, f"{name}_l{i}{a}", [(x, y - .004, z - .36 * t), (x + .10 * u * a, y - .016, z + .06 * t), (x + .17 * u * a, y - .008, z + (.48 - .14 * abs(a)) * t)], [t * .04, t * .13, t * .02], mat, 6, flat=.6, steps=3))
    return joined(h, name, parts)


def handle(h, name, at, metal, w=.09):
    """A hanging handle on its two rosettes and a back plate; at: its middle, on the face (front towards -y)."""
    x, y, z = at
    R = [(x + s * w * .5 + .013 * math.cos(a), y - .004, z + .013 * math.sin(a)) for s in (-1, 1) for a in [k * math.pi / 5 for k in range(10)]]
    B = [(p[0], p[1] + d, p[2]) for d in (.004, -.004) for p in R]
    disc = h.mesh(name + "_rosettes", B, [f for s in (0, 10) for f in ([tuple(s + i for i in range(10))[::-1], tuple(20 + s + i for i in range(10))] + [(s + i, s + (i + 1) % 10, 20 + s + (i + 1) % 10, 20 + s + i) for i in range(10)])], metal)
    bow = swept(h, name + "_bow", [(x - w * .5, y - .012, z), (x - w * .46, y - .020, z - .022), (x, y - .022, z - .034), (x + w * .46, y - .020, z - .022), (x + w * .5, y - .012, z)], [.003, .004, .006, .004, .003], metal, 8, steps=4)
    return joined(h, name, [disc, bow])


def cabinet(h, name, at, yaw, w, d, tall, wood, metal, rows, field=None, top=CROWN, foot=FOOT, arch=0.0):
    """Any chest, cupboard or sideboard. at: the middle of its back on the floor. rows, from below: (share of the height, "drawers" or "doors", how many side by side)."""
    z0, z1 = foot[-1][1] if foot else 0, tall - (top[-1][1] if top else 0)
    a = w / 2
    parts = [h.box(name + "_case", (-a, -d, z0, a, 0, z1), wood)]
    parts += [moulding(h, f"{name}_{k}", (-a, -d, a, 0), [(o, z + q) for o, q in p], wood) for k, p, z in (("foot", foot, 0), ("top", top, z1)) if p]
    z, total, g = z0 + .012, sum(r[0] for r in rows), .010
    for i, (share, kind, n) in enumerate(rows):
        t, u = (z1 - z0 - .024) * share / total, (w - .03) / n
        for k in range(n):
            x = -a + .015 + u * (k + .5)
            door = kind == "doors"
            parts.append(raised(h, f"{name}_{kind[:-1]}{i}{k}", (x, -d, z + g / 2), u - g, t - g, wood, field, .065 if door else .028, .022, arch if door else 0))
            if door:
                s = (1 if k % 2 == 0 else -1) if n > 1 else 1
                parts.append(handle(h, f"{name}_handle{i}{k}", (x + s * (u / 2 - .035), -d - .022, z + t * .5), metal, .03))
            else:
                for j, q in enumerate((-.28, .28) if u > .55 else (0,)):
                    parts.append(handle(h, f"{name}_handle{i}{k}{j}", (x + q * u, -d - .021, z + t * .58), metal))
        z += t
    return whole(h, name, at, yaw, parts)


def picture(h, name, at, yaw, w, t, frame, inside, rim=.06, mount=None):
    """A framed picture; at: the middle of its back, on the wall."""
    a, b = w / 2, t / 2
    parts = [h.boxes(name + "_frame", [(-a, -.04, -b, a, 0, -b + rim), (-a, -.04, b - rim, a, 0, b), (-a, -.04, -b + rim, -a + rim, 0, b - rim), (a - rim, -.04, -b + rim, a, 0, b - rim)], frame, bevel=.005),
             h.box(name + "_sheet", (-a + rim, -.02, -b + rim, a - rim, -.002, b - rim), mount or inside)]
    if mount:
        parts.append(h.box(name + "_image", (-a + 2 * rim, -.024, -b + 2 * rim, a - 2 * rim, -.018, b - 2 * rim), inside))
    return whole(h, name, at, yaw, parts)


def mirror(h, name, at, yaw, w, t, frame, rim=.08):
    """A framed mirror that really shows the room (a plane probe in front of the glass)."""
    ob = picture(h, name, at, yaw, w, t, frame, h.mat("mirror_glass", (.75, .75, .74), .03, metal=1), rim)
    p = bpy.data.objects.new(name + "_probe", bpy.data.lightprobes.new(name + "_probe", "PLANE"))
    h.col.objects.link(p)
    p.parent = ob
    p.location, p.rotation_euler, p.scale = (0, -.03, 0), (math.pi / 2, 0, 0), (w / 2, t / 2, 1)
    p.data.influence_distance = .3
    return ob


def chair(h, name, at, yaw, wood, seat, w=.56, d=.5, sit=.46, tall=1.05, arms=True):
    a, b, l = w / 2, d / 2, .024
    legs = [(x - l, y - l, 0, x + l, y + l, sit if y < 0 else tall - .06) for x in (-a + l, a - l) for y in (-b + l, b - l)]
    bars = [(-a, b - .05, tall - .1, a, b, tall), (-.09, b - .04, sit, .09, b - .01, tall - .08), (-a, b - .045, sit + .1, a, b - .005, sit + .15), (-a, -b, sit - .07, a, b, sit)]
    if arms:
        bars += [(s - .02, -b + .06, sit + .2, s + .02, b, sit + .24) for s in (-a + .02, a - .02)] + [(s - .016, -b + .08, sit, s + .016, -b + .11, sit + .2) for s in (-a + .02, a - .02)]
    return whole(h, name, at, yaw, [h.boxes(name + "_frame", legs + bars, wood, bevel=.008), h.box(name + "_seat", (-a + .03, -b + .02, sit, a - .03, b - .05, sit + .05), seat, bevel=.02)])


def carved_chair(h, name, at, yaw, wood, seat, w=.60, d=.52, sit=.45, tall=1.08):
    """An old armchair: bent legs, curved arms, a vase-shaped board in the back."""
    a, b = w / 2, d / 2
    S, parts = (lambda k, p, r, **q: swept(h, f"{name}_{k}", p, r, wood, 8, **q)), []
    for s in (-1, 1):
        parts += [S("l", [(s * (a - .04), -b + .04, sit - .02), (s * (a + .005), -b - .01, sit - .12), (s * (a - .05), -b + .05, .14), (s * (a - .01), -b, .015)], [.035, .032, .015, .028]),
                  S("b", [(s * (a - .05), b + .07, .015), (s * (a - .05), b, sit * .6), (s * (a - .05), b - .01, sit + .15), (s * (a - .09), b + .06, tall - .14), (s * (a - .12), b + .09, tall - .02)], [.02, .022, .022, .018, .02]),
                  S("a", [(s * (a - .05), b - .01, sit + .24), (s * (a + .01), 0, sit + .25), (s * (a + .01), -b + .12, sit + .22), (s * (a + .03), -b + .07, sit + .16)], [.016, .020, .022, .018]),
                  S("u", [(s * (a - .02), -b + .16, sit - .02), (s * (a + .015), -b + .20, sit + .10), (s * (a + .005), -b + .13, sit + .21)], [.018, .015, .016])]
    parts.append(S("t", [(-a + .10, b + .085, tall - .04), (-a * .45, b + .10, tall - .01), (0, b + .10, tall + .025), (a * .45, b + .10, tall - .01), (a - .10, b + .085, tall - .04)], [.018, .026, .032, .026, .018], flat=.6))
    prof = [(.05, sit + .02), (.045, sit + .10), (.085, sit + .26), (.05, sit + .40), (.075, tall - .10), (.09, tall - .02)]
    back = lambda z: b - .012 + .10 * ((z - sit) / (tall - sit)) ** 1.6
    n = len(prof)
    V = [(x * s, back(z) + y, z) for y in (-.009, .009) for s in (-1, 1) for x, z in prof]
    F = [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)] + [(2 * n + i + 1, 3 * n + i + 1, 3 * n + i, 2 * n + i) for i in range(n - 1)]
    F += [(i + 1, 2 * n + i + 1, 2 * n + i, i) for i in range(n - 1)] + [(n + i, 3 * n + i, 3 * n + i + 1, n + i + 1) for i in range(n - 1)] + [(0, 2 * n, 3 * n, n), (n - 1, 2 * n - 1, 4 * n - 1, 3 * n - 1)]
    parts.append(h.mesh(name + "_v", V, F, wood))
    return whole(h, name, at, yaw, [joined(h, name + "_frame", parts), h.box(name + "_rail", (-a + .01, -b + .01, sit - .08, a - .01, b, sit), wood, bevel=.015),
                                    h.box(name + "_seat", (-a + .03, -b + .03, sit - .005, a - .03, b - .03, sit + .055), seat, bevel=.025)])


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
    pane = h.box(name + "_glass", (-a + .05, -.004, z0, a - .05, .004, tall - .05), glass)
    pane.visible_shadow = False  # light comes through without grain
    return whole(h, name, at, yaw, [h.boxes(name + "_frame", B, frame), pane])


def wall_light(h, name, at, yaw, arms, metal, shade, power=12, colour=(1, .72, .42), drops=None):
    """A wall lamp with candle shades; arms: [(sideways, out, up)] of each shade."""
    parts = [lathe(h, name + "_plate", [(.05, -.1), (.06, 0), (.03, .12)], metal, 10)]
    parts.append(h.tube(name + "_arms", [[(0, 0, 0), (x * .6, -y, -.06), (x, -y, z)] for x, y, z in arms], .008, metal))
    if drops:  # strings of glass beads between and under the arms
        B, q = [], [(0, 0, .10)] + [(x, -y, z) for x, y, z in arms]
        for k in range(len(q)):
            for m in range(k + 1, len(q)):
                B += [tuple(q[k][i] + (q[m][i] - q[k][i]) * t / 9 - (i == 2) * .36 * (t / 9) * (1 - t / 9) for i in range(3)) for t in range(1, 9)]
            B += [(q[k][0], q[k][1], q[k][2] - .03 - .022 * t) for t in range(4)]
        o = [(0, 0, 1), (1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, -1)]
        parts.append(h.mesh(name + "_drops", [tuple(p[i] + .009 * v[i] for i in range(3)) for p in B for v in o],
                            [(6 * k + a, 6 * k + b, 6 * k + c) for k in range(len(B)) for a, b, c in ((0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4))], drops))
        parts[-1]["hard"] = True
    for i, (x, y, z) in enumerate(arms):
        parts.append(lathe(h, f"{name}_shade{i}", [(.055, z + .04), (.035, z + .14)], shade, 12, (x, -y, 0)))
        li = bpy.data.lights.new(f"{name}_light{i}", "POINT")
        li.energy, li.color, li.shadow_soft_size = power, colour, .06
        o = bpy.data.objects.new(li.name, li)
        o.location = (x, -y - .09, z + .12)
        h.col.objects.link(o)
        parts.append(o)
    return whole(h, name, at, yaw, parts)


def lamp(h, name, at, size, power, colour=(1, .9, .78), aim=(0, 0, -1), only=None):
    """A soft area light (size in metres) shining along aim. only: name beginnings of what it lights, as a studio lights its back wall
    without touching the actors; it has no shadow then."""
    from mathutils import Vector
    li = bpy.data.lights.new(name, "AREA")
    li.energy, li.color, li.size = power, colour, size
    o = bpy.data.objects.new(name, li)
    o.location, o.rotation_euler = at, Vector(aim).to_track_quat("-Z", "Y").to_euler()
    h.col.objects.link(o)
    o.parent = h.root
    if only:
        o["only"], li.use_shadow = list(only), False
    return o


def pediment(h, name, at, yaw, w, rise, deep, mat, gap=.12):
    """The broken, curved top of a tall cabinet: two waves that rise to a rosette on either side of the middle, a mould along them."""
    parts, n = [], 16
    for i, s in enumerate((-1, 1)):
        u = [k / n for k in range(n + 1)]
        C = [(s * (w / 2 - (w / 2 - gap) * t), rise * (.16 + .84 * t * t * (3 - 2 * t))) for t in u]
        V = [(x, y, z) for y in (-deep / 2, deep / 2) for lo in (0, 1) for x, z in ((x, z if lo else 0) for x, z in C)]
        m = n + 1
        F = [f for k in range(n) for f in ((k, k + 1, m + k + 1, m + k), (2 * m + k + 1, 2 * m + k, 3 * m + k, 3 * m + k + 1), (m + k, m + k + 1, 3 * m + k + 1, 3 * m + k))]
        F += [(0, m, 3 * m, 2 * m), (n, 2 * m + n, 3 * m + n, m + n)]
        parts.append(h.mesh(f"{name}_board{i}", V, F if s > 0 else [f[::-1] for f in F], mat))
        parts.append(swept(h, f"{name}_mould{i}", [(x, -deep / 2, z) for x, z in C[::2]], [.022] * len(C[::2]), mat, 8))
        rose = lathe(h, f"{name}_rosette{i}", [(.052, 0), (.055, .02), (.035, .032), (.02, .03), (.004, .045)], mat, 16)
        rose.rotation_euler, rose.location = (math.pi / 2, 0, 0), (s * gap, -deep / 2, rise - .03)
        parts.append(rose)
    parts.append(h.box(f"{name}_block", (-gap * .45, -deep / 2, 0, gap * .45, deep / 2, rise * .55), mat, bevel=.008))
    parts.append(lathe(h, f"{name}_finial", [(.03, 0), (.045, .05), (.02, .09), (.028, .12), (.005, .18)], mat, 12, (0, 0, rise * .55)))
    return whole(h, name, at, yaw, parts)


def scatter(h, name, area, z, n, mats, seed=1, tall=.3, keep=()):
    """n small things standing about on a table, mantel or shelf. area (x0, y0, x1, y1); mats: dark, metal, china, paper and colours;
    keep: places already taken (x, y, radius)."""
    r, taken = random.Random(seed), list(keep)
    kinds = ["books", "box", "bowl", "vase", "frame", "jar", "figure", "papers", "dish"]
    r.shuffle(kinds)
    out, k = [], 0
    for i in range(n * 8):
        if k == n:
            break
        what = kinds[k % len(kinds)]
        R = {"books": .12, "papers": .12, "bowl": .08, "frame": .08, "dish": .06}.get(what, .055)
        if min(area[2] - area[0], area[3] - area[1]) < 2 * R:
            R = min(area[2] - area[0], area[3] - area[1]) / 2 - .001
        x, y = r.uniform(area[0] + R, area[2] - R), r.uniform(area[1] + R, area[3] - R)
        if any(math.hypot(x - a, y - b) < R + c for a, b, c in taken):
            continue
        taken.append((x, y, R))
        m, g, f = r.choice(mats), f"{name}_{what}{k}", R / .08
        t = min(tall, {"vase": r.uniform(.14, .24), "jar": r.uniform(.07, .12), "figure": r.uniform(.12, .2)}.get(what, .2))
        if what == "books":
            parts, b = [], 0
            for j in range(r.randint(2, 3)):
                w, d, e = R * r.uniform(1.1, 1.5), R * r.uniform(.8, 1.1), r.uniform(.018, .035)
                o = h.box(f"{g}_{j}", (-w / 2, -d / 2, b, w / 2, d / 2, b + e), mats[(k + j) % len(mats)], bevel=.002)
                o.rotation_euler = (0, 0, r.uniform(-.2, .2))
                parts, b = parts + [o], b + e
        elif what in ("box", "papers"):
            parts = [h.box(g + "_b", (-R, -.6 * R, 0, R, .6 * R, .004 if what == "papers" else R * .7), m, bevel=.003 if what == "box" else 0)]
            if what == "box":
                parts.append(h.box(g + "_lid", (-R * 1.04, -.64 * R, R * .7, R * 1.04, .64 * R, R * .95), m, bevel=.004))
        elif what == "frame":
            out.append(picture(h, g, (x, y, z + .08), r.uniform(-35, 35), .12, .16, m, mats[k % len(mats)], .015))
            out[-1].rotation_euler[0] = -.15
            k += 1
            continue
        else:
            prof = {"bowl": [(.04, 0), (.025, .012), (.06, .035), (.075, .06), (.068, .06), (.03, .02)], "dish": [(.03, 0), (.055, .01), (.058, .014), (.03, .008)],
                    "vase": [(.028, 0), (.05, t * .3), (.042, t * .6), (.018, t * .8), (.028, t)], "jar": [(.035, 0), (.045, t * .3), (.04, t * .7), (.03, t * .75), (.032, t * .8), (.008, t * .95), (.012, t)],
                    "figure": [(.035, 0), (.03, .012), (.016, .02), (.026, t * .35), (.015, t * .6), (.02, t * .7), (.016, t * .85), (.004, t)]}[what]
            parts = [lathe(h, g + "_b", [(a * min(1, f * 1.4), b) for a, b in prof], m, 16)]
        out.append(whole(h, g, (x, y, z), r.uniform(0, 360), parts))
        k += 1
    return out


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
