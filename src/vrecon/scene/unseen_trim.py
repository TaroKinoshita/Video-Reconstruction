"""Trim what was built on the unseen sides to what the guess can stand behind (scripts/unseen_plan.py rules).

  blender -b SCENE.blend -P src/vrecon/scene/unseen_trim.py -- RUN_DIR OUT.blend

RUN_DIR holds lod.json (stage_check: LOD "U" = never seen by the film), plan.json (sides of the place, in the set's
own axes) and unseen/build.json (per side: how sure, LOD, how many things). Only never-seen things are touched; what
the film shows is never changed. A never-seen thing belongs to the side its middle is nearest to (set axes: the
plan.json's origin and yaw). Per side:
  high    kept
  medium  things under 1 m (largest size) removed
  low     what build.json allows ("at most two", the named ones first) kept with their own film-style materials,
          the rest removed; doors and windows removed too (closed by the wall: no invented room)
Lamps (anything holding a light) are always kept whole: the room's light is what the film shows.
The kept ones are those build.json names (sofa, fireplace, ...), then the biggest. Prints what it did, side by side.
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
run, out = Path(argv[0]).resolve(), Path(argv[1]).resolve()
lod = json.loads((run / "lod.json").read_text("utf-8"))
plan = json.loads((run / "plan.json").read_text("utf-8"))
build = json.loads((run / "unseen" / "build.json").read_text("utf-8"))["sides"]
sides = plan["sides"]
OPEN = ("door", "window", "opening", "glass_wall", "curtain_opening")


def parts(key):
    return [o for o in bpy.data.objects if o.name == key or o.name.startswith(key + "_")]


T = Matrix.Rotation(-math.radians(plan["yaw_deg"]), 4, "Z") @ Matrix.Translation(Vector((-plan["origin"][0], -plan["origin"][1], 0)))


def local_box(objs):
    """Box of the parts in the plan's axes (plan.json origin and yaw: the same axes as its sides)."""
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in objs:
        if o.type != "MESH":
            continue
        for c in o.bound_box:
            p = T @ (o.matrix_world @ Vector(c))
            lo, hi = Vector(map(min, lo, p)), Vector(map(max, hi, p))
    return lo, hi


def side_of(mid):
    d = {k: abs((mid.x if k[1] == "x" else mid.y) - v["at_m"]) for k, v in sides.items()}
    return min(d, key=d.get)


unseen = [k for k, v in lod.items() if v[0] == "U"]
groups = {}
for k in unseen:
    objs = parts(k)
    if not objs:
        continue
    lo, hi = local_box(objs)
    if lo.x > hi.x:
        continue
    mid, size = (lo + hi) / 2, hi - lo
    groups.setdefault(side_of(mid), []).append((k, objs, max(size), size.x * size.y * size.z, mid))

def fill_opening(k, objs):
    """A removed door or window leaves a hole in its wall: fill it with a thin plate of the nearest wall's material,
    in the wall's own plane and axes (walls and doors may be turned)."""
    P = [o.matrix_world @ Vector(c) for o in objs if o.type == "MESH" for c in o.bound_box]
    if not P:
        return
    c = sum(P, Vector()) / len(P)
    walls = [o for o in bpy.data.objects if o.type == "MESH" and "wall" in o.name.lower() and o not in objs]
    best, bd, bq = None, 1e9, None
    for w in walls:
        ok, q, _, _ = w.closest_point_on_mesh(w.matrix_world.inverted() @ c)
        if ok and (w.matrix_world @ q - c).length < bd:
            best, bd, bq = w, (w.matrix_world @ q - c).length, q
    if best is None or bd > 0.6:
        return
    inv = best.matrix_world.inverted()
    L = [inv @ p for p in P]  # the opening in the wall's own axes
    lo = Vector([min(p[i] for p in L) for i in range(3)]); hi = Vector([max(p[i] for p in L) for i in range(3)])
    wb = [Vector(v) for v in best.bound_box]
    wsize = Vector([max(v[i] for v in wb) - min(v[i] for v in wb) for i in range(3)])
    thin = min(range(3), key=lambda i: wsize[i] if wsize[i] > 1e-6 else 1e9) if min(wsize) > 1e-6 else min(range(3), key=lambda i: wsize[i])
    if min(wsize) <= 1e-6:
        thin = min(range(3), key=lambda i: wsize[i])
    lo[thin] = hi[thin] = bq[thin]
    centre, size = (lo + hi) / 2, hi - lo
    size[thin] = 0.03 / max(best.matrix_world.to_scale()[thin], 1e-6)
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0))
    f = bpy.context.active_object
    f.name = f"fill_{k}"
    f.matrix_world = best.matrix_world @ Matrix.Translation(centre) @ Matrix.Diagonal((*(size / 2), 1))
    if best.data.materials:
        f.data.materials.append(best.data.materials[0])
    for col in list(f.users_collection):
        col.objects.unlink(f)
    for col in best.users_collection:
        col.objects.link(f)
    f["vrecon_note"] = f"closes the hole left by removed {k}"


xs = sorted(v["at_m"] for k, v in sides.items() if k[1] == "x")
ys = sorted(v["at_m"] for k, v in sides.items() if k[1] == "y")
removed = set()
for side, items in groups.items():
    rule = build.get(side, {"how_sure": "low", "things": []})
    sure = rule["how_sure"]
    keep_n = len(rule.get("things", [])) if sure == "low" else None
    words = " ".join(rule.get("things", [])).lower()
    named = lambda k: any(w in words for w in k.lower().replace("_", " ").split() if len(w) > 3 and not w.isdigit())  # noqa: E731
    items.sort(key=lambda t: (not named(t[0].rstrip("0123456789")), -t[3]))  # the things the guess names first
    kept = []
    for k, objs, big, vol, mid in items:
        inside = xs[0] - 0.3 <= mid.x <= xs[1] + 0.3 and ys[0] - 0.3 <= mid.y <= ys[1] + 0.3
        drop = False
        if any(o.type == "LIGHT" for o in objs) and not (sure == "low" and any(w in k for w in OPEN)):  # a lamp is the room's light, which the film shows: kept whole (not a door or window that carries a light on a closed side; its light still stays)
            kept.append(k)
            continue
        if sure == "medium":
            drop = big < 1.0
        elif sure == "low":
            drop = any(s in k for s in OPEN) or big < 1.0 or len(kept) >= keep_n
        if drop:
            if any(w in k for w in OPEN) and "curtain" not in k:  # a curtain leaves no hole
                fill_opening(k, objs)
            for o in objs:
                if o.name in bpy.data.objects and o.type != "LIGHT":  # the light stays: the room keeps the film's light
                    bpy.data.objects.remove(o, do_unlink=True)
            removed.add(k)
        else:
            kept.append(k)  # its own materials stay: they were made in the film's style (a grey block read as a placeholder)
    print(f"{side} ({sure}): kept {kept}; removed {[t[0] for t in items if t[0] in removed]}", flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out), copy=True)
print("saved", out)
