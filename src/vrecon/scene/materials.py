"""What things are made of: one recipe per kind, any colour. Reached in SET.py as h.stuff(name, kind, rgb).

Read from finished Blender scenes: a surface is never one flat colour. One pattern (noise, stretched along the grain) drives two or three
near colours, the roughness and a small bump together. Everything is computed from the object's own position, so nothing needs unwrapping.
"""
import importlib.util
import re
from pathlib import Path

import bpy
import numpy as np

_s = importlib.util.spec_from_file_location("prints", Path(__file__).with_name("prints.py"))  # Blender runs these files outside the package
prints = importlib.util.module_from_spec(_s)
_s.loader.exec_module(prints)

# stretch of the pattern per axis, pattern per metre, detail, darkest and lightest share of the colour, roughness from and to, bump (strength, metres)
KINDS = {
    "wood": ((1, .30, .07), 26, 3, .55, 1.35, .30, .50, .12, .002, {}),
    "lacquer": ((1, 1, 1), 5, 2, .80, 1.15, .12, .28, .03, .001, {"Coat Weight": .5, "Coat Roughness": .08}),
    "fabric": ((1, 1, 1), 260, 2, .80, 1.12, .80, .92, .25, .001, {"Sheen Weight": .06, "Sheen Roughness": .5}),
    "velvet": ((1, 1, 1), 14, 3, .75, 1.20, .75, .95, .08, .001, {"Sheen Weight": .25, "Sheen Roughness": .35}),
    "carpet": ((1, 1, 1), 160, 4, .55, 1.30, .92, 1.0, .60, .004, {}),
    "plaster": ((1, 1, 1), 2.2, 6, .93, 1.05, .80, .95, .10, .002, {}),
    "paint": ((1, 1, 1), 3, 5, .92, 1.05, .35, .55, .04, .001, {}),
    "metal": ((1, 1, 1), 18, 4, .75, 1.12, .18, .42, .03, .001, {"Metallic": 1}),
    "gilt": ((1, 1, 1), 22, 4, .45, 1.25, .28, .55, .20, .002, {"Metallic": .85}),
    "ceramic": ((1, 1, 1), 8, 2, .94, 1.04, .06, .16, .01, .001, {"Coat Weight": .4}),
    "leaf": ((1, 1, 1), 9, 2, .50, 1.60, .35, .60, .10, .002, {"Subsurface Weight": 0}),
    "stone": ((1, 1, 1), 6, 8, .72, 1.18, .65, .95, .35, .004, {}),
    "marble": ((1, 1, 1), 2.5, 10, .80, 1.12, .10, .25, .02, .001, {}),
    "leather": ((1, 1, 1), 90, 3, .75, 1.15, .35, .55, .30, .001, {}),
    "paper": ((1, 1, 1), 12, 4, .93, 1.04, .85, .95, .05, .0005, {}),
    "concrete": ((1, 1, 1), 4, 9, .75, 1.12, .75, .98, .30, .003, {}),
}


def key(name):
    """The same thing in every cut and every copy of a lamp count as one: man_3_jacket -> man_jacket, door_light1 -> door_light."""
    return re.sub(r"\d+$", "", re.sub(r"\.\d{3}$", "", re.sub(r"^([a-z]+)_\d+_", r"\1_", name)))


def link(nt, a, b):
    nt.links.new(a, b)


def surface(nt, b, kind, rgb=None):
    """The kind's roughness and bump on a Principled node, and its colours when rgb is given. Returns the pattern's output."""
    stretch, scale, detail, lo, hi, r0, r1, strength, deep, more = KINDS[kind]
    tc, mp, no = (nt.nodes.new("ShaderNode" + k) for k in ("TexCoord", "Mapping", "TexNoise"))
    mp.inputs["Scale"].default_value = stretch
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = scale, detail
    no.inputs["Distortion"].default_value = 1.2 if kind in ("marble", "wood") else 0.1
    link(nt, tc.outputs["Object"], mp.inputs["Vector"])
    link(nt, mp.outputs[0], no.inputs["Vector"])
    if rgb is not None:
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        el = ramp.color_ramp.elements
        el[0].position, el[1].position = 0.32, 0.68
        mid = el.new(0.5)
        el[0].color = (*[min(1, c * lo) for c in rgb], 1)
        el[1].color = (*rgb, 1) if len(el) < 3 else (*rgb, 1)
        el[2].color = (*[min(1, c * hi) for c in rgb], 1)
        del mid
        link(nt, no.outputs["Fac"], ramp.inputs[0])
        out = ramp.outputs[0]
        if kind == "wood":  # rings are broad, fibres are fine: two layers
            m2, fi = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise")
            m2.inputs["Scale"].default_value = (1, 1, .012)
            fi.inputs["Scale"].default_value, fi.inputs["Detail"].default_value = 420, 2
            link(nt, tc.outputs["Object"], m2.inputs[0])
            link(nt, m2.outputs[0], fi.inputs["Vector"])
            out = mixed(nt, maths(nt, "MULTIPLY", fi.outputs["Fac"], .8), out, (.45, .42, .40), "MULTIPLY")
        if kind == "leaf":  # no two leaves are the same green
            ge, hs = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeHueSaturation")
            link(nt, maths(nt, "MULTIPLY_ADD", ge.outputs["Random Per Island"], 1.1, .55), hs.inputs["Value"])
            link(nt, out, hs.inputs["Color"])
            out = hs.outputs[0]
        if kind == "marble":  # cracks filled with another stone: thin lines that wander, strong in some places and gone in others
            wa, ad, vo = (nt.nodes.new("ShaderNode" + k) for k in ("TexNoise", "VectorMath", "TexVoronoi"))
            wa.inputs["Scale"].default_value, wa.inputs["Detail"].default_value = 5, 6
            ad.operation, ad.inputs[1].default_value = "MULTIPLY_ADD", (.35,) * 3
            vo.feature, vo.inputs["Scale"].default_value = "DISTANCE_TO_EDGE", 4
            for a, z in ((tc.outputs["Object"], wa.inputs["Vector"]), (wa.outputs["Color"], ad.inputs[0]), (tc.outputs["Object"], ad.inputs[2]), (ad.outputs[0], vo.inputs["Vector"])):
                link(nt, a, z)
            vein = maths(nt, "MULTIPLY", maths(nt, "POWER", maths(nt, "SUBTRACT", 1, maths(nt, "MINIMUM", 1, maths(nt, "MULTIPLY", vo.outputs["Distance"], 14))), 4), no.outputs["Fac"])
            g = sum(rgb) / 3
            out = mixed(nt, vein, out, [.35 * c + .35 * (1 - g) for c in rgb] if g > .2 else (.35, .33, .30))
        link(nt, out, b.inputs["Base Color"])
    ra, bu = nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeBump")
    ra.inputs["From Min"].default_value, ra.inputs["From Max"].default_value = 0.3, 0.7
    ra.inputs["To Min"].default_value, ra.inputs["To Max"].default_value = r1, r0
    link(nt, no.outputs["Fac"], ra.inputs["Value"])
    link(nt, ra.outputs[0], b.inputs["Roughness"])
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = strength, deep
    link(nt, no.outputs["Fac"], bu.inputs["Height"])
    link(nt, bu.outputs[0], b.inputs["Normal"])
    for k, v in more.items():
        b.inputs[k].default_value = v
    return no.outputs["Fac"]


def stuff(h, name, kind, rgb):
    if name in h.mats:
        return h.mats[name]
    m = h.mat(name, rgb)
    surface(m.node_tree, m.node_tree.nodes["Principled BSDF"], kind, rgb)
    return m


def maths(nt, op, *xs):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    for i, x in enumerate(xs):
        if isinstance(x, (int, float)):
            n.inputs[i].default_value = x
        else:
            nt.links.new(x, n.inputs[i])
    return n.outputs[0]


def mixed(nt, share, a, b, how="MIX"):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type, n.blend_type = "RGBA", how
    for i, x in ((0, share), (6, a), (7, b)):
        if isinstance(x, (int, float)):
            n.inputs[i].default_value = x
        elif isinstance(x, (tuple, list)):
            n.inputs[i].default_value = (*x, 1)
        else:
            nt.links.new(x, n.inputs[i])
    return n.outputs[2]


def printed(h, name, kind, ground, tile, size, along="Object"):
    """A drawn pattern (scene/prints.py) on a surface. size: metres of one tile; along "UV" follows the folds of a curtain."""
    m = h.mat(name, ground)
    nt, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    surface(nt, b, kind, ground)
    under = b.inputs["Base Color"].links[0].from_socket
    im = bpy.data.images.new(name, tile.shape[1], tile.shape[0], alpha=True, float_buffer=False)
    t = tile.copy()
    t[..., :3] = t[..., :3].clip(0, 1) ** (1 / 2.2)  # the file holds screen colours
    im.alpha_mode = "CHANNEL_PACKED"
    im.pixels.foreach_set(t.astype("f").ravel())
    im.pack()
    tc, mp, tx = (nt.nodes.new("ShaderNode" + k) for k in ("TexCoord", "Mapping", "TexImage"))
    mp.inputs["Scale"].default_value = (1 / size,) * 3
    tx.image = im
    if along == "Object":
        tx.projection, tx.projection_blend = "BOX", .1
    link(nt, tc.outputs[along], mp.inputs[0])
    link(nt, mp.outputs[0], tx.inputs[0])
    link(nt, mixed(nt, tx.outputs["Alpha"], under, tx.outputs["Color"]), b.inputs["Base Color"])
    return m


def blooms(h, name, kind, ground, colours, leaf, size=.15, cover=.4, along="Object"):
    """Printed flowers in several colours among leaves; size: one flower, metres; cover: how much of the cloth they fill."""
    if name in h.mats:
        return h.mats[name]
    return printed(h, name, kind, ground, prints.bouquets(colours, leaf, 16, .085 * (cover / .4) ** .5), size * 5.5, along)


def painted(h, name, kind, ground, line, size=.22, cover=.5):
    """Thin painted branches and leaves (gold on lacquer, a toile print); size: metres from one branch to the next."""
    if name in h.mats:
        return h.mats[name]
    return printed(h, name, kind, ground, prints.sprigs(line, max(2, round(10 * cover))), size * 2.6)


def rest(ob, at):
    """Where every point of a moving thing was at the start: patterns stay on it."""
    if "rest" not in ob.data.attributes:
        ob.data.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.asarray(at, np.float32).ravel())
    nt = ob.data.materials[0].node_tree
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "rest"
    return nt, nt.nodes["Principled BSDF"], a.outputs["Vector"]


def grain(nt, where, stretch, scale, detail=2.0, bend=0.0):
    mp, no = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise")
    mp.inputs["Scale"].default_value = stretch
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Distortion"].default_value = scale, detail, bend
    link(nt, where, mp.inputs[0])
    link(nt, mp.outputs[0], no.inputs["Vector"])
    return no.outputs["Fac"]


def tinted(nt, b, f, lo, hi):
    """The colour it has, between lo and hi times as strong, after the pattern f."""
    i, ra = b.inputs["Base Color"], nt.nodes.new("ShaderNodeMapRange")
    ra.inputs["From Min"].default_value, ra.inputs["From Max"].default_value = .3, .7
    ra.inputs["To Min"].default_value, ra.inputs["To Max"].default_value = lo, hi
    link(nt, f, ra.inputs["Value"])
    sc = nt.nodes.new("ShaderNodeVectorMath")
    sc.operation = "SCALE"
    if i.is_linked:
        link(nt, i.links[0].from_socket, sc.inputs[0])
    else:
        sc.inputs[0].default_value = i.default_value[:3]
    link(nt, ra.outputs[0], sc.inputs["Scale"])
    link(nt, sc.outputs[0], i)


def bumped(nt, b, f, strength, deep):
    bu = nt.nodes.new("ShaderNodeBump")
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = strength, deep
    if b.inputs["Normal"].is_linked:
        link(nt, b.inputs["Normal"].links[0].from_socket, bu.inputs["Normal"])
    link(nt, f, bu.inputs["Height"])
    link(nt, bu.outputs[0], b.inputs["Normal"])


def skin(ob, at):
    """Living skin: light spreads a little inside it (red farthest), it is blotchy, has pores, and shines softly and unevenly."""
    nt, b, w = rest(ob, at)
    b.inputs["Subsurface Weight"].default_value, b.inputs["Subsurface Scale"].default_value = .6, .012
    b.inputs["Subsurface Radius"].default_value = (1, .3, .15)
    tinted(nt, b, grain(nt, w, (1, 1, 1), 55, 4), .90, 1.07)
    bumped(nt, b, grain(nt, w, (1, 1, 1), 420, 2), .10, .002)
    ra = nt.nodes.new("ShaderNodeMapRange")
    ra.inputs["To Min"].default_value, ra.inputs["To Max"].default_value = .38, .62
    link(nt, grain(nt, w, (1, 1, 1), 30, 3), ra.inputs["Value"])
    link(nt, ra.outputs[0], b.inputs["Roughness"])
    b.inputs["Specular IOR Level"].default_value = .35


def hair(ob, at):
    """Strands: many thin streaks along the fall of the hair, some lighter, with a soft shine."""
    nt, b, w = rest(ob, at)
    f = grain(nt, w, (1, 1, .12), 260, 2, .6)
    tinted(nt, b, f, .45, 1.5)
    bumped(nt, b, f, .5, .004)
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = .42, .4


def cloth(ob, at, kp=None, strength=.35):
    """Worn cloth: broad soft folds, creases where the body bends (elbows, armpits, hips, knees) and yarn that is not all one colour."""
    nt, b, w = rest(ob, at)
    bumped(nt, b, grain(nt, w, (1, 1, .45), 9, 2, .8), strength, .02)
    if kp is not None:
        at, k = np.asarray(at, float), np.zeros(len(at))
        for i, r, much in ((5, .07, .6), (6, .07, .6), (7, .08, 1), (8, .08, 1), (9, .09, .7), (10, .09, .7), (11, .10, 1), (12, .10, 1)):
            k = np.maximum(k, much * np.exp(-((at - kp[i]) ** 2).sum(1) / (2 * r * r)))
        ob.data.attributes.new("bends", "FLOAT", "POINT").data.foreach_set("value", k.astype(np.float32))
        a = nt.nodes.new("ShaderNodeAttribute")
        a.attribute_name = "bends"
        ridge = maths(nt, "SUBTRACT", 1, maths(nt, "MINIMUM", 1, maths(nt, "MULTIPLY", maths(nt, "ABSOLUTE", maths(nt, "SUBTRACT", grain(nt, w, (.6, .6, 1.9), 8, 1, .5), .5)), 5)))
        bumped(nt, b, maths(nt, "MULTIPLY", ridge, a.outputs["Fac"]), strength, .022)
    tinted(nt, b, grain(nt, w, (1, 1, .25), 330, 2), .86, 1.14)
    b.inputs["Sheen Weight"].default_value = .05


def blood(rgb, V, spots):
    """Where blood is close to the skin it is redder: spots [(point, radius, how much)]."""
    V, rgb = np.asarray(V, float), np.array(rgb, np.float32)
    k = np.zeros(len(V))
    for p, r, much in spots:
        k = np.maximum(k, much * np.exp(-((V - p) ** 2).sum(1) / (2 * r * r)))
    bare = (rgb[:, 0] > 1.15 * rgb[:, 2]) & (rgb.sum(1) > .12)  # not painted clothes
    k = (k * bare)[:, None]
    return (rgb * (1 - k) + rgb * np.array([1.06, .62, .62]) * k).astype(np.float32)


def face_spots(kp):
    """Nose, cheeks, ears, knuckles and elbows of one body (70 points: nose, eyes, ears, shoulders, elbows, ...)."""
    nose, le, re_, lear, rear = (np.asarray(kp[i], float) for i in range(5))
    mid = (le + re_) / 2
    out = [(nose, .016, .40), (lear, .03, .45), (rear, .03, .45), (np.asarray(kp[7]), .04, .3), (np.asarray(kp[8]), .04, .3)]
    return out + [(e + 1.0 * (nose - mid) + .45 * (e - mid) - .2 * (nose - (lear + rear) / 2), 0.024, .38) for e in (le, re_)]


def lips(rgb, V, kp, colour=None):
    """The lips of the face itself: the line where they meet is found in its profile. colour: lipstick; without it a little redder than the skin."""
    V, rgb = np.asarray(V, float), np.array(rgb, np.float32)
    nose, le, re_, la, ra = (np.asarray(kp[i], float) for i in range(5))
    x = (le - re_) / np.linalg.norm(le - re_)
    f = nose - (la + ra) / 2
    f = (f - x * (f @ x)) / np.linalg.norm(f - x * (f @ x))
    u = np.cross(x, f)
    u *= np.sign(u @ ((le + re_) / 2 - nose))
    q = (V - nose) @ np.stack([x, f, u], 1)
    z = np.arange(-.048, -.026, .0005)  # front of the face at every height, in the middle
    mid = q[(np.abs(q[:, 0]) < .005) & (q[:, 1] > -.04) & (q[:, 2] < -.02) & (q[:, 2] > -.06)]
    if len(mid) < 20:
        return rgb
    line = z[np.argmin([mid[np.abs(mid[:, 2] - h) < .0012, 1].max(initial=.02) for h in z])]
    h, wide = q[:, 2] - line, np.clip(1 - (q[:, 0] / .026) ** 2, 0, 1)
    k = np.clip((np.where(h > 0, .0085, .0105) * wide ** .7 - np.abs(h)) / .0025, 0, 1) * (np.abs(q[:, 1] + .015) < .016)
    to = np.asarray(colour, np.float32) if colour else rgb * np.array([.92, .72, .72], np.float32)
    return (rgb * (1 - k[:, None]) + to * k[:, None]).astype(np.float32)
