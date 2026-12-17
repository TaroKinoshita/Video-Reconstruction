"""Which set objects stand in front of what the film saw? (MAVE's video consistency check, agent/tools/step.py.)

  blender -b SCENE.blend -P src/vrecon/scene/front_check.py -- STAGE.npz OUT.json [MASKS_PREFIX]

For each cut, on FRAMES frames spread over it: the cut's measured film points (stage.npz pts_c: static, people left
out, already in the common world) are projected into the cut's camera on a GX-wide grid. A cell's film depth is the
second nearest point in it (a lone near point is noise; farther ones were seen by other frames behind a nearer
surface). Cells where the film shows a person (or a tracked vehicle, NN.cars.npz) on that frame are skipped (MASKS_PREFIX + "NN.masks.npz"). Then one
ray per cell into the scene (set only): when the first object it meets lies nearer than the film depth by more than
max(TOL_M, TOL_SHARE * depth), that object hides something the film shows there: it is too big, misplaced, or not
there at all.
Per object (child of SetRoot): seen cells, cells in front, share. Flagged above SHARE of its cells and at least PX
pixels (of a 1280 wide picture). Objects whose shape or place changed since the last run (OUT.json's signature) are
marked changed, so a builder reads the new problems first. OUT.json also holds the cells in front (frame, film pixel)
for pictures. Prints CHECK lines like stage_check.py.
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

FRAMES, GX = 8, 160
TOL_M, TOL_SHARE = 0.15, 0.08
SHARE, PX = 0.10, 200

argv = sys.argv[sys.argv.index("--") + 1:]
stage, out = np.load(argv[0], allow_pickle=True), Path(argv[1])
masks_prefix = argv[2] if len(argv) > 2 else None
info = json.loads(str(stage["info"]))
W, H = info["size"]
GY = max(1, round(GX * H / W))
sc = bpy.context.scene
for coll in bpy.data.collections:  # only the set casts
    if coll.name in ("People", "Cameras", "Vehicles") or coll.name.startswith("Props"):
        for o in coll.all_objects:
            if o is not None:
                o.hide_viewport = True
dg = bpy.context.evaluated_depsgraph_get()
dg.update()
set_objs = set(bpy.data.collections["Set"].all_objects) if "Set" in bpy.data.collections else set()


def top(o):
    while o.parent and o.parent.name != "SetRoot":
        o = o.parent
    return o.name


def signature(name):
    """Place and shape of a thing, rounded: changes when it is moved, resized or rebuilt."""
    obs = [o for o in set_objs if top(o) == name and o.type == "MESH"]
    lo, hi, nv = np.full(3, 1e9), np.full(3, -1e9), 0
    for o in obs:
        q = np.array([o.matrix_world @ Vector(c) for c in o.bound_box])
        lo, hi, nv = np.minimum(lo, q.min(0)), np.maximum(hi, q.max(0)), nv + len(o.data.vertices)
    return [round(float(x), 2) for x in (*lo, *hi)] + [nv]


slots, start = {}, 1
for key in sorted(info["cuts"], key=int):
    slots[key] = start
    start += info["cuts"][key]["frames"]
seen, front, cells = {}, {}, {}
px_per_cell = (1280 / GX) ** 2
for key, a in slots.items():
    if f"pts_{key}" not in stage.files or f"cam_{key}" not in stage.files:
        continue
    P, Cm = stage[f"pts_{key}"].astype(np.float64), stage[f"cam_{key}"]
    n = info["cuts"][key]["frames"]
    f = info["cuts"][key]["lens_35mm"] / 36 * W
    mk = None
    if masks_prefix and Path(f"{masks_prefix}{int(key):02d}.masks.npz").exists():
        mk = np.load(f"{masks_prefix}{int(key):02d}.masks.npz")["masks"]
    cars_file = Path(f"{masks_prefix}{int(key):02d}.cars.npz") if masks_prefix else None
    if cars_file is not None and cars_file.exists():  # a vehicle the film shows: its depth is the vehicle's, not the set's
        ck = np.load(cars_file)["masks"]
        if mk is None or mk.shape[1:] != ck.shape[1:]:
            mk = ck if mk is None else mk
        else:
            n_ = min(len(mk), len(ck))
            mk = np.concatenate([np.where(mk[:n_] > 0, mk[:n_], ck[:n_]), mk[n_:]])
    for i in np.linspace(0, n - 1, min(FRAMES, n)).round().astype(int):
        sc.frame_set(int(a + i))
        dg.update()
        M = Cm[i]
        q = (P - M[:3, 3]) @ M[:3, :3]  # camera axes, looking along -z
        z = -q[:, 2]
        ok = z > 0.1
        u, v = f * q[ok, 0] / z[ok] + W / 2, -f * q[ok, 1] / z[ok] + H / 2
        z = z[ok]
        gi, gj = (u / W * GX).astype(int), (v / H * GY).astype(int)
        inside = (gi >= 0) & (gi < GX) & (gj >= 0) & (gj < GY)
        cell, z = gj[inside] * GX + gi[inside], z[inside]
        o = np.lexsort((z, cell))
        cell, z = cell[o], z[o]
        first = np.r_[True, cell[1:] != cell[:-1]]
        idx = np.flatnonzero(first)
        has2 = np.r_[idx[1:], len(cell)] - idx >= 2
        depth = {int(cell[k]): float(z[k + 1]) for k, h in zip(idx, has2) if h}
        person = None
        if mk is not None and i < len(mk):
            m = mk[i]
            person = m[((np.arange(GY) + 0.5) * m.shape[0] / GY).astype(int)][:, ((np.arange(GX) + 0.5) * m.shape[1] / GX).astype(int)] > 0
        eye = Vector(M[:3, 3].tolist())
        R = M[:3, :3]
        for c, d in depth.items():
            cj, ci = divmod(c, GX)
            if person is not None and person[cj, ci]:
                continue
            x, y = ((ci + 0.5) / GX * W - W / 2) / f, -((cj + 0.5) / GY * H - H / 2) / f
            dirn = R @ np.array([x, y, -1.0])
            hit, at, _, _, ob, _ = sc.ray_cast(dg, eye, Vector((dirn / np.linalg.norm(dirn)).tolist()), distance=1e4)
            if not hit or ob.original not in set_objs:
                continue
            name = top(ob.original)
            zh = -float((np.array(at) - M[:3, 3]) @ R[:, 2])
            seen[name] = seen.get(name, 0) + 1
            if zh < d - max(TOL_M, TOL_SHARE * d):
                front[name] = front.get(name, 0) + 1
                cells.setdefault(name, []).append([int(key), int(i), round((ci + 0.5) / GX * W, 1), round((cj + 0.5) / GY * H, 1),
                                                   round(zh, 2), round(d, 2)])
old = json.loads(out.read_text("utf-8")).get("signature", {}) if out.exists() else {}
sig = {k: signature(k) for k in seen}
rows = []
for k, s in seen.items():
    share, px = front.get(k, 0) / s, front.get(k, 0) * px_per_cell
    flagged = share > SHARE and px >= PX
    rows.append({"thing": k, "seen_cells": s, "front_cells": front.get(k, 0), "share": round(share, 3), "px": round(px),
                 "flagged": flagged, "changed": old.get(k) != sig[k]})
rows.sort(key=lambda r: (not r["flagged"], not r["changed"], -r["share"]))
out.write_text(json.dumps({"rule": f"in front of film depth by > max({TOL_M} m, {TOL_SHARE:.0%}); flagged > {SHARE:.0%} and >= {PX} px",
                           "starts": slots, "things": rows, "cells": {k: v for k, v in cells.items()}, "signature": sig}, indent=0), "utf-8")
left_out = json.loads(sc.get("left_out", "{}"))  # a flag is fixed, or named with why (a false alarm): MAVE's rule
for r in rows:
    if r["flagged"] and r["thing"] in left_out:
        print("CHECK named |", r["thing"], "|", left_out[r["thing"]])
    elif r["flagged"]:
        print("CHECK", "front", "|", r["thing"], "|", f"{r['share']:.0%} of what the film camera sees of it stands in front of the film's depth "
              f"({r['px']} px){' (changed)' if r['changed'] else ''}")
print("FRONT", sum(r["flagged"] and r["thing"] not in left_out for r in rows), "of", len(rows), "things flagged and not named")
