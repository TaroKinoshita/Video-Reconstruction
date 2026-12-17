"""Take a body out of itself (a leg through an arm, a hand in the chest) in every pose of the clip; the clothes follow.
Writes a new .blend; the input is never changed.

  blender -b --factory-startup SCENE.blend -P pose_fix.py -- OUT.blend

People as in people_check.py. A person's poses are shape keys of the body (one key per pose, "Basis" = rest); the
clothes carry keys of the same names. For every key: first, the limb takes the in-between of the nearest sound poses before and after (a measured pose
that goes wrong is mostly a short slip; a deep crossing has no clear way out for a push), moved so the rest of the body lies on this pose's body, kept if it crosses less. No change is kept that stretches any
edge more than TEAR times its rest length, or more than the pose already did (a fix that tears the skin is worse than
the crossing). Then
the triangles that cross between parts far apart on the body
(more than REST m in the rest pose) are found and split in two groups by where they lie at rest; the group farther from
the body's middle moves (a limb moves, not the chest). Its points that lie inside the rest of the body are pushed out
along that surface (depth + GAP); the push spreads smoothly over the points nearby at rest (within SPREAD m, Gaussian),
so the limb bends a little instead of tearing. Up to ROUNDS rounds per key. Every point of the clothes moves like the
body point nearest to it at rest (when within CLOTH m), so sleeves and trousers go with the arm and leg.
Then two people: at each key's frame (where each person stands, people_fix shifts included) the person whose crossing
part is farther from their own middle (a hand, an arm) has it pushed out of the other body the same way.
Then every frame between two poses (a blend of them, which may cross although neither pose does: an arm swinging past
the chest): where the body crosses itself it is pushed out the same way, and the push is kept as a key "fix_fNNNN" (the
clothes get one too) that is on at that frame and fades out over BUMP frames each side.
Prints per person (and pair) how many poses crossed before and after.
"""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(argv[0]).resolve()
REST, GAP, SPREAD, ROUNDS, CLOTH, TEAR = 0.25, 0.01, 0.12, 4, 0.12, 1.4
P = bpy.data.collections["People"]
groups = [c for c in P.children if c.all_objects] or [P]


def tris(me):
    me.calc_loop_triangles()
    return np.array([t.vertices[:] for t in me.loop_triangles], int).reshape(-1, 3)


def kd(points):
    k = KDTree(len(points))
    for i, p in enumerate(points):
        k.insert(Vector(p), i)
    k.balance()
    return k


def crossing(V, T, rest):
    """Triangle pairs that cross, from parts far apart at rest."""
    tree = BVHTree.FromPolygons(V.tolist(), T.tolist())
    rc = rest[T].mean(1)
    return [(a, b) for a, b in tree.overlap(tree) if np.linalg.norm(rc[a] - rc[b]) > REST]


def spread(V, rest, rk, push):
    """Every point near the pushed ones at rest takes a Gaussian-weighted share of their push (full at a pushed point)."""
    src = np.array(list(push))
    D = np.array([push[i] for i in src])
    d = np.zeros_like(V)
    sk = kd(rest[src])
    for _, j, _ in rk.find_range(Vector(rest[src].mean(0)), SPREAD * 3 + np.ptp(rest[src], 0).max()):
        ns = sk.find_n(Vector(rest[j]), 8)
        w = np.array([np.exp(-0.5 * (dist / (SPREAD / 2)) ** 2) for _, _, dist in ns])
        if w.sum() < 1e-3:
            continue
        d[j] = (w[:, None] * np.array([D[k] for _, k, _ in ns])).sum(0) / w.sum() * w.max()
    return d


def out_of(V, pts, tree, off=np.zeros(3)):
    """Push for the points pts of V that lie inside the surface of tree (V shifted by off into the tree's space)."""
    push = {}
    for i in pts:
        q = Vector(V[i] + off)
        h = tree.find_nearest(q, 0.3)
        if h[0] is not None and (q - h[0]).dot(h[1]) < 0:
            push[i] = np.array(h[1]) * ((q - h[0]).length + GAP)
    return push


def store(p, name, V, total):
    """Write a pose back to the body and move the clothes with it."""
    p["keys"][name].data.foreach_set("co", V.ravel())
    for blocks, idx, ok in p["cloth"]:
        if name in blocks:
            G = np.array([v.co[:] for v in blocks[name].data])
            G[ok] += total[idx[ok]]
            blocks[name].data.foreach_set("co", G.ravel())


sc = bpy.context.scene


def key_frames(body):
    """Frame of each pose key: where its value curve peaks (keys may be named by the cut's own frame numbers)."""
    from bpy_extras import anim_utils
    sk = body.data.shape_keys
    ad = sk.animation_data
    out = {}
    if not (ad and ad.action):
        return out
    bag = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    for fc in bag.fcurves if bag else []:
        if fc.data_path.startswith('key_blocks["') and fc.data_path.endswith('"].value') and len(fc.keyframe_points):
            k = max(fc.keyframe_points, key=lambda q: q.co[1])
            out[int(round(k.co[0]))] = fc.data_path[12:-8]
    return out


def shown(o):
    return not o.hide_render and all(not c.hide_render for c in o.users_collection)


def moves(o):
    """Worn or carried things (gloves, a coat not filed under People) move with the people; the set stands still."""
    def anim(idb):
        return bool(idb and getattr(idb, "animation_data", None) and (idb.animation_data.action or idb.animation_data.drivers))
    if anim(o) or (o.type == "MESH" and o.data.shape_keys and anim(o.data.shape_keys)):
        return True
    if any(m.type in ("ARMATURE", "MESH_CACHE", "MESH_SEQUENCE_CACHE") for m in getattr(o, "modifiers", [])):
        return True
    return bool(o.parent and o.parent.type == "ARMATURE") or bool(o.parent and moves(o.parent))


worn = [o for o in sc.objects if o.type == "MESH" and o.data.shape_keys and moves(o)
        and not any(o.name in c.all_objects for c in groups)]
people = []
for c in groups:
    meshes = [o for o in c.all_objects if o.type == "MESH"]
    body = next((o for o in meshes if o.name.endswith("_body")), None)
    if body is None or not body.data.shape_keys:
        continue
    keys = body.data.shape_keys.key_blocks
    rest = np.array([v.co[:] for v in keys[0].data])
    rk = kd(rest)
    cloth = []  # (key blocks of a garment, index of the nearest body point at rest per garment point, used)
    for o in meshes:
        if o is body or not o.data.shape_keys:
            continue
        g = np.array([v.co[:] for v in o.data.shape_keys.key_blocks[0].data])
        near = [rk.find(Vector(q)) for q in g]
        cloth.append((o.data.shape_keys.key_blocks, np.array([n[1] for n in near]), np.array([n[2] < CLOTH for n in near])))
    for o in list(worn):  # worn things filed outside People, with the same pose keys: the nearest body at rest
        g = np.array([v.co[:] for v in o.data.shape_keys.key_blocks[0].data])
        near = [rk.find(Vector(q)) for q in g[:: max(1, len(g) // 200)]]
        if np.median([n[2] for n in near]) < CLOTH and o.data.shape_keys.key_blocks[1:2] and o.data.shape_keys.key_blocks[1].name in keys:
            near = [rk.find(Vector(q)) for q in g]
            cloth.append((o.data.shape_keys.key_blocks, np.array([n[1] for n in near]), np.array([n[2] < CLOTH for n in near])))
            worn.remove(o)
    T = tris(body.data)
    E = np.unique(np.sort(np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], 1), axis=0)
    people.append({"E": E, "name": c.name, "body": body, "keys": keys, "rest": rest, "rk": rk, "T": T, "rc": rest[T].mean(1),
                   "mid": rest.mean(0), "cloth": cloth})

def fit(A, B):
    """Rotation R and shift t that put points A on points B (least squares)."""
    ca, cb = A.mean(0), B.mean(0)
    U, _, Wt = np.linalg.svd((A - ca).T @ (B - cb))
    R = (U @ Wt).T
    if np.linalg.det(R) < 0:
        Wt[-1] *= -1
        R = (U @ Wt).T
    return R, cb - ca @ R.T


def torn(V, V0, E):
    """Largest stretch of an edge against V0 (1 = unchanged)."""
    a = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)
    b = np.linalg.norm(V0[E[:, 0]] - V0[E[:, 1]], axis=1)
    r = a / np.maximum(b, 1e-6)
    return float(np.max(np.maximum(r, 1 / np.maximum(r, 1e-6))))


def limb(pairs, rc, mid):
    """Of the two groups of crossing triangles (split by place at rest), the one farther from the body's middle."""
    ts = np.array(pairs)
    ca, cb = rc[ts[:, 0]].mean(0), rc[ts[:, 1]].mean(0)
    side, tri = np.r_[rc[ts[:, 0]], rc[ts[:, 1]]], np.r_[ts[:, 0], ts[:, 1]]
    ga = np.linalg.norm(side - ca, axis=1) < np.linalg.norm(side - cb, axis=1)
    A, B = np.unique(tri[ga]), np.unique(tri[~ga])
    return A if np.linalg.norm(rc[A].mean(0) - mid) > np.linalg.norm(rc[B].mean(0) - mid) else B


for p in people:  # 1. each body out of itself
    T, rc, rest, mid = p["T"], p["rc"], p["rest"], p["mid"]
    before = after = 0
    order = [kb for kb in p["keys"][1:]]
    poses = [np.array([v.co[:] for v in kb.data]) for kb in order]
    bad = [len(crossing(V, T, rest)) >= 3 for V in poses]
    for n, kb in enumerate(order):
        V = poses[n].copy()
        pairs = crossing(V, T, rest)
        if len(pairs) < 3:
            continue
        before += 1
        total = np.zeros_like(V)
        # a measured pose that goes wrong is mostly a short slip: first give the limb the in-between of the nearest
        # sound poses before and after (deep crossings have no clear way out for a push)
        lo = next((i for i in range(n - 1, -1, -1) if not bad[i]), None)
        hi = next((i for i in range(n + 1, len(order)) if not bad[i]), None)
        if lo is not None or hi is not None:
            mov = np.unique(T[limb(pairs, rc, mid)])
            fixed = np.ones(len(V), bool)
            fixed[mov] = False

            def here(i):  # a sound pose moved so that its body (all but the limb) lies on this pose's body
                R, t = fit(poses[i][fixed], V[fixed])
                return poses[i] @ R.T + t
            if lo is None or hi is None:
                tgt = here(lo if hi is None else hi)
            else:
                a = (n - lo) / (hi - lo)
                tgt = (1 - a) * here(lo) + a * here(hi)
            mk = kd(rest[mov])  # the crossing limb fully, fading over SPREAD from it at rest (so not the head)
            near = np.array([mk.find(Vector(q))[2] for q in rest])
            w = np.clip((SPREAD - near) / SPREAD * 2, 0, 1)[:, None]
            d = w * (tgt - V)
            V2 = V + d
            if len(crossing(V2, T, rest)) < len(pairs) and torn(V2, rest, p["E"]) <= max(TEAR, torn(V, rest, p["E"])):
                V, total = V2, total + d
                pairs = crossing(V, T, rest)
        for _ in range(ROUNDS):
            if len(pairs) < 3:
                break
            mov = limb(pairs, rc, mid)  # the limb moves, not the chest
            far = np.linalg.norm(rc - rc[mov].mean(0), axis=1) > REST * 0.8  # the body without the limb's own surroundings
            push = out_of(V, np.unique(T[mov]), BVHTree.FromPolygons(V.tolist(), T[far].tolist()))
            if not push:
                break
            d = spread(V, rest, p["rk"], push)
            if torn(V + d, rest, p["E"]) > max(TEAR, torn(V, rest, p["E"])):
                break
            V, total = V + d, total + d
            pairs = crossing(V, T, rest)
            if len(pairs) < 3:
                break
        after += len(pairs) >= 3
        store(p, kb.name, V, total)
    print(f"{p['name']}: poses with the body through itself {before} -> {after} (of {len(p['keys']) - 1})")

for i in range(len(people)):  # 2. two people: the limb that reaches into the other body comes out of it
    for j in range(i + 1, len(people)):
        a_, b_ = people[i], people[j]
        before = after = 0
        fa, fb = key_frames(a_["body"]), key_frames(b_["body"])
        for fr in sorted(set(fa) & set(fb)):  # frames where both have a pose of their own
            sc.frame_set(fr)
            if not (shown(a_["body"]) and shown(b_["body"])):
                continue  # people of different cuts are never seen together
            names = (fa[fr], fb[fr])
            off = [np.array(x["body"].matrix_world.translation) for x in (a_, b_)]
            Vs = [np.array([v.co[:] for v in x["keys"][nm].data]) for x, nm in zip((a_, b_), names)]
            totals = [np.zeros_like(Vs[0]), np.zeros_like(Vs[1])]
            crossed = False
            for _ in range(ROUNDS):
                trees = [BVHTree.FromPolygons((Vs[k] + off[k]).tolist(), (a_, b_)[k]["T"].tolist()) for k in (0, 1)]
                ov = trees[0].overlap(trees[1])
                if len(ov) < 3:
                    break
                crossed = True
                ts = np.array(ov)
                # the person whose crossing part is farther from their own middle (a hand, an arm) moves
                dist = [np.linalg.norm((a_, b_)[k]["rc"][ts[:, k]].mean(0) - (a_, b_)[k]["mid"]) for k in (0, 1)]
                k = int(dist[1] > dist[0])
                x = (a_, b_)[k]
                push = out_of(Vs[k], np.unique(x["T"][ts[:, k]]), trees[1 - k], off[k])
                if not push:
                    break
                d = spread(Vs[k], x["rest"], x["rk"], push)
                Vs[k], totals[k] = Vs[k] + d, totals[k] + d
            if crossed:
                before += 1
                trees = [BVHTree.FromPolygons((Vs[k] + off[k]).tolist(), (a_, b_)[k]["T"].tolist()) for k in (0, 1)]
                after += len(trees[0].overlap(trees[1])) >= 3
                for k in (0, 1):
                    store((a_, b_)[k], names[k], Vs[k], totals[k])
        if before:
            print(f"{a_['name']} + {b_['name']}: poses crossing each other {before} -> {after}")


def curves(ob):
    """Value curve of every shape key of ob, by key name."""
    from bpy_extras import anim_utils
    ad = ob.data.shape_keys.animation_data
    if not (ad and ad.action):
        return {}
    bag = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    return {fc.data_path[12:-8]: fc for fc in (bag.fcurves if bag else []) if fc.data_path.endswith('"].value')}


def blended(p, fr, base):
    """The body as it is at frame fr: Basis plus every key's share (the poses between keys are blends)."""
    V = base.copy()
    for name, fc in curves(p["body"]).items():
        w = fc.evaluate(fr)
        if abs(w) > 1e-6 and name in p["keys"]:
            V += w * (np.array([v.co[:] for v in p["keys"][name].data]) - base)
    return V


def corrective(p, fr, d):
    """A key holding the push d, on at frame fr and fading out over BUMP frames each side; the clothes get the same."""
    def add(ob, delta):
        kb0 = ob.data.shape_keys.key_blocks[0]
        k = ob.shape_key_add(name=f"fix_f{fr:04d}", from_mix=False)
        G = np.array([v.co[:] for v in kb0.data]) + delta
        k.data.foreach_set("co", G.ravel())
        k.slider_min = -1.0
        for f, v in ((fr - BUMP, 0.0), (fr, 1.0), (fr + BUMP, 0.0)):
            k.value = v
            k.keyframe_insert("value", frame=f)
    add(p["body"], d)
    owner = {o.data.shape_keys: o for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys}
    for blocks, idx, ok in p["cloth"]:
        delta = np.zeros((len(idx), 3))
        delta[ok] = d[idx[ok]]
        add(owner[blocks.id_data], delta)


BUMP = 2
for p in people:  # 3. between two poses: the blend may cross although neither pose does (an arm swinging past the chest)
    base = np.array([v.co[:] for v in p["keys"][0].data])
    T, rc, rest, mid = p["T"], p["rc"], p["rest"], p["mid"]
    kf = key_frames(p["body"])
    if len(kf) < 2:
        continue
    before = after = 0
    for fr in range(min(kf), max(kf) + 1):
        if fr in kf:
            continue
        V = blended(p, fr, base)
        pairs = crossing(V, T, rest)
        if len(pairs) < 3:
            continue
        before += 1
        V0, total = V.copy(), np.zeros_like(V)
        for _ in range(ROUNDS):
            mov = limb(pairs, rc, mid)
            far = np.linalg.norm(rc - rc[mov].mean(0), axis=1) > REST * 0.8
            push = out_of(V, np.unique(T[mov]), BVHTree.FromPolygons(V.tolist(), T[far].tolist()))
            if not push:
                break
            d = spread(V, rest, p["rk"], push)
            if torn(V + d, rest, p["E"]) > max(TEAR, torn(V0, rest, p["E"])):
                break
            V, total = V + d, total + d
            pairs = crossing(V, T, rest)
            if len(pairs) < 3:
                break
        after += len(pairs) >= 3
        if np.abs(total).max() > 0:
            corrective(p, fr, total)
    if before:
        print(f"{p['name']}: frames between poses with the body through itself {before} -> {after}")

bpy.ops.wm.save_as_mainfile(filepath=str(OUT), copy=True)
print("saved", OUT)
