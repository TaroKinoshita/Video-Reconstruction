"""Do the people hold up while they move? Reads only; checks frames spread over the whole clip.

  blender -b --factory-startup SCENE.blend -P people_check.py -- OUTDIR [FRAMES]

A person is the meshes of one child collection of "People" (body = the mesh whose name ends in "_body"); a person counts
at a frame when its body renders there. Per person and frame (FRAMES spread evenly, default 24):
  through_self:  the body passes through itself between parts that are far apart on the body (hand in chest, arm in leg).
                 Pairs of crossing triangles whose corners lie more than REST m apart in the body's first pose; the body
                 is read with its mask modifiers off (clothes hide skin, not the fault).
  through_other: two people's bodies cross.
  through_set:   body points deeper than DEEP m inside a set object (chair, table, wall). Things that move (animated,
                 shape keys, armature: gloves or a coat not filed under People) are worn, not set.
  sitting_on_air: upper body up, hips low (sitting, crouching) and more than 0.25 m above the set surface under them.
  floating / sunk: the lowest point of the person against the set surface below it (feet, shoes).
Writes OUTDIR/people_check.json (faults with frames and where, and yes/no questions) and, for the worst frame of each
kind, OUTDIR/people_<kind>.png from the scene camera with the place marked.
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(argv[0]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
NF = int(argv[1]) if len(argv) > 1 else 24
REST, DEEP, FLOAT, SINK = 0.25, 0.05, 0.05, 0.04
sc = bpy.context.scene
if "People" not in bpy.data.collections:
    (OUT / "people_check.json").write_text(json.dumps({"people": 0, "faults": []}), encoding="utf-8")
    raise SystemExit(0)
P = bpy.data.collections["People"]
groups = [c for c in P.children if c.all_objects] or [P]
people = []
for c in groups:
    meshes = [o for o in c.all_objects if o.type == "MESH"]
    body = next((o for o in meshes if o.name.endswith("_body")), None) or max(meshes, key=lambda o: len(o.data.vertices), default=None)
    if body:
        people.append({"name": c.name, "body": body, "parts": meshes})
for p in people:
    for m in p["body"].modifiers:
        if m.type == "MASK":
            m.show_viewport = False  # the whole skin: clothes hide parts of it but it must still not cross itself
    me = p["body"].data
    p["rest"] = np.array([v.co[:] for v in me.vertices])
    z0, z1 = p["rest"][:, 2].min(), p["rest"][:, 2].max()  # hips: the middle band of the first pose, near its axis
    mid = p["rest"][(p["rest"][:, 2] > z0 + .47 * (z1 - z0)) & (p["rest"][:, 2] < z0 + .53 * (z1 - z0))]
    c = np.median(mid[:, :2], 0) if len(mid) else p["rest"][:, :2].mean(0)
    p["hips"] = np.where((np.abs(p["rest"][:, 2] - (z0 + .5 * (z1 - z0))) < .04 * (z1 - z0))
                         & (np.linalg.norm(p["rest"][:, :2] - c, axis=1) < .12 * (z1 - z0)))[0]
    p["tall"] = z1 - z0
    p["head"] = np.where(p["rest"][:, 2] > z0 + .92 * (z1 - z0))[0]
def moves(o):
    """Worn or carried things (gloves, a coat not filed under People) move with the people; the set stands still."""
    def anim(idb):
        return bool(idb and getattr(idb, "animation_data", None) and (idb.animation_data.action or idb.animation_data.drivers))
    if anim(o) or (o.type == "MESH" and o.data.shape_keys and anim(o.data.shape_keys)):
        return True
    if any(m.type in ("ARMATURE", "MESH_CACHE", "MESH_SEQUENCE_CACHE") for m in getattr(o, "modifiers", [])):
        return True
    return bool(o.parent and o.parent.type == "ARMATURE") or bool(o.parent and moves(o.parent))


pset = {o for p in people for o in p["parts"]}
setobjs = [o for o in sc.objects if o.type in ("MESH", "CURVE") and o not in pset and not o.hide_render
           and o.visible_get() and not o.name.lower().startswith(("sky", "backdrop")) and not moves(o)]


def mesh_world(o, dg):
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    me.calc_loop_triangles()
    M = np.array(o.matrix_world)
    v = np.array([x.co[:] for x in me.vertices]) if len(me.vertices) else np.zeros((0, 3))
    v = v @ M[:3, :3].T + M[:3, 3]
    t = np.array([x.vertices[:] for x in me.loop_triangles], int).reshape(-1, 3)
    e.to_mesh_clear()
    return v, t


def visible(o):
    return not o.hide_render and all(not c.hide_render for c in o.users_collection)


frames = sorted(set(np.linspace(sc.frame_start, sc.frame_end, NF).round().astype(int).tolist()))
faults, worst = [], {}
sc.frame_set(frames[0])
dg = bpy.context.evaluated_depsgraph_get()
setv, sett, owner = [], [], []
for o in setobjs:  # the set does not move here (people do): one tree for all frames
    v, t = mesh_world(o, dg)
    if len(t):
        sett.append(t + sum(len(x) for x in setv))
        setv.append(v)
        owner += [o.name] * len(t)
SET = BVHTree.FromPolygons(np.concatenate(setv).tolist(), np.concatenate(sett).tolist()) if setv else None


def add(kind, who, f, where, amount, note):
    faults.append({"kind": kind, "who": who, "frame": int(f), "where": [round(float(x), 2) for x in where], "amount": round(float(amount), 3), "note": note})
    if kind not in worst or amount > worst[kind][0]:
        worst[kind] = (amount, f, where)


for f in frames:
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    now = []
    for p in people:
        if not visible(p["body"]):
            continue
        v, t = mesh_world(p["body"], dg)
        if len(v) != len(p["rest"]):
            continue
        tree = BVHTree.FromPolygons(v.tolist(), t.tolist())
        now.append((p, v, t, tree))
        # through itself: crossing triangles from far-apart parts of the body
        far = []
        for a, b in tree.overlap(tree):
            ra, rb = p["rest"][t[a]].mean(0), p["rest"][t[b]].mean(0)
            if np.linalg.norm(ra - rb) > REST:
                far.append(v[t[a]].mean(0))
        if len(far) >= 3:
            add("through_self", p["name"], f, np.mean(far, 0), len(far), f"{len(far)} crossing pieces of skin from far-apart parts")
        allv = np.concatenate([v] + [mesh_world(o, dg)[0] for o in p["parts"] if o is not p["body"] and visible(o)])
        if SET is None:
            continue
        # through the set
        deep = []
        for q in v[::15]:
            hit = SET.find_nearest(Vector(q), 0.4)
            if hit[0] is not None:
                d = Vector(q) - hit[0]
                if d.dot(hit[1]) < 0 and d.length > DEEP:
                    deep.append((d.length, q, owner[hit[2]]))
        if len(deep) >= 5:
            d, q, what = max(deep, key=lambda x: x[0])
            add("through_set", p["name"], f, q, d, f"{len(deep)} body points inside the set, deepest {d:.2f} m in {what}")
        # feet against the surface below
        low = allv[np.argmin(allv[:, 2])]
        hit = SET.ray_cast(Vector((low[0], low[1], low[2] + 0.5)), Vector((0, 0, -1)), 3.0)
        grounded = hit[0] is not None and low[2] - hit[0].z < FLOAT * 3  # in the air (a leap, a dive) nobody sits
        if len(p["hips"]) and grounded:  # upper body up, hips low (sitting, crouching), nothing under the hips
            h = v[p["hips"]].mean(0)
            upright = v[p["head"]].mean(0)[2] - h[2] > .25 * p["tall"]
            if upright and h[2] - low[2] < .35 * p["tall"]:
                under = SET.ray_cast(Vector((h[0], h[1], h[2])), Vector((0, 0, -1)), 3.0)
                gap = h[2] - (under[0].z if under[0] is not None else low[2])
                if gap > .25:
                    add("sitting_on_air", p["name"], f, h, gap, f"hips {gap:.2f} m above the nearest surface below them")
        if hit[0] is not None:
            gap = low[2] - hit[0].z
            if gap > FLOAT:
                add("floating", p["name"], f, low, gap, f"lowest point {gap:.2f} m above the surface below")
            elif gap < -SINK:
                add("sunk", p["name"], f, low, -gap, f"lowest point {-gap:.2f} m below the surface")
    for i in range(len(now)):
        for j in range(i + 1, len(now)):
            ov = now[i][3].overlap(now[j][3])
            if len(ov) >= 3:
                q = np.mean([now[i][1][now[i][2][a]].mean(0) for a, _ in ov], 0)
                add("through_other", f"{now[i][0]['name']}+{now[j][0]['name']}", f, q, len(ov), f"{len(ov)} crossing pieces of two people")

# one picture per kind: the scene camera at the worst frame, the place ringed
cam = sc.camera
if cam is not None:
    from bpy_extras.object_utils import world_to_camera_view
    sc.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 640, int(640 * sc.render.resolution_y / max(sc.render.resolution_x, 1)), 100
    for kind, (amount, f, where) in worst.items():
        sc.frame_set(f)
        uv = world_to_camera_view(sc, cam, Vector(where))
        path = OUT / f"people_{kind}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        if 0 <= uv.x <= 1 and 0 <= uv.y <= 1 and uv.z > 0:  # red ring (image rows run bottom-up in Blender)
            img = bpy.data.images.load(str(path))
            w, h = img.size
            px = np.array(img.pixels[:]).reshape(h, w, 4)
            yy, xx = np.mgrid[:h, :w]
            r = np.hypot(xx - uv.x * w, yy - uv.y * h)
            px[(r > 26) & (r < 31)] = (1, 0, 0, 1)
            img.pixels[:] = px.ravel()
            img.save()

kinds = {k: sorted({x["frame"] for x in faults if x["kind"] == k}) for k in ("through_self", "through_other", "through_set", "floating", "sunk", "sitting_on_air")}
questions = {
    "Does every body stay whole (no hand or arm inside its own body)?": not kinds["through_self"],
    "Do the people keep clear of each other?": not kinds["through_other"],
    "Do the people keep clear of furniture and walls?": not kinds["through_set"],
    "Do the feet stand on the floor (not floating) in most frames?": len(kinds["floating"]) <= len(frames) * 0.3,
    "Do the feet stay above the floor (not sunk)?": not kinds["sunk"],
    "Is there a seat under everyone who sits or crouches?": not kinds["sitting_on_air"],
}
(OUT / "people_check.json").write_text(json.dumps({"people": [p["name"] for p in people], "frames": frames, "frames_with": kinds,
                                                  "questions": questions, "faults": faults}, indent=1), encoding="utf-8")
for q, ok in questions.items():
    print(("yes  " if ok else "NO   ") + q)
# as CHECK lines (MAVE's rule: a fault is fixed, or named in the set's LEFT_OUT, by person or "person kind", with why:
# someone jumping, riding, on something the film does not show)
left_out = json.loads(sc.get("left_out", "{}"))
FEET_OFF = 0.15  # MAVE: feet off the surface under them by more than this (the json keeps the finer faults)
big = [x for x in faults if x["kind"] not in ("floating", "sunk") or x["amount"] > FEET_OFF]
for (k_, who_), fr_ in sorted({(x["kind"], x["who"]): None for x in big}.items()):
    frs = sorted({x["frame"] for x in big if x["kind"] == k_ and x["who"] == who_})
    if k_ == "floating" and len(frs) <= len(frames) * 0.3:
        continue  # a lifted foot in a few frames is a step, not a fault
    why = left_out.get(f"{who_} {k_}") or left_out.get(who_)
    print(f"CHECK {'named' if why else 'people'} | {who_} {k_} | " + (why or f"frames {frs}"))
for k, fr in kinds.items():
    if fr:
        print(f"{k}: frames {fr}")
