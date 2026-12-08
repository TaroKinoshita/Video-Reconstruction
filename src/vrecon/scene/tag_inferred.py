"""Mark which objects the film shows and which were inferred (built for places the film never shows), so a reader of
the scene, a judge or a later fixer knows what rests on the film and what is a guess.

  blender -b --factory-startup SCENE.blend -P tag_inferred.py -- OUT.blend [FRAMES]

For every mesh object outside "People": points on its surface are cast from the scene camera on FRAMES frames spread
over the scene (default 12). A point counts as seen when it is inside the picture and the first thing the ray from
the camera meets is this object. Share of seen points over all its points and frames:
  evidence = "film"      share >= SEEN (the film shows a fair part of it)
  evidence = "partly"    some points seen (it is in the film, but mostly hidden or cut by the frame edge)
  evidence = "inferred"  never seen: built from knowledge of such places, not from the film
Each object gets custom properties "evidence" and "seen_share"; objects inside a parent take the parent's best
(a drawer of a cabinet the film shows is not a guess). Objects already tagged by hand ("evidence_locked") keep theirs.
Writes OUT.blend (input untouched), OUT's folder/evidence.json (counts and per-object list) and evidence_top.png
(the set from above: grey = film, yellow = partly, magenta = inferred).
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(argv[0]).resolve()
OUT.parent.mkdir(parents=True, exist_ok=True)
NF = int(argv[1]) if len(argv) > 1 else 12
SEEN, PTS = 0.05, 64
sc = bpy.context.scene
cam = sc.camera
people = set(bpy.data.collections["People"].all_objects) if "People" in bpy.data.collections else set()
objs = [o for o in sc.objects if o.type == "MESH" and o not in people and not o.hide_render]
dg = bpy.context.evaluated_depsgraph_get()
rng = np.random.default_rng(0)


def points(o):
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    v = np.array([o.matrix_world @ x.co for x in me.vertices]) if len(me.vertices) else np.zeros((0, 3))
    if len(me.polygons):
        c = np.array([o.matrix_world @ p.center for p in me.polygons])
        v = np.concatenate([v, c])
    e.to_mesh_clear()
    if len(v) > PTS:
        v = v[rng.choice(len(v), PTS, replace=False)]
    return v


P = {o.name: points(o) for o in objs}
hits = {o.name: 0 for o in objs}
tries = {o.name: 0 for o in objs}
frames = np.linspace(sc.frame_start, sc.frame_end, NF).round().astype(int)
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402

for f in frames:
    sc.frame_set(int(f))
    dg = bpy.context.evaluated_depsgraph_get()
    eye = cam.matrix_world.translation
    for o in objs:
        for p in P[o.name]:
            tries[o.name] += 1
            q = Vector(p)
            ndc = world_to_camera_view(sc, cam, q)
            if not (0 <= ndc.x <= 1 and 0 <= ndc.y <= 1 and ndc.z > 0):
                continue
            d = q - eye
            dist = d.length
            # nudge the target toward the eye: a point on the surface itself must not be hidden by its own face
            ok, loc, _, _, hit, _ = sc.ray_cast(dg, eye, d.normalized(), distance=dist + 0.01)
            if ok and (hit.original if hasattr(hit, "original") else hit) == o and (loc - q).length < 0.05 + 0.01 * dist:
                hits[o.name] += 1

share = {n: hits[n] / tries[n] if tries[n] else 0.0 for n in hits}


def top(o):
    while o.parent and o.parent.type == "MESH" and o.parent in objs:
        o = o.parent
    return o


best = {}
for o in objs:  # a part shares its whole's evidence
    t = top(o)
    best[t.name] = max(best.get(t.name, 0.0), share[o.name])
report = {"film": [], "partly": [], "inferred": []}
for o in objs:
    if o.get("evidence_locked"):
        report.setdefault(o["evidence"], []).append(o.name)
        continue
    s = max(share[o.name], best[top(o).name])
    kind = "film" if s >= SEEN else ("partly" if s > 0 else "inferred")
    o["evidence"] = kind
    o["seen_share"] = round(s, 3)
    report[kind].append(o.name)

# picture from above
xs = np.concatenate([P[o.name] for o in objs if len(P[o.name])])
lo, hi = xs[:, :2].min(0), xs[:, :2].max(0)
S = 900 / max(hi - lo).max()
im = np.full((int((hi[1] - lo[1]) * S) + 20, int((hi[0] - lo[0]) * S) + 20, 4), [0.1, 0.1, 0.1, 1.0])
col = {"film": (0.7, 0.7, 0.7), "partly": (1.0, 0.85, 0.1), "inferred": (1.0, 0.1, 0.8)}
for o in sorted(objs, key=lambda o: o.matrix_world.translation.z):
    for p in P[o.name]:
        j, i = int((p[0] - lo[0]) * S) + 10, int((p[1] - lo[1]) * S) + 10
        im[max(i - 2, 0):i + 3, max(j - 2, 0):j + 3, :3] = col[o["evidence"]]
img = bpy.data.images.new("evidence", im.shape[1], im.shape[0])
img.pixels[:] = im.ravel()
img.filepath_raw = str(OUT.parent / "evidence_top.png")
img.file_format = "PNG"
img.save()
(OUT.parent / "evidence.json").write_text(json.dumps({k: {"count": len(v), "objects": sorted(v)} for k, v in report.items()},
                                                     indent=1), encoding="utf-8")
bpy.ops.wm.save_as_mainfile(filepath=str(OUT), copy=True)
print({k: len(v) for k, v in report.items()}, "saved", OUT)
