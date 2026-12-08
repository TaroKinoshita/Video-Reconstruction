"""Move each person as a whole, frame by frame, so feet stand on the surface below and bodies keep out of the set and
out of each other. Writes a new .blend; the input is never changed.

  blender -b --factory-startup SCENE.blend -P people_fix.py -- OUT.blend [STEP]

Per person (child collection of "People") an empty "fix_<person>" becomes the parent of all its meshes and carries the
shift as keyframes (so it can be seen, edited or deleted: delete the empty and the people are as before).
Every STEP frames (default 1):
  feet:    the lowest point is put on the set surface below it, when it is between SINK below and LIFT above
           (higher is a jump and is left alone).
  set:     body points inside set objects push the person out sideways (the deepest point's way out, level part).
  others:  two bodies that cross are pushed apart sideways along the line between them, each half the depth.
ROUNDS rounds per frame; the shifts are smoothed over about +-2 frames (no bobbing) but never so that a foot sinks
more than 2 cm; sideways capped at CAP m.
The pose itself is not changed: a body through itself (people_check "through_self") needs the pose fixed and stays.
"""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(argv[0]).resolve()
STEP = int(argv[1]) if len(argv) > 1 else 1
SINK, LIFT, CAP, DEEP, ROUNDS = 0.4, 0.15, 0.4, 0.01, 6
sc = bpy.context.scene
P = bpy.data.collections["People"]
groups = [c for c in P.children if c.all_objects] or [P]
people = []
for c in groups:
    meshes = [o for o in c.all_objects if o.type == "MESH"]
    body = next((o for o in meshes if o.name.endswith("_body")), None) or max(meshes, key=lambda o: len(o.data.vertices), default=None)
    if body:
        people.append({"name": c.name, "coll": c, "body": body, "parts": meshes})
def moves(o):
    """Worn or carried things (gloves, a coat not filed under People) move with the people; the set stands still."""
    def anim(idb):
        return bool(idb and getattr(idb, "animation_data", None) and (idb.animation_data.action or idb.animation_data.drivers))
    if anim(o) or (o.type == "MESH" and o.data.shape_keys and anim(o.data.shape_keys)):
        return True
    if any(m.type in ("ARMATURE", "MESH_CACHE", "MESH_SEQUENCE_CACHE") for m in getattr(o, "modifiers", [])):
        return True
    return bool(o.parent and o.parent.type == "ARMATURE") or bool(o.parent and moves(o.parent))


# worn things filed outside People (gloves, hair in an old scene): they go with the person whose body is nearest
sc.frame_set(sc.frame_start)
_dg = bpy.context.evaluated_depsgraph_get()
for o in sc.objects:
    if o.type != "MESH" or o in {x for p in people for x in p["parts"]} or not moves(o):
        continue
    c = np.array(o.matrix_world @ (sum((Vector(b) for b in o.bound_box), Vector()) / 8))
    best = None
    for p in people:
        e = p["body"].evaluated_get(_dg)
        me = e.to_mesh()
        M = np.array(p["body"].matrix_world)
        v = np.array([x.co[:] for x in me.vertices]) @ M[:3, :3].T + M[:3, 3]
        e.to_mesh_clear()
        d = np.linalg.norm(v - c, axis=1).min()
        if best is None or d < best[0]:
            best = (d, p)
    if best and best[0] < 0.5:
        best[1]["parts"].append(o)

pset = {o for p in people for o in p["parts"]}
setobjs = [o for o in sc.objects if o.type in ("MESH", "CURVE") and o not in pset and not o.hide_render
           and o.visible_get() and not o.name.lower().startswith(("sky", "backdrop")) and not moves(o)]


def mesh_world(o, dg):
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    me.calc_loop_triangles()
    M = np.array(o.matrix_world)
    v = np.array([x.co[:] for x in me.vertices]).reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    t = np.array([x.vertices[:] for x in me.loop_triangles], int).reshape(-1, 3)
    e.to_mesh_clear()
    return v, t


def visible(o):
    return not o.hide_render and all(not c.hide_render for c in o.users_collection)


sc.frame_set(sc.frame_start)
dg = bpy.context.evaluated_depsgraph_get()
setv, sett = [], []
for o in setobjs:
    v, t = mesh_world(o, dg)
    if len(t):
        sett.append(t + sum(len(x) for x in setv))
        setv.append(v)
SET = BVHTree.FromPolygons(np.concatenate(setv).tolist(), np.concatenate(sett).tolist())
for p in people:
    for m in p["body"].modifiers:
        if m.type == "MASK":
            p.setdefault("masks", []).append((m, m.show_viewport))
            m.show_viewport = False  # the whole skin counts for crossing

frames = list(range(sc.frame_start, sc.frame_end + 1, STEP))
if frames[-1] != sc.frame_end:
    frames.append(sc.frame_end)
shift = {p["name"]: np.full((len(frames), 3), np.nan) for p in people}
for i, f in enumerate(frames):
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    now = []
    for p in people:
        if not visible(p["body"]):
            continue
        v, t = mesh_world(p["body"], dg)
        allv = np.concatenate([v] + [mesh_world(o, dg)[0] for o in p["parts"] if o is not p["body"] and visible(o)])
        now.append({"p": p, "v": v, "t": t, "low": allv[np.argmin(allv[:, 2])], "d": np.zeros(3)})
    for rnd in range(ROUNDS):
        for n in now:
            d = n["d"]
            low = n["low"] + d
            # up or down once, from the person's own place (searching again from a raised place would climb onto
            # whatever lies above: rough scanned walls lifted people a metre)
            hit = SET.ray_cast(Vector((low[0], low[1], low[2] + SINK)), Vector((0, 0, -1)), SINK + LIFT + 0.5) if rnd == 0 else (None,)
            if hit[0] is not None:
                gap = low[2] - hit[0].z
                if -SINK < gap < LIFT:
                    d[2] = np.clip(d[2] - (gap - 0.005), -LIFT, SINK)
            out = np.zeros(2)
            for q in n["v"][::12] + d:
                h = SET.find_nearest(Vector(q), 0.4)
                if h[0] is not None:
                    w = np.array(h[0] - Vector(q))
                    nz = np.array(h[1])
                    if (np.array(q) - np.array(h[0])) @ nz < 0 and np.linalg.norm(w) > DEEP and abs(nz[2]) < 0.7:
                        o2 = nz[:2] * (np.linalg.norm(w) + 0.005)
                        if np.linalg.norm(o2) > np.linalg.norm(out):
                            out = o2
            d[:2] += out
        for a in range(len(now)):
            for b in range(a + 1, len(now)):
                A, B = now[a], now[b]
                deep = 0.0
                for X, Y in ((A, B), (B, A)):  # how deep either body is in the other
                    ty = BVHTree.FromPolygons((Y["v"] + Y["d"]).tolist(), Y["t"].tolist())
                    for q in X["v"][::4] + X["d"]:
                        h = ty.find_nearest(Vector(q), 0.3)
                        if h[0] is not None and (Vector(q) - h[0]).dot(h[1]) < 0:
                            deep = max(deep, (Vector(q) - h[0]).length)
                if deep > DEEP:
                    way = (B["v"].mean(0) + B["d"]) - (A["v"].mean(0) + A["d"])
                    way[2] = 0
                    way /= max(np.linalg.norm(way), 1e-6)
                    A["d"] -= way * (deep / 2 + 0.005)
                    B["d"] += way * (deep / 2 + 0.005)
    for n in now:
        shift[n["p"]["name"]][i] = n["d"]

for p in people:
    for m, s in p.get("masks", []):
        m.show_viewport = s
    D = shift[p["name"]]
    ok = ~np.isnan(D[:, 0])
    if not ok.any():
        continue
    D = np.where(ok[:, None], D, 0)
    # smooth over about +-2 frames so the person does not bob, but never let a foot sink more than 2 cm for it
    # (a foot through the floor shows; a foot a little above it hardly does), then ease the raised steps
    def blur(x, sd):
        k = np.exp(-0.5 * (np.arange(-3 * sd, 3 * sd + 1) / sd) ** 2)
        return np.convolve(np.pad(x, len(k) // 2, mode="edge"), k / k.sum(), "valid")
    sm = np.stack([blur(D[:, j], 2.0) for j in range(3)], 1)
    for _ in range(4):
        sm[:, 2] = blur(np.maximum(sm[:, 2], D[:, 2] - 0.02), 1.0)
    sm[:, 2] = np.maximum(sm[:, 2], D[:, 2] - 0.02)
    h = np.linalg.norm(sm[:, :2], axis=1, keepdims=True)
    sm[:, :2] *= np.minimum(1, CAP / np.maximum(h, 1e-6))
    e = bpy.data.objects.new(f"fix_{p['name']}", None)
    p["coll"].objects.link(e)
    for o in p["parts"]:
        if o.parent is None:
            M = o.matrix_world.copy()
            o.parent = e
            o.matrix_world = M
    for f, d in zip(frames, sm):
        e.location = Vector(d)
        e.keyframe_insert("location", frame=f)
    print(f"{p['name']}: up/down {sm[:, 2].min():+.2f}..{sm[:, 2].max():+.2f} m, sideways up to {np.linalg.norm(sm[:, :2], axis=1).max():.2f} m")
bpy.ops.wm.save_as_mainfile(filepath=str(OUT), copy=True)
print("saved", OUT)
