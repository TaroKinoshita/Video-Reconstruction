"""Take a body out of itself (a leg through an arm, a hand in the chest) in every pose of the clip; the clothes follow.
Writes a new .blend; the input is never changed.

  blender -b --factory-startup SCENE.blend -P pose_fix.py -- OUT.blend

People as in people_check.py. A person's poses are shape keys of the body (one key per pose, "Basis" = rest); the
clothes carry keys of the same names. For every key: the triangles that cross between parts far apart on the body
(more than REST m in the rest pose) are found and split in two groups by where they lie at rest; the group farther from
the body's middle moves (a limb moves, not the chest). Its points that lie inside the rest of the body are pushed out
along that surface (depth + GAP); the push spreads smoothly over the points nearby at rest (within SPREAD m, Gaussian),
so the limb bends a little instead of tearing. Up to ROUNDS rounds per key. Every point of the clothes moves like the
body point nearest to it at rest (when within CLOTH m), so sleeves and trousers go with the arm and leg.
Then two people: at each key's frame (where each person stands, people_fix shifts included) the person whose crossing
part is farther from their own middle (a hand, an arm) has it pushed out of the other body the same way.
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
REST, GAP, SPREAD, ROUNDS, CLOTH = 0.25, 0.01, 0.12, 4, 0.12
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
    T = tris(body.data)
    people.append({"name": c.name, "body": body, "keys": keys, "rest": rest, "rk": rk, "T": T, "rc": rest[T].mean(1),
                   "mid": rest.mean(0), "cloth": cloth})

for p in people:  # 1. each body out of itself
    T, rc, rest, mid = p["T"], p["rc"], p["rest"], p["mid"]
    before = after = 0
    for kb in p["keys"][1:]:
        V = np.array([v.co[:] for v in kb.data])
        pairs = crossing(V, T, rest)
        if len(pairs) < 3:
            continue
        before += 1
        total = np.zeros_like(V)
        for _ in range(ROUNDS):
            ts = np.array(pairs)
            # two groups by place at rest: nearer to one end or the other of the crossing pairs
            ca, cb = rc[ts[:, 0]].mean(0), rc[ts[:, 1]].mean(0)
            side, tri = np.r_[rc[ts[:, 0]], rc[ts[:, 1]]], np.r_[ts[:, 0], ts[:, 1]]
            ga = np.linalg.norm(side - ca, axis=1) < np.linalg.norm(side - cb, axis=1)
            A, B = np.unique(tri[ga]), np.unique(tri[~ga])
            mov = A if np.linalg.norm(rc[A].mean(0) - mid) > np.linalg.norm(rc[B].mean(0) - mid) else B  # the limb moves
            far = np.linalg.norm(rc - rc[mov].mean(0), axis=1) > REST * 0.8  # the body without the limb's own surroundings
            push = out_of(V, np.unique(T[mov]), BVHTree.FromPolygons(V.tolist(), T[far].tolist()))
            if not push:
                break
            d = spread(V, rest, p["rk"], push)
            V, total = V + d, total + d
            pairs = crossing(V, T, rest)
            if len(pairs) < 3:
                break
        after += len(pairs) >= 3
        store(p, kb.name, V, total)
    print(f"{p['name']}: poses with the body through itself {before} -> {after} (of {len(p['keys']) - 1})")

sc = bpy.context.scene
for i in range(len(people)):  # 2. two people: the limb that reaches into the other body comes out of it
    for j in range(i + 1, len(people)):
        a_, b_ = people[i], people[j]
        before = after = 0
        for kb in a_["keys"][1:]:
            if kb.name not in b_["keys"] or not kb.name[1:].isdigit():
                continue
            sc.frame_set(int(kb.name[1:]) + sc.frame_start)  # the key's frame: where each person stands then
            off = [np.array(x["body"].matrix_world.translation) for x in (a_, b_)]
            Vs = [np.array([v.co[:] for v in x["keys"][kb.name].data]) for x in (a_, b_)]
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
                    store((a_, b_)[k], kb.name, Vs[k], totals[k])
        print(f"{a_['name']} + {b_['name']}: poses crossing each other {before} -> {after}")
bpy.ops.wm.save_as_mainfile(filepath=str(OUT), copy=True)
print("saved", OUT)
