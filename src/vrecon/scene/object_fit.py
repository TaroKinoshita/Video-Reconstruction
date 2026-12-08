"""Fit each thing of the set to the film: shift, size and turn it so that what the film camera sees of it lies on the
film's own outline of that thing. Writes a new .blend (the input is never changed) and a report with pictures.

  blender -b --factory-startup SCENE.blend -P object_fit.py -- MASKS.npz OUTDIR [FRAME_OFFSET]

MASKS.npz: per sampled film frame, which film thing each grid point shows (stage_plan.py's attention/masks.npz:
frame, lab (frames x H x W, thing number + 1, 0 = none), uv (film pixel of each grid point), size (film W, H)).
Scene frame = film frame + FRAME_OFFSET (default: the scene's first frame).

Things: the children of "SetRoot" that hold meshes and are smaller than BIG m (walls, floors, ceilings stay). Their
surfaces are sampled once; every frame the whole set is splatted into a depth buffer from the scene camera, so a thing
counts only where nothing stands in front of it. Where the scene's people cover the picture nothing is scored.
Each thing is paired with the film thing of its own kind (KINDS: the film's class word against the words of the
thing's name) that its visible outline overlaps most (at least MIN_IOU, else it is left alone). Things that pair with
the same film thing (parts of one piece: a hutch and its chest) are fitted together as one unit, by shift and turn
only, so the parts stay together and keep their sizes. A thing alone on its film thing is fitted by a pattern search over shift (x, y in the set's axes), size (x, y, z, about the thing's own origin, so a thing on
the floor stays on it) and turn (about the vertical), within LIMITS, raises the overlap (IoU over the frames that show
it). A change is kept only if the overlap rises by at least GAIN; things are fitted one at a time, the largest first,
each against the others as already fitted. Locked things (custom property "locked") are not touched.
OUTDIR: fitted.blend, object_fit.json (per thing: film thing, overlap before/after, change), fit_<frame>.png
(film outline of fitted things in green, the scene's before in red, after in blue, on the grid).
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
MASKS, OUT = Path(argv[0]).resolve(), Path(argv[1]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
sc = bpy.context.scene
OFFSET = int(argv[2]) if len(argv) > 2 else sc.frame_start
BIG, MIN_IOU, GAIN, STEP_M = 3.0, 0.15, 0.03, 0.02  # m; sampling spacing of thing surfaces
KINDS = {  # film class word: words that may name the same kind of thing in a scene
    "cabinet": "cabinet cupboard secretary chest dresser wardrobe sideboard bureau drawer drawers hutch commode buffet",
    "shelf": "shelf shelves bookcase bookshelf", "painting": "painting picture print frame portrait poster artwork",
    "chandelier": "chandelier pendant", "lamp": "lamp light sconce lantern", "plant": "plant palm fern tree pot planter",
    "flower": "flower flowers vase bouquet", "curtain": "curtain curtains drape drapes drapery",
    "table": "table console desk", "chair": "chair armchair seat stool", "sofa": "sofa couch settee",
    "bed": "bed", "mirror": "mirror", "door": "door", "window": "window", "rug": "rug carpet", "box": "box crate",
}
LIMITS = {"dx": 0.6, "dy": 0.6, "sx": 0.4, "sy": 0.4, "sz": 0.4, "yaw": 0.35}  # m, relative size, rad

M = np.load(MASKS)
LAB, FR = M["lab"].astype(int), M["frame"]
UV = M["uv"]
FW, FH = [int(x) for x in M["size"]]
H, W = LAB.shape[1:]
u0, du = UV[0, 0, 0, 0], UV[0, 0, 1, 0] - UV[0, 0, 0, 0]
v0, dv = UV[0, 0, 0, 1], UV[0, 1, 0, 1] - UV[0, 0, 0, 1]
root = bpy.data.objects["SetRoot"]
dg = bpy.context.evaluated_depsgraph_get()


def same_kind(name, film):
    """Does the scene thing's name say the same kind of thing as the film class (film ids look like "cabinet_2")?"""
    words = set(w for w in "".join(c if c.isalpha() else " " for c in name.lower()).split())
    cls = "".join(c if c.isalpha() else " " for c in film.lower()).split()
    cls = cls[0] if cls else ""
    return bool(words & set(KINDS.get(cls, cls).split()))


def samples(objs, step):
    """Points on the surfaces of objs (world), about one per step x step m."""
    out = []
    for o in objs:
        if o.type not in ("MESH", "CURVE") or o.hide_render:
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        if not len(me.loop_triangles):
            e.to_mesh_clear()
            continue
        v = np.array([x.co[:] for x in me.vertices])
        t = np.array([x.vertices[:] for x in me.loop_triangles])
        e.to_mesh_clear()
        mw = np.array(o.matrix_world)
        v = v @ mw[:3, :3].T + mw[:3, 3]
        a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
        area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
        n = np.minimum(np.ceil(area / step**2).astype(int), 400)
        k = np.repeat(np.arange(len(t)), n)
        r1, r2 = np.random.rand(len(k)), np.random.rand(len(k))
        s = np.sqrt(r1)
        out.append(a[k] * (1 - s)[:, None] + b[k] * (s * (1 - r2))[:, None] + c[k] * (s * r2)[:, None])
        out.append(v)
    return np.concatenate(out) if out else np.zeros((0, 3))


def meshes_under(o):
    return [o] + list(o.children_recursive)


things, static = [], []
for o in root.children:
    parts = [x for x in meshes_under(o) if x.type in ("MESH", "CURVE") and not x.hide_render]
    if not parts:
        continue
    P = samples(parts, STEP_M)
    if not len(P):
        continue
    ext = P.max(0) - P.min(0)
    if ext.max() > BIG or o.get("locked"):
        static.append(P)
        continue
    loc, rot, scl = o.matrix_world.decompose()
    R, S = np.array(rot.to_matrix()), np.array(scl)
    things.append({"obj": o, "P": P, "loc": np.array(loc), "R": R, "S": S,
                   "local": ((P - np.array(loc)) @ R) / S})  # in the thing's own unscaled axes
people = []
if "People" in bpy.data.collections:
    for o in bpy.data.collections["People"].all_objects:
        people.append(o)
STATIC = samples([o for o in sc.objects if o.type in ("MESH", "CURVE") and not o.hide_render and o not in people
                  and not any(o == t["obj"] or o in t["obj"].children_recursive for t in things)
                  and o.name not in [x.name for x in people]], 0.05)
print(f"{len(things)} things to fit, {len(STATIC)} points of the rest of the set")

# cameras of the sampled frames (film pixel projection)
cam = sc.camera
cams = []
for f in FR:
    sc.frame_set(int(f) + OFFSET)
    w2c = np.array(cam.matrix_world.inverted())
    fpx = cam.data.lens / cam.data.sensor_width * FW  # sensor fit AUTO, landscape: width
    ppl = samples([o for o in people if o.type == "MESH" and not o.hide_render
                   and all(not c.hide_render for c in o.users_collection)], 0.03) if people else np.zeros((0, 3))
    cams.append((w2c, fpx, ppl))


def project(P, k):
    """Grid cells and depths of world points P in sampled frame k."""
    w2c, fpx, _ = cams[k]
    q = P @ w2c[:3, :3].T + w2c[:3, 3]
    z = -q[:, 2]
    ok = z > 0.05
    u = fpx * q[:, 0] / np.where(ok, z, 1) + FW / 2
    v = FH / 2 - fpx * q[:, 1] / np.where(ok, z, 1)
    j = np.round((u - u0) / du).astype(int)
    i = np.round((v - v0) / dv).astype(int)
    ok &= (i >= -1) & (i <= H) & (j >= -1) & (j <= W)
    return i[ok], j[ok], z[ok]


def zbuf(P, k):
    """Depth buffer of points P, each splatted on 3 x 3 cells (closes the gaps between samples)."""
    Z = np.full((H, W), np.inf)
    i, j, z = project(P, k)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            ii, jj = i + a, j + b
            m = (ii >= 0) & (ii < H) & (jj >= 0) & (jj < W)
            np.minimum.at(Z, (ii[m], jj[m]), z[m])
    return Z


def place(t, p):
    """World points of thing t with parameters p = (dx, dy, sx, sy, sz, yaw), shift in the set's axes."""
    R0 = np.array(root.matrix_world.to_3x3().normalized())
    rz = np.array(Matrix.Rotation(p[5], 3, "Z"))
    L = t["local"] * t["S"] * np.array([1 + p[2], 1 + p[3], 1 + p[4]])  # as Blender: location, rotation, then size
    return L @ (t["R"] @ rz).T + t["loc"] + R0 @ np.array([p[0], p[1], 0.0])


cover = [zbuf(c[2], k) < np.inf if len(c[2]) else np.zeros((H, W), bool) for k, c in enumerate(cams)]  # people: no score
ZS = [zbuf(STATIC, k) for k in range(len(cams))]
for t in things:
    t["Z"] = [zbuf(t["P"], k) for k in range(len(cams))]
things.sort(key=lambda t: -np.ptp(t["P"], 0).prod())
report = []
R0 = np.array(root.matrix_world.to_3x3().normalized())


def unit_place(u, p):
    """World points of a unit: one thing by place(); a group shifted and turned about its middle."""
    if len(u["things"]) == 1:
        return place(u["things"][0], p)
    rz = np.array(Matrix.Rotation(p[5], 3, "Z"))
    Rw = R0 @ rz @ R0.T  # turn about the set's vertical
    return (u["P"] - u["pivot"]) @ Rw.T + u["pivot"] + R0 @ np.array([p[0], p[1], 0.0])


def unit_seen(u, p, k, Zo):
    Zt = zbuf(unit_place(u, p), k)
    return (Zt < Zo + 0.02) & (Zt < np.inf)


def unit_iou(u, p, target, frames, Zos):
    a = b = 0.0
    for k in frames:
        s = unit_seen(u, p, k, Zos[k]) & ~cover[k]
        g = (LAB[k] == target) & ~cover[k]
        a += (s & g).sum()
        b += (s | g).sum()
    return a / b if b else 0.0


def unit_others(u, k):
    Z = ZS[k].copy()
    for t in things:
        if t not in u["things"]:
            Z = np.minimum(Z, t["Z"][k])
    return Z


def tris(objs):
    """World vertices and triangles of objs (evaluated)."""
    V, T, n = [], [], 0
    for o in objs:
        if o.type not in ("MESH", "CURVE") or o.hide_render:
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        v = np.array([x.co[:] for x in me.vertices]).reshape(-1, 3)
        t = np.array([x.vertices[:] for x in me.loop_triangles]).reshape(-1, 3)
        e.to_mesh_clear()
        mw = np.array(o.matrix_world)
        V.append(v @ mw[:3, :3].T + mw[:3, 3])
        T.append(t + n)
        n += len(v)
    return (np.concatenate(V), np.concatenate(T)) if V else (np.zeros((0, 3)), np.zeros((0, 3), int))


def carried(u, X, p):
    """World points X of unit u (as they are now) after parameters p: the same map as unit_place."""
    if len(u["things"]) == 1:
        t = u["things"][0]
        L = ((X - t["loc"]) @ t["R"]) / t["S"]
        return place({**t, "local": L}, p)
    rz = np.array(Matrix.Rotation(p[5], 3, "Z"))
    return (X - u["pivot"]) @ (R0 @ rz @ R0.T).T + u["pivot"] + R0 @ np.array([p[0], p[1], 0.0])


OTHER_BVH = {}


def bvh_of(o):
    key = (o.name, tuple(round(x, 5) for x in np.array(o.matrix_world).ravel()))
    if key not in OTHER_BVH:
        V, T = tris([o])
        OTHER_BVH[key] = BVHTree.FromPolygons(V.tolist(), T.tolist()) if len(T) else None
    return OTHER_BVH[key]


def contacts(u, p, near):
    """Per nearby object: how many triangle pairs the unit (moved by p) crosses."""
    V, T = u["mesh"]
    if not len(T):
        return {}
    b = BVHTree.FromPolygons(carried(u, V, p).tolist(), T.tolist())
    out = {}
    for o in near:
        ob = bvh_of(o)
        if ob is not None:
            out[o.name] = len(b.overlap(ob))
    return out


def collides(u, p, base, near):
    now = contacts(u, p, near)
    return any(c > 1.2 * base.get(n, 0) + 5 for n, c in now.items())


# 1. pair every thing with a film thing of its own kind
for t in things:
    u = {"things": [t], "P": t["P"]}
    Zos = [unit_others(u, k) for k in range(len(cams))]
    vis = [unit_seen(u, np.zeros(6), k, Zos[k]) & ~cover[k] for k in range(len(cams))]
    frames = [k for k in range(len(cams)) if vis[k].sum() >= 20]
    name = t["obj"].name
    if not frames:
        continue
    cands = [c for c in np.unique(np.concatenate([LAB[k][vis[k]] for k in frames])) if c > 0]
    kind = [c for c in cands if same_kind(name, str(M["ids"][c - 1]))]
    if not kind:
        report.append({"thing": name, "kept": "no film thing of its kind under it",
                       "film_under": sorted(set(str(M["ids"][c - 1]) for c in cands))[:6]})
        continue
    t["pair"] = max(kind, key=lambda c: unit_iou(u, np.zeros(6), c, frames, Zos))
# 2. units: things on the same film thing go together
units = {}
for t in things:
    if "pair" in t:
        units.setdefault(t["pair"], []).append(t)
order = sorted(units.items(), key=lambda kv: -np.ptp(np.concatenate([t["P"] for t in kv[1]]), 0).prod())
for best, members in order:
    P = np.concatenate([t["P"] for t in members])
    u = {"things": members, "P": P, "pivot": np.array([*(P.min(0) + P.max(0))[:2] / 2, P.min(0)[2]])}
    Zos = [unit_others(u, k) for k in range(len(cams))]
    frames = sorted({k for k in range(len(cams))
                     if (unit_seen(u, np.zeros(6), k, Zos[k]) & ~cover[k]).sum() >= 20
                     or ((LAB[k] == best) & ~cover[k]).sum() >= 20})
    p0 = np.zeros(6)
    s0 = unit_iou(u, p0, best, frames, Zos)
    names = [t["obj"].name for t in members]
    film = str(M["ids"][best - 1])
    if s0 < MIN_IOU:
        report.append({"thing": "+".join(names), "film": film, "iou": round(s0, 3), "kept": "too far from its film thing"})
        continue
    # no new collisions: a search step that pushes the unit into a wall or another thing is refused
    mine = {x for t in members for x in meshes_under(t["obj"])}
    u["mesh"] = tris(list(mine))
    lo_, hi_ = P.min(0) - 0.8, P.max(0) + 0.8
    near = []
    for o in sc.objects:
        if o in mine or o.type != "MESH" or o.hide_render or o in people:
            continue
        bb = np.array([o.matrix_world @ Vector(c) for c in o.bound_box])
        if (bb.max(0) >= lo_).all() and (bb.min(0) <= hi_).all():
            near.append(o)
    base = contacts(u, p0, near)
    refused = 0
    keys = list(LIMITS) if len(members) == 1 else ["dx", "dy", "yaw"]
    idx = {k: n for n, k in enumerate(LIMITS)}
    p, s, step = p0.copy(), s0, 0.5
    while step > 0.06:  # pattern search: try each parameter up and down by a share of its limit
        moved = False
        for key in keys:
            n = idx[key]
            for sign in (1, -1):
                q = p.copy()
                q[n] = np.clip(q[n] + sign * step * LIMITS[key], -LIMITS[key], LIMITS[key])
                sq = unit_iou(u, q, best, frames, Zos)
                if sq > s + 1e-4:
                    if collides(u, q, base, near):
                        refused += 1
                        continue
                    p, s, moved = q, sq, True
        if not moved:
            step /= 2
    keep = s - s0 >= GAIN
    rec = {"thing": "+".join(names), "film": film, "iou_before": round(s0, 3), "iou_after": round(s, 3),
           "kept": bool(keep), "shift_m": [round(float(x), 2) for x in p[:2]], "size": [round(1 + float(x), 2) for x in p[2:5]],
           "turn_deg": round(float(np.degrees(p[5])), 1), "frames": len(frames), "steps_refused_for_collision": refused}
    report.append(rec)
    print(rec)
    if not keep:
        continue
    before = [unit_seen(u, p0, k, Zos[k]) for k in range(len(cams))]
    after = [unit_seen(u, p, k, Zos[k]) for k in range(len(cams))]
    rz = Matrix.Rotation(p[5], 3, "Z")
    piv_local = root.matrix_world.inverted() @ Vector(u["pivot"])
    for t in members:
        o = t["obj"]
        if len(members) == 1:
            o.location = o.location + Vector((p[0], p[1], 0))  # the parent's axes are the set's axes
            o.scale = Vector((o.scale.x * (1 + p[2]), o.scale.y * (1 + p[3]), o.scale.z * (1 + p[4])))
            t["P"] = place(t, p)
        else:  # turn the part about the unit's middle (in the parent's axes), then shift
            o.location = piv_local + rz @ (o.location - piv_local) + Vector((p[0], p[1], 0))
            t["P"] = (t["P"] - u["pivot"]) @ (R0 @ np.array(rz) @ R0.T).T + u["pivot"] + R0 @ np.array([p[0], p[1], 0.0])
        o.rotation_euler.z += p[5]
        t["Z"] = [zbuf(t["P"], k) for k in range(len(cams))]
    members[0]["before"], members[0]["after"], members[0]["film"] = before, after, best

# pictures: a few frames, film outline (green) of fitted things, scene before (red) and after (blue)
fitted = [t for t in things if "after" in t]
for k in np.linspace(0, len(cams) - 1, 4).round().astype(int):
    im = np.full((H, W, 3), 30, np.uint8)
    for t in fitted:
        g = LAB[k] == t["film"]
        im[g] = (0, 120, 0)
        im[t["before"][k] & ~g] = (160, 40, 40)
        im[t["after"][k] & ~g] = (40, 80, 200)
        im[t["after"][k] & g] = (60, 220, 120)
    img = bpy.data.images.new(f"fit{k}", W, H)
    px = np.concatenate([im[::-1] / 255.0, np.ones((H, W, 1))], 2)
    img.pixels[:] = px.ravel()
    img.filepath_raw = str(OUT / f"fit_{int(FR[k])}.png")
    img.file_format = "PNG"
    img.save()
for t in things:
    t.pop("Z", None)
(OUT / "object_fit.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "fitted.blend"), copy=True)
print(f"fitted {len(fitted)} of {len(things)} things; saved", OUT / "fitted.blend")
