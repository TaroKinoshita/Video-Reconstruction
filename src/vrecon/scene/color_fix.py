"""Bring the colour of objects the colour check found off towards the film: one multiply node "vrecon_color_gain" in front of
the Base Color of each material concerned (editable, delete it to undo). The gain is film / render in linear light, from the
median colour, or from the light part when only that is off (the ground of a print). Clamped to 0.33-3 per round.

  blender -b --factory-startup scene.blend -P color_fix.py -- COLOR_CHECK.json OUT.blend

A material shared with objects that were found right is only changed when most of its objects are off; their gains are averaged.
Materials that emit light or are mostly glass are left alone. Locked objects (custom property "locked") are never changed.
"""
import json
import math
import sys
from collections import defaultdict

import bpy

a = sys.argv[sys.argv.index("--") + 1:]
rows = {r["object"]: r for r in json.load(open(a[0], encoding="utf-8"))}
out = a[1]
LO, HI = 0.33, 3.0


def lin(c):
    c = c / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def gain(r):
    light_only = abs(r["dE"]) <= 12 and abs(r["dL"]) <= 10
    f, g = (r["film_light_rgb"], r["render_light_rgb"]) if light_only else (r["film_rgb"], r["render_rgb"])
    return [min(HI, max(LO, (lin(x) + 1e-3) / (lin(y) + 1e-3))) for x, y in zip(f, g)]


per_mat = defaultdict(list)
for o in bpy.data.objects:
    if o.type != "MESH" or o.name not in rows or o.get("locked"):
        continue
    for m in o.data.materials:
        if m:
            per_mat[m.name].append(o.name)
changed = []
for mn, objs in per_mat.items():
    m = bpy.data.materials[mn]
    off = [rows[n] for n in objs if rows[n]["off"]]
    if not off or len(off) * 2 <= len(objs) or not m.use_nodes:
        continue
    bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        continue
    if bsdf.inputs["Transmission Weight"].default_value > .5 or bsdf.inputs["Emission Strength"].default_value > 0 and \
            max(bsdf.inputs["Emission Color"].default_value[:3]) > 0:
        continue
    # weighted by pixels; objects found right pull towards no change; half a step per round (log), as lights also differ
    ws = [rows[n]["pixels"] for n in objs]
    gs = [gain(rows[n]) if rows[n]["off"] else [1, 1, 1] for n in objs]
    gn = [math.exp(.5 * sum(w * math.log(g[i]) for w, g in zip(ws, gs)) / sum(ws)) for i in range(3)]
    nt = m.node_tree
    node = nt.nodes.get("vrecon_color_gain")
    base = bsdf.inputs["Base Color"]
    if node is None:
        node = nt.nodes.new("ShaderNodeMix"); node.name = node.label = "vrecon_color_gain"
        node.data_type = "RGBA"; node.blend_type = "MULTIPLY"; node.inputs[0].default_value = 1.0
        node.location = bsdf.location.x - 220, bsdf.location.y + 180
        a_in, b_in = node.inputs[6], node.inputs[7]
        if base.is_linked:
            nt.links.new(base.links[0].from_socket, a_in)
        else:
            a_in.default_value = base.default_value
        b_in.default_value = (*gn, 1.0)
        nt.links.new(node.outputs[2], base)
    else:
        b_in = node.inputs[7]
        old = b_in.default_value
        b_in.default_value = (*[min(9, max(.05, old[i] * gn[i])) for i in range(3)], 1.0)
    changed.append((mn, [round(x, 2) for x in node.inputs[7].default_value[:3]], objs))
for c in changed:
    print("GAIN", c[0], c[1], c[2][:4])
bpy.ops.wm.save_as_mainfile(filepath=out, copy=True)
print("COLOR_FIX_DONE", len(changed))
