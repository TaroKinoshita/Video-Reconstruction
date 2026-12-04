"""What is still wrong or missing in a built scene, as a list to work off. Reads only.

  blender -b SCENE.blend -P src/vrecon/scene/stage_check.py -- PLAN.json

Missing: things the film shows (floor plan) with nothing at that place. Floating: nothing under it and no wall at its side. Bare: tables and
shelves with nothing on them. Plain: large in the picture but hardly any shape. Open: directions in which one looks out of the closed place.
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sc = bpy.context.scene
plan = json.loads(Path(sys.argv[-1]).read_text("utf-8"))
root = bpy.data.objects["SetRoot"].matrix_world
people = set(bpy.data.collections["People"].all_objects)
dg = bpy.context.evaluated_depsgraph_get()
for o in people:
    o.hide_viewport = True
dg.update()


def top(o):
    while o.parent and o.parent.name != "SetRoot":
        o = o.parent
    return o


class Thing:
    def __init__(self, name):
        self.name, self.parts, self.lo, self.hi, self.faces = name, [], np.full(3, 1e9), np.full(3, -1e9), 0


inv = root.inverted()
things = {}
for o in bpy.data.collections["Set"].all_objects:
    if o.type not in ("MESH", "CURVE") or o.hide_render:
        continue
    t = things.setdefault(top(o).name, Thing(top(o).name))
    q = np.array([inv @ o.matrix_world @ Vector(c) for c in o.bound_box])
    t.lo, t.hi = np.minimum(t.lo, q.min(0)), np.maximum(t.hi, q.max(0))
    t.parts.append(o)
    me = o.evaluated_get(dg).to_mesh()
    t.faces += len(me.polygons)
    o.evaluated_get(dg).to_mesh_clear()
report = []
build = set(bpy.data.collections["Build"].all_objects) if "Build" in bpy.data.collections else set()
solid = [t for t in things.values() if not set(t.parts) & build]

for p in plan["things"]:
    a, half = np.array(p["at"]), np.array(p["size_m"]) / 2
    near = [t for t in things.values() if np.linalg.norm(np.maximum(0, np.maximum(t.lo - a, a - t.hi))) < 0.45 and np.prod((t.hi - t.lo + 0.1) / (2 * half + 0.1)) > 0.08
            and (t in solid or p["what"] in ("wall", "floor", "door", "window", "windowpane", "ceiling", "step", "stairs", "column", "rug"))]
    if not near:
        report.append(("missing", p["id"], f"{p['what']} {p['size_m']} m at {p['at']}", p.get("share", 0)))


def ray(p, d, far, skip=()):
    """The first thing in that direction, looking through the objects in skip."""
    p, d = root @ Vector(p), root.to_3x3() @ Vector(d)
    for _ in range(12):
        hit, at, _, _, ob, _ = sc.ray_cast(dg, p, d, distance=far)
        if not hit or ob.original not in skip:
            return ob.original if hit else None
        far -= (at - p).length + 1e-4
        p = at + 1e-4 * d
        if far <= 0:
            return None


for t in solid:
    mid = (t.lo + t.hi) / 2
    own, held = set(t.parts), False
    gap = 0.04
    for x in np.linspace(t.lo[0] + 0.01, t.hi[0] - 0.01, 7):
        for y in np.linspace(t.lo[1] + 0.01, t.hi[1] - 0.01, 7):
            start = t.lo[2] + 0.01
            o = ray((x, y, start), (0, 0, -1), gap + 0.01, own)
            held |= o is not None and o not in own
            if held:
                break
        if held:
            break
    for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1)):
        if held:
            break
        for u in (0.2, 0.5, 0.8):
            for v in (0.2, 0.5, 0.8):
                s = t.lo + (t.hi - t.lo) * np.array([u, v, 0.5] if abs(d[2]) else [u, 0.5, v] if d[1] else [0.5, u, v])
                k = int(np.argmax(np.abs(d)))
                s[k] = (t.hi if d[k] > 0 else t.lo)[k] - 0.03 * d[k]
                o = ray(s, d, 0.12, own)
                held |= o is not None and o not in own
        Q = np.array([inv @ o.matrix_world @ v.co for o in t.parts if o.type == "MESH" for v in o.data.vertices]) if not held else []
        if len(Q):  # what sticks out furthest on that side touches the wall
            o = ray(Q[np.argmax(Q @ np.array(d, float))] - 0.03 * np.array(d, float), d, 0.12, own)
            held |= o is not None and o not in own
    if not held and t.lo[2] > -0.05 and not any(o.name.startswith(("curtain", "net")) for o in own):
        report.append(("floating", t.name, f"lowest point {t.lo[2]:.2f} m at {mid.round(2).tolist()}", 0))

for t in solid:  # level surfaces at the height of a table, counted by what stands on them
    for o in t.parts:
        if o.type != "MESH" or len(o.data.polygons) > 4000 or any(k in t.name for k in ("chair", "sofa", "stool", "bed", "rug", "lamp", "light", "plant")):
            continue
        M, R = inv @ o.matrix_world, (inv @ o.matrix_world).to_3x3()
        for f in o.data.polygons:
            z = (M @ f.center).z
            if 0.4 < z < 1.6 and (R @ f.normal).z > 0.95 and f.area > 0.18:
                q = np.array([M @ o.data.vertices[i].co for i in f.vertices])
                G = [q.min(0) + (q.max(0) - q.min(0)) * [u, v, 0] for u in (.2, .5, .8) for v in (.25, .5, .75)]
                if sum(ray((*g[:2], z + 0.02), (0, 0, 1), 0.15) in t.parts for g in G) > 1 or sum(ray((*g[:2], z + 0.02), (0, 0, 1), 0.3) in t.parts for g in G) > 4:
                    continue  # inside the thing itself, or a shelf that is filled
                on = [s.name for s in solid if s is not t and abs(s.lo[2] - z) < 0.03 and (s.lo[:2] > q.min(0)[:2] - 0.1).all() and (s.hi[:2] < q.max(0)[:2] + 0.3).all()]
                if len(on) < 2:
                    report.append(("bare", t.name, f"{f.area:.2f} m2 at height {z:.2f} with {len(on)} things on it", f.area))

best = {}
for f in np.linspace(sc.frame_start, sc.frame_end, 7).astype(int):
    sc.frame_set(int(f))
    for t in solid:
        q = [world_to_camera_view(sc, sc.camera, root @ Vector([(t.lo, t.hi)[b][k] for k, b in enumerate(c)])) for c in np.ndindex(2, 2, 2)]
        if min(p.z for p in q) > 0:
            w = min(1, max(p.x for p in q)) - max(0, min(p.x for p in q))
            h = min(1, max(p.y for p in q)) - max(0, min(p.y for p in q))
            best[t.name] = max(best.get(t.name, 0), max(w, 0) * max(h, 0))
for t in solid:
    share = best.get(t.name, 0)
    if share > 0.01 and t.faces < 60 + 9000 * share:
        report.append(("plain", t.name, f"{share:.1%} of the picture, {t.faces} faces", share))

eye = inv @ (sc.camera.matrix_world.translation)
out = 0
for a in np.linspace(0, 2 * np.pi, 48, endpoint=False):
    for e in (-0.3, 0, 0.4, 1.0):
        out += ray(eye, (np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)), 60) is None
if out:
    report.append(("open", "place", f"{out} of 192 directions from the camera hit nothing", 0))
order = ["missing", "open", "floating", "bare", "plain"]
for r in sorted(report, key=lambda r: (order.index(r[0]), -r[3])):
    print("CHECK", r[0], "|", r[1], "|", r[2])
print("CHECK total", len(report))
