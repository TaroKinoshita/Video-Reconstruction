"""Hang a garment on an animated body with Blender's cloth (run inside Blender, called by scripts/stage_prep.py):

    blender -b --factory-startup -P src/vrecon/scene/cloth_sim.py -- IN.npz OUT.npz

IN: body_v [T,N,3], body_f, cloth_v [T,M,3] (a guess per sample; only the first `pin` vertices are followed), cloth_f,
t [T] film frames, pin, slow (slow motion: how many times longer the film shows it than it took). OUT: v [T,M,3]. The cloth settles for 40 frames on the first pose before the shot starts.
"""
import sys

import bpy
import numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
d = np.load(a[0])
ts, pin, PRE = d["t"], int(d["pin"]), 40
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def anim(name, V, F):
    me = bpy.data.meshes.new(name)
    me.from_pydata(V[0].tolist(), [], F.tolist())
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.shape_key_add(name="Basis")
    for j, t in enumerate(ts):
        k = ob.shape_key_add(name=str(t))
        k.data.foreach_set("co", V[j].astype(np.float32).ravel())
        for tt, val in ((ts[j - 1] if j else None, 0.0), (t, 1.0), (ts[j + 1] if j < len(ts) - 1 else None, 0.0)):
            if tt is not None:
                k.value = val
                k.keyframe_insert("value", frame=PRE + int(tt))
    for fc in me.shape_keys.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    return ob


body = anim("body", d["body_v"], d["body_f"])
m = body.modifiers.new("col", "COLLISION")
body.collision.thickness_outer = 0.012
body.collision.cloth_friction = 8
bpy.ops.mesh.primitive_plane_add(size=40)
fl = bpy.context.object
fl.modifiers.new("col", "COLLISION")
fl.collision.thickness_outer = 0.01
cloth = anim("cloth", d["cloth_v"], d["cloth_f"])
g = cloth.vertex_groups.new(name="pin")
g.add(list(range(pin)), 1.0, "REPLACE")
for r in range(1, 6):  # a coat lies on the back below its top edge: without this it hangs from one line, like a rope
    g.add(list(range(r * pin, (r + 1) * pin)), 0.5 - 0.08 * r, "REPLACE")
c = cloth.modifiers.new("cloth", "CLOTH")
s = c.settings
s.quality, s.mass, s.vertex_group_mass, s.air_damping = 8, 0.6, "pin", 4.0
s.tension_stiffness = s.compression_stiffness = 20
s.pin_stiffness = 12
s.shear_stiffness, s.bending_stiffness = 15, 30  # heavy coat cloth: soft cloth crumples into a rope
if "slow" in d.files and float(d["slow"]) != 1:  # the cloth lives in real time, the film does not
    s.quality = 12
    for f, v in ((0, 1.0), (PRE - 1, 1.0), (PRE, 1.0 / float(d["slow"]))):
        s.time_scale = v
        s.keyframe_insert("time_scale", frame=f)
c.collision_settings.collision_quality = 4
c.collision_settings.distance_min = 0.012
c.collision_settings.use_self_collision = True
c.collision_settings.self_distance_min = 0.01
c.point_cache.frame_start, c.point_cache.frame_end = 0, PRE + int(ts[-1]) + 1
want = {PRE + int(t): j for j, t in enumerate(ts)}
out = np.zeros(d["cloth_v"].shape, np.float32)
for f in range(0, PRE + int(ts[-1]) + 1):
    sc.frame_set(f)
    if f in want:
        ev = cloth.evaluated_get(bpy.context.evaluated_depsgraph_get())
        q = np.zeros(3 * len(ev.data.vertices), np.float32)
        ev.data.vertices.foreach_get("co", q)
        out[want[f]] = q.reshape(-1, 3)
np.savez(a[1], v=out)
print("cloth ok", float(np.abs(out).max()))
