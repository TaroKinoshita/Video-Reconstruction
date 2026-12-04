"""What things are made of: one recipe per kind, any colour. Reached in SET.py as h.stuff(name, kind, rgb).

Read from finished Blender scenes: a surface is never one flat colour. One pattern (noise, stretched along the grain) drives two or three
near colours, the roughness and a small bump together. Everything is computed from the object's own position, so nothing needs unwrapping.
"""
import re

import bpy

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
        link(nt, ramp.outputs[0], b.inputs["Base Color"])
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


def blooms(h, name, kind, ground, colours, leaf, size=.15, cover=.4):
    """Printed flowers with rings of petals in several colours among leaves; size: one flower, metres."""
    m = h.mat(name, ground)
    nt, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    surface(nt, b, kind)
    tc, no, add = (nt.nodes.new("ShaderNode" + k) for k in ("TexCoord", "TexNoise", "VectorMath"))
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 1.6 / size, 3
    add.operation, add.inputs[1].default_value = "MULTIPLY_ADD", (size * .9,) * 3
    link(nt, tc.outputs["Object"], no.inputs["Vector"])
    link(nt, no.outputs["Color"], add.inputs[0])
    link(nt, tc.outputs["Object"], add.inputs[2])
    out = ground
    for what, scale, reach in (("leaf", 1.9 / size, cover * 1.05), ("flower", .85 / size, cover)):
        v = nt.nodes.new("ShaderNodeTexVoronoi")
        v.inputs["Scale"].default_value = scale
        link(nt, add.outputs[0], v.inputs["Vector"])
        on = maths(nt, "LESS_THAN", v.outputs["Distance"], reach)
        sp, ramp = nt.nodes.new("ShaderNodeSeparateColor"), nt.nodes.new("ShaderNodeValToRGB")
        link(nt, v.outputs["Color"], sp.inputs[0])
        ramp.color_ramp.interpolation = "CONSTANT"
        C = [leaf, [.6 * x for x in leaf], [1.5 * x for x in leaf]] if what == "leaf" else colours
        el = ramp.color_ramp.elements
        while len(el) < len(C):
            el.new(0.5)
        for i, c in enumerate(C):
            el[i].position, el[i].color = i / len(C), (*c, 1)
        link(nt, sp.outputs[0], ramp.inputs[0])
        wave = maths(nt, "SINE", maths(nt, "MULTIPLY_ADD", v.outputs["Distance"], 34, maths(nt, "MULTIPLY", no.outputs["Fac"], 22)))
        petal = mixed(nt, maths(nt, "MULTIPLY_ADD", wave, .32, .32), ramp.outputs[0], (.30, .22, .20) if what == "flower" else (.4, .4, .4), "MULTIPLY")
        out = mixed(nt, on, out, petal)
    link(nt, out, b.inputs["Base Color"])
    return m


def painted(h, name, kind, ground, line, size=.22, cover=.5):
    """Thin painted branches and leaves (gold on lacquer, a toile print); size: metres from one curl to the next."""
    m = h.mat(name, ground)
    nt, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    surface(nt, b, kind, ground)
    base = b.inputs["Base Color"].links[0].from_socket
    tc = nt.nodes.new("ShaderNodeTexCoord")

    def noise(scale, detail, shift):
        n, mp = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMapping")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
        mp.inputs["Location"].default_value = (shift,) * 3
        link(nt, tc.outputs["Object"], mp.inputs[0])
        link(nt, mp.outputs[0], n.inputs["Vector"])
        return n.outputs["Fac"]

    near = lambda f, w: maths(nt, "LESS_THAN", maths(nt, "ABSOLUTE", maths(nt, "SUBTRACT", f, .5)), w)
    where = maths(nt, "GREATER_THAN", noise(.55 / size, 0, 5), 1 - cover)
    v = nt.nodes.new("ShaderNodeTexVoronoi")
    v.inputs["Scale"].default_value = 9 / size
    link(nt, tc.outputs["Object"], v.inputs["Vector"])
    stems = near(noise(1.0 / size, 0, 0), .006)
    spots = maths(nt, "MULTIPLY", maths(nt, "LESS_THAN", v.outputs["Distance"], .30), near(noise(1.0 / size, 0, 0), .09))
    on = maths(nt, "MULTIPLY", where, maths(nt, "MAXIMUM", stems, spots))
    link(nt, mixed(nt, on, base, line), b.inputs["Base Color"])
    return m
