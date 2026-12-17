"""What is still wrong or missing in a built scene, as a list to work off. Reads only.

  blender -b SCENE.blend -P src/vrecon/scene/stage_check.py -- PLAN.json

Missing: things the film shows (floor plan) with nothing at that place. Floating: nothing under it and no wall at its side. Bare: tables and
shelves with nothing on them. Plain: large in the picture but hardly any shape. Overbuilt: barely or never seen but heavy.
Coverage: every measured thing, wall, level and ceiling is built, or named in the set script's LEFT_OUT with a reason.
LOD per thing from how much of the picture it really covers (rays from the scene's own camera, things in front hide it). Open: directions in which one looks out of the closed place.
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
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
things, part_boxes = {}, []
for o in [*bpy.data.collections["Set"].all_objects, *(bpy.data.collections["Vehicles"].all_objects if "Vehicles" in bpy.data.collections else [])]:
    if o.type not in ("MESH", "CURVE") or o.hide_render:
        continue
    t = things.setdefault(top(o).name, Thing(top(o).name))
    q = np.array([inv @ o.matrix_world @ Vector(c) for c in o.bound_box])
    t.lo, t.hi = np.minimum(t.lo, q.min(0)), np.maximum(t.hi, q.max(0))
    part_boxes.append({"min": q.min(0).tolist(), "max": q.max(0).tolist()})
    t.parts.append(o)
    me = o.evaluated_get(dg).to_mesh()
    t.faces += len(me.polygons)
    o.evaluated_get(dg).to_mesh_clear()
report = []
build = set(bpy.data.collections["Build"].all_objects) if "Build" in bpy.data.collections else set()
solid = [t for t in things.values() if not set(t.parts) & build]

judge_file = Path(sys.argv[-1]).parent / "attention" / "judge.json"
judges = [json.loads(f.read_text("utf-8")) for f in sorted(judge_file.parent.glob("judge*.json")) if f.stem != "judge_v1"] if judge_file.parent.exists() else []
judge = {}  # several independent judgements: the middle mark per field (one judge's slip does not move the LOD)
for k in {k for j in judges for k in j if not k.startswith("_")}:
    js = [j[k] for j in judges if k in j]
    judge[k] = {f: int(np.median([x[f] for x in js])) for f in ("salience", "role")}
    named = [x["is"] for x in js if x.get("is")]
    if named:
        judge[k]["is"] = max(set(named), key=named.count)
link = {}  # scene thing -> the plan thing it stands for (for the attention judgement)
for p in plan["things"]:
    a, half = np.array(p["at"]), np.array(p["size_m"]) / 2
    near = [t for t in things.values() if np.linalg.norm(np.maximum(0, np.maximum(t.lo - a, a - t.hi))) < 0.45 and np.prod((t.hi - t.lo + 0.1) / (2 * half + 0.1)) > 0.08
            and (t in solid or p["what"] in ("wall", "floor", "door", "window", "windowpane", "ceiling", "step", "stairs", "column", "rug"))]
    for t in near:  # the plan thing that overlaps it most, weighted by how much the film sees it, stands for it
        ov = np.prod(np.clip(np.minimum(t.hi, a + half) - np.maximum(t.lo, a - half), 0, None))
        iou = ov / (np.prod(t.hi - t.lo) + np.prod(2 * half) - ov + 1e-9)
        score = iou * np.sqrt(p.get("share", 0) + 1e-6)  # labels of small, rarely seen pieces are the least sure
        if t.name not in link or score > link[t.name][1]:
            link[t.name] = (p["id"], score)
    if not near and judge.get(p["id"], {}).get("is") != "not a thing":
        report.append(("missing", p["id"], f"{judge.get(p['id'], {}).get('is') or p['what']} {p['size_m']} m at {p['at']}", p.get("share", 0)))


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


for w in plan.get("walls", []):  # measured walls (analysis/walls.py): built where the film shows wall, open at its holes
    k = 1 if w["axis"] == "x" else 0
    tests, hits = 0, 0
    for s in np.linspace(w["from"] + 0.1, w["to"] - 0.1, 9):
        for z in (0.6, 1.3, 2.0):
            if z > w["top"] or any(w["from"] + a <= s <= w["from"] + b and lo <= z <= hi for a, b, lo, hi in w["holes"]):
                continue
            p = np.array([s, w["at"], z] if k else [w["at"], s, z])
            for side in (-1, 1):
                d = np.zeros(3)
                d[k] = -side
                q = p.copy()
                q[k] += 0.3 * side
                tests += 1
                hits += ray(q, d, 0.6) is not None
    if tests and hits < 0.5 * tests / 2:  # from either side, half the samples should meet something near the line
        report.append(("missing", w["id"], f"measured wall along {w['axis']} at {w['at']} from {w['from']} to {w['to']}, "
                       f"holes {w['holes']} (build it or say why)", 0.05))

_spec = __import__("importlib.util").util.spec_from_file_location("complete", Path(__file__).parents[1] / "analysis" / "complete.py")
complete = __import__("importlib.util").util.module_from_spec(_spec)
_spec.loader.exec_module(complete)
_views = Path(sys.argv[-1]).with_name("views.npz")
if _views.exists():
    _V = np.load(_views)
    if "obj" in _V:  # MAVE's unexplained clusters: told to the builder, not counted (it may be a far part of the film)
        for c in complete.clusters(_V["obj"].astype(float), _V["obj_label"], part_boxes):
            print(f"CHECK cluster | {c['id']} {c['label']} | {c['points']} points, x {c['min'][0]}..{c['max'][0]}, "
                  f"y {c['min'][1]}..{c['max'][1]}, z {c['min'][2]}..{c['max'][2]}, far from every shape (build it, or it is "
                  f"beyond the set)")
for k, what_ in complete.uncovered([], plan.get("levels", []), plan.get("ceilings", []), part_boxes):
    # measured floors, landings, steps and ceilings (MAVE's rule): something stands for it over half its area
    report.append(("missing", k, f"measured {what_} (build it or say why)", 0.05))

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

owner = {o: t for t in things.values() for o in t.parts}
mfile = Path(sys.argv[-1]).parent / "attention" / "masks.npz"
votes = {}  # scene thing -> {plan id: rays}: which plan thing the film shows where the scene thing is seen
if mfile.exists():
    MK = np.load(mfile)
    mW, mH = (int(x) for x in MK["size"])
    pix = {}
    for n, g in enumerate(MK["frame"]):  # per sampled film frame, a coarse picture of plan labels in film pixels
        im = np.zeros((GYM := 72, GXM := 128), np.int16)
        u = np.clip((MK["uv"][n][..., 0] / mW * GXM).astype(int), 0, GXM - 1)
        v = np.clip((MK["uv"][n][..., 1] / mH * GYM).astype(int), 0, GYM - 1)
        im[v, u] = MK["lab"][n]
        pix[int(g) + 1] = im
best, GX, GY = {}, 64, 36  # share of the picture each thing really covers (in front of everything else), largest over the film
for f in np.linspace(sc.frame_start, sc.frame_end, 9).astype(int):
    sc.frame_set(int(f))
    dg.update()
    cam = sc.camera
    M = cam.matrix_world
    c = [M @ v for v in cam.data.view_frame(scene=sc)]  # corners: top right, bottom right, bottom left, top left
    seen = {}
    for i in range(GX):
        for j in range(GY):
            u, v = (i + 0.5) / GX, (j + 0.5) / GY
            p = c[3] + (c[0] - c[3]) * u + (c[2] - c[3]) * v
            hit, _, _, _, ob, _ = sc.ray_cast(dg, M.translation, (p - M.translation).normalized(), distance=1e4)
            t = owner.get(ob.original) if hit else None
            if t is not None:
                seen[t.name] = seen.get(t.name, 0) + 1
                if votes is not None and mfile.exists():
                    near_f = min(pix, key=lambda x: abs(x - f))
                    lab_ = int(pix[near_f][int(v * 72), int(u * 128)])
                    if lab_:
                        pid = str(MK["ids"][lab_ - 1])
                        votes.setdefault(t.name, {})[pid] = votes.setdefault(t.name, {}).get(pid, 0) + 1
    for k, n in seen.items():
        best[k] = max(best.get(k, 0), n / (GX * GY))


def lod(share):
    """1 = seen large (real parts, fine edges, patterned material), 2 = seen small (main parts), 3 = barely seen (simple), U = never seen."""
    return "U" if share == 0 else 1 if share > 0.04 else 2 if share > 0.008 else 3


for k, vv in votes.items():  # the picture decides the link when the film shows a plan thing there often enough
    pid, n_ = max(vv.items(), key=lambda x: x[1])
    if n_ >= 3:
        link[k] = (pid, 1e9)


def lod_judged(screen, ids):
    """docs/LOD_ATTENTION.md: final = min(role, max(screen LOD, salience)). What the eye skips goes down even when it is
    large on screen; what the scene needs goes up even when it is small. Without a judgement the screen LOD stands;
    never seen stays U. Each scene thing follows one plan thing: the one the film shows where the scene thing is seen
    from the film's camera (most rays), else the most overlapping box weighted by how much it is seen."""
    J = [judge[i] for i in ids if i in judge]
    if screen == "U" or not J:
        return screen
    sal, role = min(j["salience"] for j in J), min(j["role"] for j in J)
    return min(role, max(screen, sal))


levels, screen_lv = {}, {}
for t in solid:
    share = best.get(t.name, 0)
    screen_lv[t.name] = lod(share)
    levels[t.name] = lod_judged(screen_lv[t.name], [link[t.name][0]] if t.name in link else [])
    if share > 0.01 and t.faces < 60 + 9000 * share:
        report.append(("plain", t.name, f"LOD {levels[t.name]}: {share:.1%} of the picture, {t.faces} faces", share))
    elif levels[t.name] in (3, "U") and t.faces > 20000:
        report.append(("overbuilt", t.name, f"LOD {levels[t.name]}: {share:.1%} of the picture, {t.faces} faces (simplify)", t.faces / 1e6))
(Path(sys.argv[-1]).parent / "lod.json").write_text(json.dumps({k: [str(v), round(best.get(k, 0), 4), str(screen_lv[k]), link[k][0] if k in link else None] for k, v in levels.items()}, indent=0), "utf-8")
count = {k: sum(v == k for v in levels.values()) for k in (1, 2, 3, "U")}
print("LOD", " ".join(f"{k}:{n}" for k, n in count.items()), "| 1 =", ", ".join(sorted(k for k, v in levels.items() if v == 1)))
if judge:
    moved = [f"{k} {screen_lv[k]}->{v}" for k, v in levels.items() if v != screen_lv[k]]
    print("LOD changed by the attention judgement:", ", ".join(moved) or "none")

eye = inv @ (sc.camera.matrix_world.translation)
out = 0
for a in np.linspace(0, 2 * np.pi, 48, endpoint=False):
    for e in (-0.3, 0, 0.4, 1.0):
        out += ray(eye, (np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)), 60) is None
if out:
    report.append(("open", "place", f"{out} of 192 directions from the camera hit nothing", 0))
order = ["missing", "open", "floating", "bare", "plain", "overbuilt"]
# coverage (after MAVE): everything measured is built or named. The set script names what it leaves out in
# LEFT_OUT = {"plan id or name of a kind of thing": "why"}; naming is enough, so the list always closes.
left_out = json.loads(sc.get("left_out", "{}"))
unbuilt = {r[1] for r in report if r[0] == "missing"}
built_kinds = {p["what"] for p in plan["things"] if p["id"] not in unbuilt}
for k_, n_ in plan.get("kinds", {}).items():  # every kind of thing the film shows: built (a thing of it), or named
    if k_ not in built_kinds:
        report.append(("missing", f"kind {k_}", f"the film shows {k_} ({n_} points), nothing of it is built (build it or say why)", 0.01))
what = {p["id"]: p["what"] for p in plan["things"]}
named = [r for r in report if r[0] == "missing" and (r[1] in left_out or what.get(r[1]) in left_out or r[1].removeprefix("kind ") in left_out)]
report = [r for r in report if r not in named]
for r in sorted(report, key=lambda r: (order.index(r[0]), -r[3])):
    print("CHECK", r[0], "|", r[1], "|", r[2])
for r in named:
    print("CHECK named |", r[1], "|", left_out.get(r[1]) or left_out.get(what.get(r[1])) or left_out.get(r[1].removeprefix("kind ")))
measured = len(plan["things"]) + len(plan.get("walls", [])) + len(plan.get("levels", [])) + len(plan.get("ceilings", [])) + len(plan.get("kinds", {}))
gaps = [r[1] for r in report if r[0] == "missing"]
print(f"COVERAGE {measured - len(gaps)} of {measured} measured things built or named" + (f"; neither: {', '.join(gaps)}" if gaps else ""))
print("CHECK total", len(report))
