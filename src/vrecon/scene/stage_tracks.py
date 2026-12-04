"""What really moves in a finished scene: every frame, sample points of every moving object, and the camera.

    blender -b SCENE.blend -P src/vrecon/scene/stage_tracks.py -- OUT.npz

Read by scripts/stage_watch.py. It looks at the evaluated scene, so it also sees what a set script animated itself.
"""
import json
import sys

import bpy
import numpy as np
from mathutils import Vector

out = sys.argv[sys.argv.index("--") + 1]
sc = bpy.context.scene
N = 24


def moving(ob):
    keys = ob.data.shape_keys
    while ob:
        if ob.animation_data and (ob.animation_data.action or ob.animation_data.drivers) or ob.constraints:
            return True
        ob = ob.parent
    return bool(keys and keys.animation_data)


obs = [o for o in sc.objects if o.type == "MESH" and len(o.data.vertices) and moving(o)]
pick = []
for o in obs:  # points spread over the object
    co = np.empty(3 * len(o.data.vertices), np.float32)
    o.data.vertices.foreach_get("co", co)
    co, idx = co.reshape(-1, 3), [0]
    far = np.linalg.norm(co - co[0], axis=1)
    while len(idx) < min(N, len(co)):
        idx.append(int(far.argmax()))
        far = np.minimum(far, np.linalg.norm(co - co[idx[-1]], axis=1))
    pick.append(idx + [idx[-1]] * (N - len(idx)))
f0, f1 = sc.frame_start, sc.frame_end
marks = sorted((m.frame, m.camera.name) for m in sc.timeline_markers if m.camera)
T = f1 - f0 + 1
P, vis = np.full((T, len(obs), N, 3), np.nan, np.float32), np.zeros((T, len(obs)), bool)
free = np.zeros((T, len(obs)), np.float32)  # share of the points nothing stands in front of, where it appears or goes
cam, lens, cut = np.zeros((T, 4, 4)), np.zeros(T), np.zeros(T, int)


def unhidden(dg, i, c):
    eye, hit = c.matrix_world.translation, 0
    for x in P[f - f0, i]:
        d = Vector(x.tolist()) - eye
        ok, loc, *_ = sc.ray_cast(dg, eye + d.normalized() * 0.05, d.normalized(), distance=max(d.length - 0.12, 0.01))
        hit += not ok
    return hit / N


for f in range(f0, f1 + 1):
    sc.frame_set(f)
    dg, k = bpy.context.evaluated_depsgraph_get(), f - f0
    cut[k] = sum(m[0] <= f for m in marks)
    c = sc.camera
    cam[k], lens[k] = np.array(c.matrix_world), c.data.lens / c.data.sensor_width
    for i, o in enumerate(obs):
        p, hid = o, False
        while p:
            hid, p = hid or (p is o and p.hide_render), p.parent
        vis[k, i] = not hid
        if hid:
            continue
        e = o.evaluated_get(dg)
        me, W = e.data, np.array(e.matrix_world)
        n = len(me.vertices)
        v = np.array([me.vertices[min(j, n - 1)].co for j in pick[i]])
        P[k, i] = v @ W[:3, :3].T + W[:3, 3]
    same = k and cut[k] == cut[k - 1]
    for i in np.flatnonzero(vis[k] & ~vis[k - 1]) if same else []:
        free[k, i] = unhidden(dg, i, c)
np.savez_compressed(out, P=P, vis=vis, free=free, cam=cam, lens=lens, cut=cut, names=np.array([o.name for o in obs]),
                    sudden=np.array([bool(o.get("sudden")) for o in obs]),
                    size=[sc.render.resolution_x, sc.render.resolution_y], start=f0)
print("tracked", len(obs), "objects", T, "frames")
