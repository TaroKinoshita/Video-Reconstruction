"""Estate steps up to a walkway, slab block on the left, tower ahead. Built upright (gravity axes: x right, y ahead, z up,
origin = first camera) under h.root; the measured world itself is tilted by the first camera's pitch."""
import math
import random
from collections import defaultdict

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

G = np.array([[0.99998177, 0.0, -0.00603879], [-0.00370743, 0.78935505, -0.61392578], [0.00476675, 0.61393697, 0.78934065]])
R = random.Random(5)
GIRL, BOY = [(45, 212)], [(121, 164), (214, 248)]  # frames in which the film shows them (their tracks jump outside)


class Set:
    def __init__(s, h):
        s.h, s.b = h, defaultdict(list)

    def add(s, mat, x0, y0, z0, x1, y1, z1):
        s.b[mat].append((min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1)))

    def flush(s, name, mats, bevel=0.0):
        for k, v in s.b.items():
            s.h.boxes(f"{name}_{k}", v, mats[k], bevel=bevel)
        s.b.clear()


def show(h, ob, spans):
    a = h.slots[0][0]
    for attr in ("hide_render", "hide_viewport"):
        for f, v in [(0, True), (a, True)] + [x for lo, hi in spans for x in ((a + lo, False), (a + hi + 1, True))]:
            setattr(ob, attr, v)
            ob.keyframe_insert(attr, frame=f)


# ---------------------------------------------------------------- materials
def tools(m):
    nt = m.node_tree
    return nt.nodes["Principled BSDF"], (lambda t: nt.nodes.new("ShaderNode" + t)), nt.links.new


def remap(N, L, src, a, b, c, d):
    r = N("MapRange")
    for k, v in zip(("From Min", "From Max", "To Min", "To Max"), (a, b, c, d)):
        r.inputs[k].default_value = v
    L(src, r.inputs["Value"])
    return r.outputs[0]


def noise(N, L, co, scale, detail=6):
    mp, no = N("Mapping"), N("TexNoise")
    mp.inputs["Scale"].default_value = scale
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Roughness"].default_value = 1, detail, .62
    L(co, mp.inputs[0])
    L(mp.outputs[0], no.inputs["Vector"])
    return no.outputs["Fac"]


def scaled(N, L, col, *fac):
    for f in fac:
        s = N("VectorMath")
        s.operation = "SCALE"
        L(col, s.inputs[0])
        L(f, s.inputs["Scale"])
        col = s.outputs[0]
    return col


def pebble(h, name, pal, scale=62, dark=0.55, bump=0.6, streak=True):
    """Exposed aggregate: one colour per pebble, dirt running down."""
    m = h.mat(name, pal[1], 0.9, spec=0.2)
    b, N, L = tools(m)
    co = N("TexCoord").outputs["Object"]
    vo, sep, ra = N("TexVoronoi"), N("SeparateColor"), N("ValToRGB")
    vo.inputs["Scale"].default_value = scale
    L(co, vo.inputs["Vector"])
    L(vo.outputs["Color"], sep.inputs[0])
    ra.color_ramp.interpolation = "CONSTANT"
    e = ra.color_ramp.elements
    while len(e) < len(pal):
        e.new(0.5)
    for i, (p, c) in enumerate(zip((0, .22, .5, .74, .9), pal)):
        e[i].position = p
        e[i].color = (*c, 1)
    L(sep.outputs[0], ra.inputs[0])
    mortar = remap(N, L, vo.outputs["Distance"], .3, .9, 1.12, .6)
    dirt = remap(N, L, noise(N, L, co, (3, 3, .45 if streak else 3)), .35, .62, dark, 1.1)
    L(scaled(N, L, ra.outputs[0], mortar, dirt), b.inputs["Base Color"])
    bu = N("Bump")
    bu.invert = True
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = bump, 0.01
    L(vo.outputs["Distance"], bu.inputs["Height"])
    L(bu.outputs[0], b.inputs["Normal"])
    return m


def stained(h, name, rgb, rgb2, scale=(2, 2, 2), lo=.4, hi=.62, bump=0.0, fine=0.25):
    """Concrete: two tones mixed by a stretched noise, with fine grain."""
    m = h.mat(name, rgb, 0.9, spec=0.2)
    b, N, L = tools(m)
    co = N("TexCoord").outputs["Object"]
    f, mx = noise(N, L, co, scale, 10), N("Mix")
    mx.data_type = "RGBA"
    mx.inputs[6].default_value, mx.inputs[7].default_value = (*rgb, 1), (*rgb2, 1)
    L(remap(N, L, f, lo, hi, 0, 1), mx.inputs["Factor"])
    k = max(scale) * 22
    L(scaled(N, L, mx.outputs[2], remap(N, L, noise(N, L, co, (k, k, k), 3), .3, .7, 1 - fine, 1 + fine)), b.inputs["Base Color"])
    if bump:
        bu = N("Bump")
        bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = bump, 0.02
        L(f, bu.inputs["Height"])
        L(bu.outputs[0], b.inputs["Normal"])
    return m


def materials(h):
    M, pal = {}, [(.09, .055, .028), (.30, .175, .08), (.43, .28, .14), (.50, .29, .11), (.80, .66, .46)]

    def sh(k):
        return [tuple(k * x for x in c) for c in pal]
    M["pebL"] = pebble(h, "pebL", sh(.85), 95, bump=.4)
    M["pebR"] = pebble(h, "pebR", [(.17, .085, .035), (.60, .32, .125), (.80, .48, .215), (.88, .44, .15), (1, .88, .6)], 80, dark=.32, bump=.4)
    M["pebF"] = pebble(h, "pebF", sh(1.2), 80, dark=.85, bump=.3)
    M["pebF2"] = pebble(h, "pebF2", sh(1.0), 90, dark=.7, bump=.3)
    M["pebpost"] = pebble(h, "pebpost", [(.10, .07, .045), (.27, .185, .11), (.38, .27, .17), (.42, .24, .11), (.72, .62, .48)], 85, dark=.65, bump=.5)
    M["pebnear"] = pebble(h, "pebnear", [(.06, .05, .045), (.15, .12, .09), (.25, .2, .15), (.2, .12, .06), (.4, .34, .28)], 70, dark=.3, bump=.3)
    M["pebcope"] = pebble(h, "pebcope", [(.12, .065, .05), (.28, .165, .12), (.38, .23, .165), (.28, .15, .11), (.60, .46, .37)], 110,
                          dark=.65, streak=False, bump=.2)
    M["bgal"] = pebble(h, "bgal", [(.22, .14, .085), (.31, .195, .11), (.39, .245, .14), (.41, .25, .13), (.5, .37, .25)], 14,
                       dark=.8, bump=.1)
    M["cope"] = stained(h, "cope", (.085, .062, .043), (.23, .175, .125), (5, 5, 5), bump=.3)
    M["copedark"] = stained(h, "copedark", (.035, .027, .02), (.085, .065, .048), (4, 4, 4), bump=.3)
    M["conc"] = stained(h, "conc", (.20, .155, .115), (.36, .285, .215), (6, 6, 6), bump=.3)
    M["step"] = stained(h, "step", (.045, .03, .02), (.44, .285, .18), (3.0, 2, 7), .38, .53, bump=.6, fine=.35)
    M["nose"] = stained(h, "nose", (.10, .065, .04), (.44, .30, .19), (6, 3, 3), .3, .55, bump=.5, fine=.3)
    M["stepdark"] = h.mat("stepdark", (.02, .014, .01))
    M["pave"] = stained(h, "pave", (.16, .13, .10), (.26, .22, .17))
    M["grass"] = stained(h, "grass", (.03, .07, .015), (.07, .13, .03))
    M["shaft"] = stained(h, "shaft", (.36, .225, .115), (.50, .33, .185), (.35, .35, .12), .3, .7, fine=.05)
    M["shaft2"] = stained(h, "shaft2", (.30, .225, .14), (.40, .31, .20), (.35, .35, .12), .3, .7, fine=.05)
    for n, c in dict(
            shaftd=(.17, .10, .055), line=(.27, .17, .09), slit=(.022, .022, .02), dark2=(.085, .055, .035), bridge=(.15, .095, .055),
            bridgel=(.24, .16, .10), pillar=(.36, .25, .15), pillard=(.24, .17, .11), slab=(.34, .25, .175), box=(.38, .29, .21),
            soffit=(.16, .14, .12), back=(.15, .105, .07), back2=(.22, .17, .12), brick=(.17, .085, .045), wood=(.10, .035, .016),
            white=(.85, .87, .87), rail=(.012, .014, .018), bwall=(.13, .08, .05), bconc=(.22, .15, .09), bconcl=(.33, .22, .125),
            beave=(.20, .135, .08), bpanel=(.68, .69, .72), bpil=(.075, .048, .033), bbeam=(.135, .085, .055), bbrick=(.22, .125, .07),
            bline=(.30, .22, .15), cl_white=(.7, .7, .72), cl_blue=(.08, .18, .38), cl_red=(.55, .03, .03), cl_redd=(.35, .06, .05),
            cl_green=(.05, .13, .05), cl_dark=(.03, .03, .035), cl_tan=(.45, .30, .18), cl_teal=(.03, .16, .16),
            cl_orange=(.70, .28, .06), cl_peach=(.66, .36, .20), cl_flag=(.03, .05, .25), dish=(.62, .64, .63), dishd=(.07, .09, .11),
            tyre=(.01, .01, .01), gum=(.20, .12, .05), yellow=(.70, .36, .02), bagdark=(.012, .02, .04), bagblue=(.012, .075, .20),
            bark=(.05, .035, .02)).items():
        if n[0] == "b" and n[:2] in ("bw", "bc", "be", "bp", "bb", "bl"):  # the block stands in the shade
            c = tuple(min(.9, x * k) for x, k in zip(c, (1.55, 1.45, 1.3)))
        M[n] = h.mat("m_" + n, c, .75, noise=0 if n in ("white", "rail") else .12, scale=.8)
    for n, c in dict(glassA=(.62, .74, .76), glassB=(.36, .47, .50), glassC=(.07, .10, .11), glassD=(.18, .28, .30)).items():
        M[n] = h.mat("m_" + n, c, .25, spec=.5)
    M["railblue"] = h.mat("railblue", (.012, .021, .026), .6, noise=.3, scale=14, spec=.15)
    M["lips"] = h.mat("lips", (.28, .07, .05), .5)
    M["hair"] = h.mat("hairm", (.016, .006, .0035), .8, noise=.5, scale=60, spec=.08)
    for n, c in dict(leafd=(.02, .062, .02), leafm=(.05, .125, .032), leafb=(.06, .17, .025)).items():
        M[n] = h.mat(n, c, .7, noise=.4, scale=2.5)
    return M


def light(h):
    h.sc.view_settings.view_transform = "Standard"
    h.sc.view_settings.exposure = .5
    w = bpy.data.worlds.new("Sky")
    h.sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    N, L = (lambda t: nt.nodes.new("ShaderNode" + t)), nt.links.new
    tc, cb, dots = N("TexCoord"), N("CombineXYZ"), []
    for i, row in enumerate(G):  # the direction in upright axes
        v = N("VectorMath")
        v.operation = "DOT_PRODUCT"
        v.inputs[1].default_value = row.tolist()
        L(tc.outputs["Generated"], v.inputs[0])
        L(v.outputs["Value"], cb.inputs[i])
        dots.append(v.outputs["Value"])

    def madd(x, k, y):
        n = N("Math")
        n.operation = "MULTIPLY_ADD"
        L(x, n.inputs[0])
        n.inputs[1].default_value = k
        if isinstance(y, float):
            n.inputs[2].default_value = y
        else:
            L(y, n.inputs[2])
        return n.outputs[0]
    # cloud: much near the horizon and to the right, little high on the left
    c = madd(noise(N, L, cb.outputs[0], (2.2, 2.2, 3.6), 7), 1.4, madd(dots[0], .6, madd(dots[2], -.95, .60)))
    ra = N("ValToRGB")
    e = ra.color_ramp.elements
    e[0].position, e[0].color = .40, (.19, .34, .52, 1)
    e[1].position, e[1].color = .92, (.70, .735, .745, 1)
    k = e.new(.68)
    k.color = (.43, .53, .62, 1)
    L(c, ra.inputs[0])
    bk, up = N("Mix"), N("Math")  # the ground is dark: soffits and recesses get little light
    bk.data_type = "RGBA"
    up.operation = "GREATER_THAN"
    up.inputs[1].default_value = -.02
    L(dots[2], up.inputs[0])
    L(up.outputs[0], bk.inputs["Factor"])
    bk.inputs[6].default_value = (.09, .07, .05, 1)
    L(ra.outputs[0], bk.inputs[7])
    L(bk.outputs[2], nt.nodes["Background"].inputs["Color"])
    ev = h.sc.eevee
    ev.use_raytracing = True
    ev.shadow_ray_count, ev.shadow_step_count = 3, 8
    ev.fast_gi_method = "GLOBAL_ILLUMINATION"
    ev.ray_tracing_options.trace_max_roughness = 0
    ev.fast_gi_distance = 0
    cd = h.cams[0].data
    cd.dof.use_dof, cd.dof.focus_distance, cd.dof.aperture_fstop = True, 9, 2.8
    li = bpy.data.lights.new("Sun", "SUN")
    li.energy, li.angle, li.color = 2.5, math.radians(9), (1, .92, .82)
    lo = bpy.data.objects.new("Sun", li)
    lo.rotation_euler = Vector((np.array([-.02, -.68, .73]) @ G).tolist()).to_track_quat("Z", "Y").to_euler()
    h.col.objects.link(lo)


# ---------------------------------------------------------------- tower and block
def window(s, x, z, w, hh, y, n=2):
    s.add("white", x, y - .04, z, x + w, y + .05, z + hh)
    p = w / n
    for i in range(n):
        s.add(R.choice(["glassA", "glassB", "glassC", "glassD"]), x + i * p + .09, y - .07, z + .1, x + (i + 1) * p - .05, y,
              z + hh * (.7 if i % 2 else .9))


def dish(h, M, p, r, to, mat="dish"):
    V = [(0, 0, 0)] + [(r * q * math.cos(2 * math.pi * i / 16), r * q * math.sin(2 * math.pi * i / 16), .22 * r * q * q)
                       for q in (.5, 1) for i in range(16)]
    F = [(0, 1 + i, 1 + (i + 1) % 16) for i in range(16)] + \
        [(1 + i, 17 + i, 17 + (i + 1) % 16, 1 + (i + 1) % 16) for i in range(16)]
    ob = h.mesh("dish", V, F, M[mat])
    ob.location = p
    ob.rotation_euler = Vector(to).to_track_quat("Z", "Y").to_euler()


def flag(h, M, x, y, z, w, hh):
    def poly(pts, mat, d):
        h.mesh("flag", [(x + a * w, y - d, z + b * hh) for a, b in pts], [tuple(range(len(pts)))], M[mat])
    poly([(0, 0), (1, 0), (1, 1), (0, 1)], "cl_flag", 0)
    for s, m, d in ((.09, "cl_white", .02), (.035, "cl_red", .03)):
        poly([(0, 0), (s, 0), (1, 1 - s), (1, 1), (1 - s, 1), (0, s)], m, d)
        poly([(1, 0), (1 - s, 0), (0, 1 - s), (0, 1), (s, 1), (1, s)], m, d + .005)
    for s, m, d in ((.17, "cl_white", .04), (.1, "cl_red", .05)):
        poly([(.5 - s, 0), (.5 + s, 0), (.5 + s, 1), (.5 - s, 1)], m, d)
        poly([(0, .5 - s), (1, .5 - s), (1, .5 + s), (0, .5 + s)], m, d + .002)


def tower(h, M):
    s, Y, P, Z1 = Set(h), 62.0, 8.42, 92
    z0 = 22.1 - 3 * P
    cols = [3.0, 9.97, 17.1, 24.1, 31.1, 37.8]
    s.add("shaft", -11.8, Y, -6, -4.9, Y + 7, Z1)  # lift shaft, with its slit windows
    s.add("shaftd", -4.95, Y + .5, -6, -4.55, Y + 7, Z1)
    for k in range(-9, 28):
        for x, o in ((-8.0, 21.16), (-7.15, 21.85), (-6.2, 22.45)):
            z = o + 2.54 * k
            s.add("slit", x - .13, Y - .015, z - .75, x + .13, Y + .02, z + .75)
            s.add("shaftd", x - .17, Y - .03, z - .8, x - .13, Y, z + .8)
        if k % 3 == 0:
            z = 21.2 + 7.62 * k / 3
            s.add("slit", -10.3, Y - .015, z - .8, -10.0, Y + .02, z + .8)
        s.add("line", -11.8, Y - .01, 20.4 + 2.54 * k, -4.95, Y, 20.45 + 2.54 * k)
    s.add("dark2", -14.2, Y - 1, 79.3, -9, Y + 7, 96)
    for z in (46.3, 32.2):
        s.add("slit", -4.9, Y - .4, z - .4, -3.9, Y + .6, z + .1)
    for k in range(-3, 11):  # bridges
        z = 21.3 + 7.12 * k
        s.add("bridge", -4.7, Y + 1, z, 2.1, Y + 3.5, z + 2.0)
        s.add("bridgel", -4.7, Y + .95, z + 1.85, 2.1, Y + 3.5, z + 2.1)
        s.add("slit", -4.3, Y + .97, z + 1.45, -2.1, Y + 1.1, z + 1.8)
        s.add("slit", -.4, Y + .97, z + 1.45, 1.8, Y + 1.1, z + 1.8)
        s.add("white", -2.0, Y + .93, z + .65, -.6, Y + 1.1, z + 2.0)
        s.add("glassA", -1.88, Y + .9, z + 1.1, -.72, Y + 1.0, z + 1.9)
    s.add("pillar", 2.0, Y - .1, -6, 3.05, Y + 9, Z1)  # the flats: frame
    s.add("back", 3.0, Y + 1.3, -6, 37.8, Y + 9, Z1)
    for i, x in enumerate(cols[1:-1]):
        w = .30 if i % 2 == 0 else .16
        s.add("pillard", x - w, Y - .06, -6, x + w, Y + 2, Z1)
    for k in range(11):
        zb = z0 + P * k
        for zz in (zb, zb + 5.35):
            s.add("slab", 3.0, Y - .08, zz - .30, 37.8, Y + 2, zz)
            s.add("soffit", 3.0, Y + .12, zz - .33, 37.8, Y + 2, zz - .29)
            s.add("rail", 3.0, Y + .02, zz + .98, 37.8, Y + .07, zz + 1.06)
            s.add("rail", 3.0, Y + .02, zz + .52, 37.8, Y + .06, zz + .55)
            for b in range(5):
                a, c = cols[b] + .3, cols[b + 1] - .3
                for q in np.arange(a, c, 1.15):
                    s.add("rail", q, Y + .02, zz, q + .05, Y + .06, zz + 1.0)
                wide, first = (c - a) * .52, b % 2 == 0  # recessed front: white glazing with a brick piece
                window(s, a if first else c - wide, zz + .2, wide, 2.3, Y + 1.25, 4)
                window(s, (c - 2.1) if first else a + .1, zz + .5, 1.9, 1.9, Y + 1.25, 2)
                x = (c - 2.8) if first else a + 1.8
                s.add(R.choice(["brick", "brick", "back2"]), x, Y + 1.2, zz, x + .7, Y + 1.35, zz + 2.4)
                for _ in range(R.randint(2, 5)):  # what people keep on a balcony
                    q = R.uniform(a, c - .8)
                    s.add(R.choice(["cl_white", "cl_white", "cl_blue", "cl_red", "cl_green", "cl_dark", "cl_dark", "cl_tan"]),
                          q, Y + .25, zz, q + R.uniform(.25, .9), Y + .5, zz + R.uniform(.4, 1.1))
                if R.random() < .14:
                    q = R.uniform(a, c - 2.4)
                    s.add(R.choice(["cl_tan", "cl_redd", "cl_teal", "cl_white"]), q, Y, zz + .08, q + R.uniform(1.2, 2.4), Y + .03, zz + .98)
        zm = zb + 2.65  # middle storey: balcony boxes, window, timber panel (mirrored bay by bay)
        for b in range(5):
            a, c = cols[b], cols[b + 1]
            box, win, wood = ((a, a + 3.6), a + 3.75, (a + 5.55, c - .25)) if b % 2 == 0 else ((c - 3.75, c), a + 1.0, (a + .3, a + .9))
            s.add("slab", a, Y + 1.3, zm - .3, c, Y + 2, zm)
            s.add("box", box[0], Y - .05, zm - .15, box[1], Y + 1.2, zm + .55)
            s.add("rail", box[0], Y, zm + 1.12, box[1], Y + .05, zm + 1.2)
            s.add("cl_dark", box[0] + .4, Y + .4, zm + .72, box[0] + R.uniform(1, 2.6), Y + .7, zm + R.uniform(.9, 1.2))
            window(s, box[0] + .2, zm + .3, 3.1, 2.0, Y + 1.25, 4)
            window(s, win, zm + .05, 1.75, 2.15, Y + .7, 2)
            s.add("brick", win - .1, Y + .72, zm - .3, win + 1.85, Y + 1.9, zm + 2.4)
            s.add("wood", wood[0], Y + .7, zm - .1, wood[1], Y + 1.9, zm + 2.4)
    for x in (5.5, 12.8, 20.0, 27.2, 33.7):
        s.add("box", x, Y - .6, 66.1, x + 2.3, Y + 1.5, 68.4)
    for x0, x1, z, m in ((3.1, 9.6, 30.55, "cl_peach"), (31.3, 34.9, 44.65, "cl_orange"), (34.6, 37.6, 52.9, "cl_orange"),
                         (24.5, 26.9, 38.9, "cl_red"), (13.0, 16.6, 44.65, "cl_redd"), (24.4, 27.4, 36.1, "cl_teal")):
        s.add(m, x0, Y - .04, z, x1, Y + .03, z + 1.0)
    s.add("shaft2", 37.8, Y - 1.2, -6, 42.3, Y + 9, Z1)  # right end: lighter concrete, one window and one dark balcony a floor
    s.add("shaft2", 47.3, Y - 1.2, -6, 47.8, Y + 9, Z1)
    s.add("slit", 42.3, Y - .5, -6, 47.3, Y + 9, Z1)
    for k in range(-9, 26):
        z = 39.9 + 2.8 * k
        s.add("shaft2", 42.3, Y - 1.2, z - 1.0, 47.3, Y - .45, z + .35)
        window(s, 39.7, z - .5, 2.1, 1.35, Y - 1.22, 2)
        s.add("line", 37.8, Y - 1.215, z - 1.0, 42.3, Y - 1.1, z - .95)
    s.flush("tower", M)
    for x, z in ((4.95, 37.6), (11.8, 26.3), (16.0, 23.6), (15.3, 43.2), (8.6, 46.2), (3.6, 63.8), (10.0, 57.7), (28, 61.8)):
        dish(h, M, (x, Y - .3, z), .5, (-.5, -1, .5))
    flag(h, M, 10.75, Y - .12, 30.6, 1.35, .98)
    flag(h, M, 10.6, Y - .12, 27.3, 1.5, 1.35)


def block(h, M):
    """The long block on the left, in (along, out, up): out = towards the steps."""
    s, X, y0, y1 = Set(h), -12.5, -22.0, 55.4

    def a(m, p0, o0, z0, p1, o1, z1):
        s.add(m, X + o0, p0, z0, X + o1, p1, z1)

    def win(y, z, w, hh, o):
        a("white", y, o - .05, z, y + w, o + .04, z + hh)
        g = R.choice(["glassD", "glassB", "glassD", "glassC"])
        a(g, y + .07, o, z + .42, y + w - .07, o + .06, z + hh - .32)
        a("glassC", y + .07, o, z + hh - .25, y + w - .07, o + .06, z + hh - .07)
        a("glassC", y + .07, o, z + .07, y + w - .07, o + .06, z + .33)
    a("bwall", y0, -9, -3, y1, -.25, 22.0)
    a("bconc", y1 - .2, -9, -3, y1 + .4, .75, 22.9)
    a("beave", y0, -9, 22.05, y1 + .4, .78, 22.35)
    a("bconcl", y0, -.3, 20.8, y1, .05, 22.1)
    for k in range(-6, 6):
        y = 22.4 + 6.4 * k
        if y + 6.2 > y1:
            continue
        for z, hh in ((3.1, 1.6), (5.5, 1.8), (10.75, 1.6), (13.1, 1.8), (18.6, 1.45)):
            a("bpanel", y + .3, -.3, z, y + 6.1, -.02, z + hh)
            for q in (.5, 1.6, 3.35, 4.45):
                win(y + q, z + .02, .95, hh - .05, 0)
        a("bpil", y - .32, -.3, -3, y + .3, .06, 15.1)
        a("bpil", y - .25, -.3, 18.4, y + .25, .04, 20.8)
        a("bbeam", y - .25, -.2, 14.6, y + .25, .95, 15.35)
        for q in (-.2, .6):
            a("bbeam", y + q, -.2, 21.3, y + q + .2, .7, 22.1)
    a("bbrick", y0, -.3, 12.35, y1, .0, 13.1)
    a("bbeam", y0, -.3, 10.1, y1, .12, 10.72)
    a("bbrick", y0, -.3, 4.75, y1, .0, 5.5)
    a("bconc", y0, -.3, -3, y1, .1, 3.1)
    for d in (0, -7.55):  # access galleries standing out
        a("bgal", y0, -.2, 15.05 + d, y1, .78, 16.65 + d)
        a("slit", y0, -.2, 16.6 + d, y1, .74, 17.0 + d)
        a("bbeam", y0, -.2, 16.98 + d, y1, .8, 17.65 + d)
        a("bline", y0, .77, 15.42 + d, y1, .81, 15.48 + d)
        for k in range(-3, 3):
            for q in (22.0 + 13.0 * k, 25.0 + 13.0 * k):
                a("white", q - .05, .7, 15.35 + d, q + 1.45, .82, 17.0 + d)
                a("glassD", q + .05, .75, 15.95 + d, q + 1.35, .86, 16.9 + d)
                a("glassC", q + .05, .75, 15.42 + d, q + 1.35, .86, 15.8 + d)
    s.flush("block", M)
    for p, r, m in (((.55, 28.2, 12.1), .62, "dishd"), ((.55, 27.6, 11.4), .55, "dishd"), ((.6, 34.2, 19.0), .6, "dish"),
                    ((.6, 18.4, 19.3), .6, "dishd")):
        dish(h, M, (X + p[0], p[1], p[2]), r, (.8, -.7, .4), m)


# ---------------------------------------------------------------- steps and walls
def strip(h, name, prof, x0, x1, lo, hi, mat, bevel=0.0):
    """Solid along y between x0 and x1: from z = lo (or profile + lo when lo > -1) to profile + hi; prof = [(y, z)]."""
    V, F = [], []
    for y, z in prof:
        b = z + lo if lo > -1 else lo
        V += [(x0, y, b), (x1, y, b), (x1, y, z + hi), (x0, y, z + hi)]
    for k in range(0, 4 * (len(prof) - 1), 4):
        F += [(k + a, k + b, k + 4 + b, k + 4 + a) for a, b in ((0, 1), (1, 2), (2, 3), (3, 0))]
    n = 4 * (len(prof) - 1)
    ob = h.mesh(name, V, F + [(3, 2, 1, 0), (n, n + 1, n + 2, n + 3)], mat)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    if bevel:
        m = ob.modifiers.new("bevel", "BEVEL")
        m.width, m.segments = bevel, 2
    return ob


def cap(h, x0, y0, x1, y1, z, t, mat, base=.05):
    """Post cap: a short block with a low pyramid."""
    V = [(x, y, q) for q in (z, z + base) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))] + [((x0 + x1) / 2, (y0 + y1) / 2, z + t)]
    h.mesh("cap", V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 8), (5, 6, 8), (6, 7, 8), (7, 4, 8), (3, 2, 1, 0)], mat)


def steps(h, M):
    s, L, Q = Set(h), -.5, 1.29
    for i in range(16):  # lower flight (down towards the camera), landing, upper flight, walkway
        s.add("step", L - .1, 6.95 - .25 * (i + 1), -4, Q, 6.95 - .25 * i + .3, .478 - .175 * (i + 1))
    s.add("step", L - .1, 6.95, -4, Q, 9, .478)
    for i in range(8):
        s.add("step", L, 10.141 - .22 * i, -1, Q, 10.9, 1.811 - .165 * i)
        if i:
            z, y = 1.811 - .165 * i, 10.141 - .22 * i
            s.add("stepdark", L, y + .215, z - .002, Q, y + .222, z + .022)
    s.flush("steps", M, bevel=.014)
    for i in range(8):
        s.add("nose", L, 10.121 - .22 * i, 1.811 - .165 * i - .022, Q, 10.3 - .22 * i, 1.815 - .165 * i)
    for i in range(16):
        s.add("nose", L - .1, 6.93 - .25 * i, .478 - .175 * i - .022, Q, 7.1 - .25 * i, .482 - .175 * i)
    s.flush("nose", M, bevel=.012)
    s.add("pave", -14, 10.86, -1, 12, 13.4, 1.8)
    s.flush("walk", M)
    lp = [(4.85, .37), (6.86, 1.66), (8.15, 1.70), (10.1, 2.82), (10.62, 2.82)]  # left parapet drops with the lower flight
    strip(h, "wallL", lp, -.82, L, -4, 0, M["pebL"])
    strip(h, "copL", lp[:2], -.87, L + .05, -.01, .065, M["cope"], .012)
    strip(h, "copL2", lp[1:3], -.87, L + .06, -.01, .07, M["copedark"], .012)
    strip(h, "copL3", lp[2:], -.87, L + .04, -.01, .06, M["cope"], .012)
    cap(h, -.76, 6.72, L + .06, 7.02, 1.69, .33, M["conc"], .07)
    h.box("nearwall", (-1.0, -6, -4, -.62, 4.62, .39), M["pebnear"])  # level wall right beside the camera
    h.box("nearcope", (-1.12, -6, .385, -.41, 4.75, .45), M["pebcope"], bevel=.012)
    rp = [(4.55, 1.69), (8.13, 1.69), (10.45, 2.84), (10.62, 2.84)]  # right: level, then up with the stairs
    strip(h, "wallR", rp, Q, 1.75, -4, 0, M["pebR"])
    strip(h, "copR", rp[:2], Q - .035, 1.80, -.01, .05, M["copedark"], .012)
    strip(h, "copR2", rp[1:], Q - .035, 1.80, -.01, .06, M["cope"], .012)
    h.box("quoin", (Q - .004, 4.546, -4, Q + .06, 4.66, 1.69), M["conc"])
    h.box("post", (Q + .04, 4.50, -4, 1.80, 4.60, 1.68), M["pebpost"])
    cap(h, Q - .02, 4.48, 1.64, 4.86, 1.72, .33, M["conc"], .07)
    for n, x0, x1 in (("wl", -14, -.80), ("wr", 1.70, 12)):  # walkway walls
        h.box(n, (x0, 10.6, -3, x1, 10.85, 3.06), M["pebF"])
        h.boxes(n + "c", [(x + .006, 10.56, 3.05, min(x + 1.244, x1), 10.9, 3.2) for x in np.arange(x0, x1, 1.25)], M["pebF2"], bevel=.01)
    h.box("underpass", (-6, 10.57, -3, -1.0, 10.62, 1.64), M["slit"])
    h.box("back", (-14, 13.3, 0, 12, 13.5, 3.12), M["pebF"])
    h.box("backc", (-14, 13.24, 3.12, 12, 13.56, 3.30), M["pebF2"], bevel=.01)
    for x in (-.78, 1.40):
        h.box("bpost", (x, 13.1, 1, x + .34, 13.5, 3.34), M["pebF"])
        cap(h, x - .03, 13.07, x + .37, 13.53, 3.34, .25, M["conc"], .04)
    h.tube("handrail", [(1.225, 3.2, -1.1), (1.225, 5.14, .27), (1.225, 6.76, 1.375), (1.225, 8.02, 1.325), (1.225, 10.3, 2.72)], .022, M["railblue"])
    h.tube("brackets", [[(1.225, y, z - .02), (1.225, y, z - .07), (1.3, y, z - .07)] for y, z in
                        ((4.4, -.23), (5.5, .52), (6.45, 1.16), (7.4, 1.35), (8.8, 1.80), (9.8, 2.4))], .008, M["rail"])
    h.box("groundL", (-40, -25, -4, -1.0, 10.6, -.6), M["pave"])
    h.box("groundR", (1.9, -25, -4, 60, 10.6, -.35), M["grass"])
    h.box("groundB", (-60, 13.4, -4, 80, 140, -2), M["pave"])
    h.box("verge", (1.29, -25, -4, 1.9, 4.5, -.35), M["pebR"])
    h.tube("fencebars", [[(1.85, float(y), -.4), (1.85, float(y), 1.36)] for y in np.arange(5.1, -3, -.14)], .011, M["rail"])
    h.tube("fencerail", [[(1.85, 5.3, 1.12), (1.85, -3, 1.12)], [(1.85, 5.3, -.1), (1.85, -3, -.1)]], .018, M["rail"])


def foliage(h, M):
    rng = np.random.default_rng(3)

    def leaves(name, P, D, size, mat):
        a = np.cross(D, rng.normal(size=D.shape))
        a /= np.linalg.norm(a, axis=1)[:, None]
        sz = size * rng.uniform(.6, 1.4, len(P))[:, None]
        V = np.stack([P - a * sz * .28, P + D * sz, P + a * sz * .28], 1).reshape(-1, 3)
        h.mesh(name, V, np.arange(len(V)).reshape(-1, 3), M[mat])

    def conifer(x, y, z0, z1, r, n):
        B = 260  # drooping branches
        t, an = rng.uniform(0, 1, B) ** 1.3, rng.uniform(0, 2 * np.pi, B)
        ln = r * (1 - t) ** .8 * rng.uniform(.6, 1.25, B) + .15
        b, q = rng.integers(0, B, n), rng.uniform(.15, 1, n) ** .6
        P = np.stack([x + np.cos(an[b]) * ln[b] * q, y + np.sin(an[b]) * ln[b] * q, z0 + (z1 - z0) * t[b] + .25 * ln[b] * q], 1)
        P += rng.normal(0, 1, (n, 3)) * (.05 + .13 * (1 - q) + .05)[:, None]
        D = np.stack([np.cos(an[b]), np.sin(an[b]), np.full(n, .25)], 1) + rng.normal(0, .5, (n, 3))
        D /= np.linalg.norm(D, axis=1)[:, None]
        k = rng.random(n) > q * .6
        leaves("conifer", P[k], D[k], .12, "leafd")
        leaves("conifer", P[~k], D[~k], .12, "leafm")
        h.tube("trunk", [(x, y, -1), (x, y, z1 - .6)], .12, M["bark"])
    conifer(8.8, 14.2, 1.5, 8.7, 3.0, 200000)
    conifer(12.5, 17, 1, 8.0, 2.3, 60000)
    P = rng.normal(0, 1, (22000, 3)) * [.35, 1.6, .40] + [2.7, 5.5, .2]
    P = P[P[:, 0] > 2.0]
    D = rng.normal(size=P.shape) + [0, 0, .5]
    leaves("shrub", P, D / np.linalg.norm(D, axis=1)[:, None], .05, "leafb")


# ---------------------------------------------------------------- what people wear and ride
def kps(h, pid):
    return (h.d[f"kp_{pid}"].astype(float) - [0, 0, h.d["cam_0"][0][2, 3]]) @ G.T


def follow(h, ob, pid, base, fwd, spans, off, scale):
    """Key an object (z up, y = the way the person faces) on a person's body."""
    ob.rotation_mode = "QUATERNION"
    q0 = None
    for k, t in zip(kps(h, pid), h.d[f"body_{pid}_t"]):
        u, f = k[69] - (k[9] + k[10]) / 2, fwd(k)
        u = u / np.linalg.norm(u)
        f = f - u * (f @ u)
        f /= np.linalg.norm(f)
        A = np.stack([np.cross(f, u), f, u], 1)
        q = Matrix(A.tolist()).to_quaternion()
        if q0 is not None and q0.dot(q) < 0:
            q.negate()
        q0 = q
        ob.location, ob.rotation_quaternion = (base(k) + A @ np.array(off)).tolist(), q
        ob.keyframe_insert("location", frame=h.slots[0][0] + int(t))
        ob.keyframe_insert("rotation_quaternion", frame=h.slots[0][0] + int(t))
    ob.scale = (scale,) * 3
    show(h, ob, spans)


def hair(h, M):
    """Long straight hair: ribbons from the parting, over the skull, down the chest and the back."""
    rng, V, F = np.random.default_rng(1), [], []
    for i in range(650):
        sgn, a = (1 if i % 2 else -1), rng.uniform(.5, 3.1)  # a: angle from the face, 0 = ahead
        sx, cy, ln, w, o = math.sin(a) * sgn, math.cos(a), rng.uniform(.24, .42), rng.uniform(.008, .016), rng.uniform(0, .02)
        fr, sp = max(0, cy), rng.uniform(.95, 1.6)
        pts = [(.004 * sgn, .02 + .07 * cy, .125 + o * .4), (.055 * sx, .01 + .085 * cy, .115 + o * .4),
               (.085 * sx + o * sx, .105 * cy, .055), ((.09 + o) * sx, .105 * cy + .005, -.02), ((.092 + o) * sx, .10 * cy + .015 * fr, -.10),
               (.095 * sp * sx, .12 * cy + .05 * fr, -.2), (.10 * sp * sx, .145 * cy if cy < 0 else .10 + .06 * cy, -.10 - ln * .55),
               (.095 * sp * sx, .14 * cy if cy < 0 else .11 + .06 * cy, -.10 - ln)]
        tan, k = np.array([cy * sgn, -abs(sx), 0]) * w, len(V)
        for j, p in enumerate(pts):
            q = tan * (.35 if j == len(pts) - 1 else 1)
            V += [tuple(np.array(p) - q), tuple(np.array(p) + q)]
        F += [(k + 2 * j, k + 2 * j + 1, k + 2 * j + 3, k + 2 * j + 2) for j in range(len(pts) - 1)]
    ob = h.mesh("hair", V, F, M["hair"])
    for p in ob.data.polygons:
        p.use_smooth = True
    follow(h, ob, "0", lambda k: (k[3] + k[4]) / 2, lambda k: k[0] - (k[3] + k[4]) / 2, GIRL, (0, -.005, .015), .95)


def face(h, M):
    """Eyes, brows and mouth, small but enough to read as a face."""
    def ell(c, r):
        V = [(c[0] + r[0] * math.cos(a) * math.cos(b), c[1] + r[1] * math.sin(b), c[2] + r[2] * math.sin(a) * math.cos(b))
             for b in np.linspace(-1.5, 1.5, 7) for a in np.arange(12) * math.pi / 6]
        return V, [(12 * i + j, 12 * i + (j + 1) % 12, 12 * i + 12 + (j + 1) % 12, 12 * i + 12 + j) for i in range(6) for j in range(12)]
    for pid, spans in (("0", GIRL), ("0p1", BOY)):
        for parts, mat in (([((x, .0, 0), (.013, .006, .0045)) for x in (-.5, .5)] + [((x, .002, .017), (.016, .006, .003)) for x in (-.5, .5)], "hair"),
                           ([((0, .008, -.060), (.020, .007, .0065))], "lips")):
            V, F = [], []
            k = kps(h, pid)
            half = float(np.median(np.linalg.norm(k[:, 1] - k[:, 2], axis=1)))
            for c, r in parts:
                v, f = ell((c[0] * half, c[1], c[2]), r)
                F += [tuple(i + len(V) for i in q) for q in f]
                V += v
            ob = h.mesh("face", V, F, M[mat])
            follow(h, ob, pid, lambda k: (k[1] + k[2]) / 2, lambda k: k[0] - (k[3] + k[4]) / 2, spans, (0, .004, 0), 1)


def bag(h, M, pid, mat, spans, s):
    ob = h.boxes("bag", [(-.15, -.16, -.22, .15, .0, .20), (-.12, -.21, -.2, .12, -.14, .02)], M[mat], bevel=.05)
    follow(h, ob, pid, lambda k: (k[5] + k[6]) * .31 + (k[9] + k[10]) * .19,
           lambda k: np.cross(k[69] - (k[9] + k[10]) / 2, k[6] - k[5]), spans, (.07 if pid == "0" else 0, -.10, -.13 if pid == "0" else 0), s)


def bike(h, M):
    """Origin = the rider's hips, x = ahead."""
    rw, fw, r = (-.28, 0, -.61), (.77, 0, -.61), .25
    bb, seat, head = (.16, 0, -.62), (.06, 0, -.28), (.60, 0, -.26)

    def ring(c, q):
        return [(c[0] + q * math.cos(t), 0, c[2] + q * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 33)]
    stem = (.57, 0, -.08)
    parts = [h.tube("tyre", [ring(rw, r - .02), ring(fw, r - .025)], .027, M["tyre"]),
             h.tube("rim", [ring(rw, r - .05), ring(fw, r - .05)], .010, M["gum"]),
             h.tube("mag", [[c, (c[0] + .2 * math.cos(t), 0, c[2] + .2 * math.sin(t))] for c in (rw, fw) for t in np.arange(5) * 1.2566 + .3],
                    .02, M["tyre"]),
             h.tube("frame", [[rw, bb], [rw, seat], [bb, head], [head, (.66, 0, -.38), fw], [bb, seat]], .022, M["yellow"]),
             h.tube("framed", [[seat, (.60, 0, -.2)], [(.03, 0, -.16), seat]], .019, M["tyre"]),
             h.tube("bars", [[head, stem], [stem, (.56, -.12, .2), (.53, -.28, .22)], [stem, (.56, .12, .2), (.53, .28, .22)],
                             [(.565, -.08, .1), (.565, .08, .1)]], .012, M["rail"]),
             h.boxes("saddle", [(-.08, -.05, -.17, .16, .05, -.13)], M["tyre"], bevel=.015)]
    for ob in parts:
        for k, t in zip(kps(h, "0p1"), h.d["body_0p1_t"]):
            p = (k[9] + k[10]) / 2
            ob.location = (p[0] - (.37 if t < 190 else 0), p[1], p[2] - (.23 if t < 190 else 0))
            ob.keyframe_insert("location", frame=h.slots[0][0] + int(t))
        show(h, ob, BOY)


def build(h):
    h.root.rotation_mode = "QUATERNION"
    h.root.rotation_quaternion = Matrix(G.T.tolist()).to_quaternion()
    h.root.location = (0, 0, float(h.d["cam_0"][0][2, 3]))
    light(h)
    M = materials(h)
    tower(h, M)
    block(h, M)
    steps(h, M)
    foliage(h, M)
    hair(h, M)
    face(h, M)
    bag(h, M, "0", "bagdark", GIRL, 1.05)
    bag(h, M, "0p1", "bagblue", BOY, .8)
    bike(h, M)
    for name, spans in (("c0_obs_0_cut0", GIRL), ("c0_obs_5_cut0", BOY)):
        for ob in bpy.data.collections[name].objects:
            show(h, ob, spans)
    for m in bpy.data.materials:  # denim: worn patches and folds
        if "jacket" in m.name:
            b, N, L = tools(m)
            co, rgb = N("TexCoord").outputs["Object"], N("RGB")
            rgb.outputs[0].default_value = b.inputs["Base Color"].default_value
            f = noise(N, L, co, (9, 9, 5), 8)
            L(scaled(N, L, rgb.outputs[0], remap(N, L, f, .35, .65, .55, 1.5)), b.inputs["Base Color"])
            bu = N("Bump")
            bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .7, .03
            L(f, bu.inputs["Height"])
            L(bu.outputs[0], b.inputs["Normal"])
            b.inputs["Roughness"].default_value = .85
    # the open jacket: blue top and dark shorts between its edges, a bright strap on one edge
    for name, who in (("c0_obs_0_0_jacket", "girl"), ("c0_obs_5_0p1_body", "boy")):
        ob = bpy.data.objects.get(name) or next((o for o in bpy.data.objects if o.name.startswith(name[:9]) and o.name.endswith(name[-4:])), None)
        if ob is None:
            continue
        K = h.d["kp_0" if who == "girl" else "kp_0p1"][0].astype(float)
        V = np.empty(3 * len(ob.data.vertices), np.float32)
        ob.data.vertices.foreach_get("co", V)
        V = V.reshape(-1, 3)
        hip = (K[9] + K[10]) / 2
        u = K[69] - hip
        T = np.linalg.norm(u)
        u /= T
        x = K[6] - K[5]
        x -= u * (x @ u)
        x /= np.linalg.norm(x)
        f = np.cross(u, x)
        a, b, c = (V - hip) @ x / T, (V - hip) @ f / T, (V - hip) @ u / T
        if who == "girl" and name.endswith("jacket"):
            m = ob.data.materials[0]
            col = np.tile((.055, .17, .25), (len(V), 1))
            front = (b > 0) & (c < .95)
            w = .13 + .05 * (1 - c)
            col[front & (np.abs(a) < w)] = (.015, .16, .50)
            col[front & (np.abs(a) < w) & (c < .06)] = (.006, .006, .009)
            for p0, p1 in ((5, 7), (7, 62), (6, 8), (8, 41)):  # sleeves stay denim
                e = K[p1] - K[p0]
                q = np.clip((V - K[p0]) @ e / (e @ e), 0, 1)[:, None]
                col[np.linalg.norm(V - K[p0] - q * e, axis=1) < .10 * T] = (.055, .17, .25)
            at = ob.data.color_attributes.new("jc", "FLOAT_COLOR", "POINT")
            at.data.foreach_set("color", np.c_[col, np.ones(len(V))].astype(np.float32).ravel())
            B, N, L = tools(m)
            vc = N("VertexColor")
            vc.layer_name = "jc"
            for l in list(m.node_tree.links):
                if l.from_node.type == "RGB":
                    L(vc.outputs[0], l.to_socket)
        elif who == "boy":
            at = ob.data.color_attributes["col"]
            col = np.empty(4 * len(V), np.float32)
            at.data.foreach_get("color", col)
            col = col.reshape(-1, 4)
            top = np.abs(col[:, :3] - np.array([.02, .05, .085])).max(1) < .004
            col[top & (c > -.1) & (c < .72) & (np.abs(a) < .42) & (b > -.08) & (b < .42), :3] = (.62, .64, .67)
            at.data.foreach_set("color", col.ravel())
