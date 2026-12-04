"""What does the picture show at these pixels? Object names and world points in a finished scene.

    blender -b SCENE.blend -P src/vrecon/scene/stage_hits.py -- PIXELS.npz OUT.npz

PIXELS: frame [N] (scene frames), xy [N,2] (0-1 of the picture, from the top left).
"""
import sys

import bpy
import numpy as np
from mathutils import Vector

src, out = sys.argv[sys.argv.index("--") + 1:][:2]
d, sc = np.load(src), bpy.context.scene
fr, xy = d["frame"], d["xy"]
asp = sc.render.resolution_y / sc.render.resolution_x
N = len(fr)
X, name, cam, lens, cut = np.full((N, 3), np.nan), np.full(N, "", object), np.zeros((N, 4, 4)), np.zeros(N), np.zeros(N, int)
marks = sorted((m.frame, m.name) for m in sc.timeline_markers if m.camera)
for f in np.unique(fr):
    sc.frame_set(int(f))
    dg, c = bpy.context.evaluated_depsgraph_get(), sc.camera
    M, L = np.array(c.matrix_world), c.data.lens / c.data.sensor_width
    k = [n for a, n in marks if a <= f][-1]
    for i in np.flatnonzero(fr == f):
        q = np.array([(xy[i, 0] - 0.5) / L, -(xy[i, 1] - 0.5) * asp / L, -1.0])
        way, eye = Vector((M[:3, :3] @ q).tolist()).normalized(), Vector(M[:3, 3].tolist())
        cam[i], lens[i], cut[i] = M, L, int(k.replace("cut", ""))
        at = eye + way * 0.05
        for _ in range(6):  # smoke, flashes and glass are looked through
            ok, loc, _, fi, ob, _ = sc.ray_cast(dg, at, way)
            if not ok:
                break
            m = ob.material_slots[0].material if ob.material_slots else None
            b = m.node_tree.nodes.get("Principled BSDF") if m and m.use_nodes else None
            if ob.get("sudden") or b and not b.inputs["Alpha"].is_linked and b.inputs["Alpha"].default_value < 0.6:
                at = loc + way * 0.01
                continue
            X[i], name[i] = loc, ob.name
            break
still = [o.name for o in sc.objects if o.get("still")]
np.savez_compressed(out, X=X, name=name.astype(str), cam=cam, lens=lens, cut=cut, still=np.array(still),
                    size=[sc.render.resolution_x, sc.render.resolution_y])
print("hits", int(np.isfinite(X[:, 0]).sum()), "of", N)
