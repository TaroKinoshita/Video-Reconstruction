"""How a Blender scene was made, in numbers that can become rules: materials, rounding, small things on big ones, light. Reads only.

  blender -b --factory-startup --disable-autoexec FILE.blend -P scripts/blend_study.py
"""
from collections import Counter, defaultdict

import bpy
import numpy as np
from mathutils import Vector

sc = bpy.context.scene
meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.data and len(o.data.polygons)]
print("## objects", len(bpy.data.objects), "meshes", len(meshes), "linked files", len(bpy.data.libraries))


def source(sock, depth=0, seen=()):
    """What drives a socket: the kinds of nodes behind it, nearest first."""
    out = []
    if depth > 6:
        return out
    for l in sock.links:
        n = l.from_node
        if n.name in seen:
            continue
        seen = (*seen, n.name)
        out.append({"GROUP": "group:" + (n.node_tree.name[:18] if getattr(n, "node_tree", None) else "")}.get(n.type, n.type))
        for i in n.inputs:
            out += source(i, depth + 1, seen)
    return out


users = Counter(s.material.name for o in meshes for s in o.material_slots if s.material)
print("-- materials by use: roughness, metallic, colour; what drives colour / roughness / bump")
driven = defaultdict(int)
for name, n in users.most_common():
    m = bpy.data.materials[name]
    b = m.node_tree and next((x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
    if not b:
        driven["no principled"] += 1
        continue
    g = {k: source(b.inputs[k]) for k in ("Base Color", "Roughness", "Normal")}
    for k, v in g.items():
        driven[k + (" driven" if v else " plain")] += 1
    if n >= 2 or any(g.values()):
        print(f"{name[:26]:26s} x{n} r{b.inputs['Roughness'].default_value:.2f} m{b.inputs['Metallic'].default_value:.1f}",
              [round(x, 2) for x in b.inputs["Base Color"].default_value[:3]], "|", " ".join(list(dict.fromkeys(g["Base Color"]))[:7]), "|",
              " ".join(list(dict.fromkeys(g["Roughness"]))[:4]), "|", " ".join(list(dict.fromkeys(g["Normal"]))[:5]),
              "sheen" if any("Sheen Weight" in i.name and (i.default_value > 0 or i.links) for i in b.inputs if i.type == "VALUE") else "")
print("driven", dict(driven))
vals = defaultdict(list)
for m in bpy.data.materials:
    for n in (m.node_tree.nodes if m.node_tree else []):
        if n.type == "BUMP":
            vals["bump strength"].append(n.inputs["Strength"].default_value)
            vals["bump distance"].append(n.inputs["Distance"].default_value)
        elif n.type == "TEX_NOISE":
            vals["noise scale"].append(n.inputs["Scale"].default_value)
        elif n.type == "BEVEL":
            vals["bevel node"].append(n.inputs["Radius"].default_value)
        elif n.type == "AMBIENT_OCCLUSION":
            vals["ao node"].append(n.inputs["Distance"].default_value)
for k, v in vals.items():
    print(k, len(v), "10/50/90 %", np.percentile(v, [10, 50, 90]).round(3))

print("-- rounding")
R = [(m.width / max(min(d for d in o.dimensions if d > 1e-4), 1e-4), m.width, m.segments) for o in meshes for m in o.modifiers if m.type == "BEVEL" and max(o.dimensions) > 1e-3]
if R:
    print("bevel width against the thinnest side 10/50/90 %", np.percentile([r[0] for r in R], [10, 50, 90]).round(3), "segments", Counter(r[2] for r in R).most_common(4))
real, sharp = [], 0
for o in meshes[:400]:
    if len(o.data.polygons) < 8000:
        real.append(sum(p.use_smooth for p in o.data.polygons) / len(o.data.polygons))
print("share of smooth faces", round(float(np.mean(real or [0])), 2), "subdivided", sum(any(m.type == "SUBSURF" for m in o.modifiers) for o in meshes),
      "solidified", Counter(round(m.thickness, 3) for o in meshes for m in o.modifiers if m.type == "SOLIDIFY").most_common(4))

print("-- small things standing on bigger ones")
B = []
for o in sc.objects:
    if o.type == "MESH" and not o.hide_render and len(o.data.polygons):
        q = np.array([o.matrix_world @ Vector(c) for c in o.bound_box])
        B.append((o.name, q.min(0), q.max(0)))
on = defaultdict(list)
for n, lo, hi in B:
    size = np.prod(np.maximum(hi - lo, 1e-3)[:2])
    for n2, lo2, hi2 in B:
        mid = (lo + hi) / 2
        if n2 != n and np.prod(np.maximum(hi2 - lo2, 1e-3)[:2]) > 4 * size and (mid[:2] > lo2[:2]).all() and (mid[:2] < hi2[:2]).all() and abs(lo[2] - hi2[2]) < 0.03 * max(1, hi2[2] - lo2[2]):
            on[n2].append(n)
            break
for k, v in sorted(on.items(), key=lambda q: -len(q[1]))[:12]:
    print(k, len(v), v[:6])

print("-- lights (energy per square metre of emitter is what looks bright)")
L = [o for o in sc.objects if o.type == "LIGHT" and not o.hide_render]
warm = [o for o in L if o.data.color[0] > 1.15 * o.data.color[2]]
print(len(L), "warm", len(warm), Counter(o.data.type for o in L), "world", sc.world and sc.world.node_tree and [n.type for n in sc.world.node_tree.nodes])
W = [(round(o.data.energy), o.data.type, round(getattr(o.data, "size", 0), 2)) for o in sorted(L, key=lambda o: -o.data.energy)]
print(W[:14])
