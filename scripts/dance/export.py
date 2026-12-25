"""Dance room, remake with mannequins: world positions of every people mesh on every frame of the finished scene.
blender -b runs/f062_final/scene_t2.blend -P scripts/dance/export.py -- OUT.npz        (the .blend is not saved)"""
import sys, bpy, numpy as np
out = sys.argv[sys.argv.index("--") + 1]; s = bpy.context.scene; R = {}
obs = [o for c in ("man_cut0", "woman_cut0") for o in bpy.data.collections[c].objects if o.type == "MESH" and not any(k in o.name for k in ("hair", "face", "button"))]
for o in obs:
    for m in o.modifiers: m.show_viewport = m.show_render = False
    o.hide_viewport = False; o.hide_set(False); me = o.data; me.calc_loop_triangles()
    R[o.name + "_f"] = np.array([p.vertices[:] for p in me.loop_triangles], np.int32); R[o.name + "_v"] = np.zeros((s.frame_end - s.frame_start + 1, len(me.vertices), 3), np.float32)
cam = np.zeros((s.frame_end - s.frame_start + 1, 4, 4))
for i, f in enumerate(range(s.frame_start, s.frame_end + 1)):
    s.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); cam[i] = np.array(s.camera.matrix_world)
    for o in obs:
        e = o.evaluated_get(dg); v = np.empty(len(e.data.vertices) * 3, np.float32); e.data.vertices.foreach_get("co", v); M = np.array(e.matrix_world); R[o.name + "_v"][i] = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
np.savez(out, cam=cam, lens=s.camera.data.lens, sensor=s.camera.data.sensor_width, size=(s.render.resolution_x, s.render.resolution_y), **R); print("EXPORT", s.frame_start, s.frame_end, {k: v.shape for k, v in R.items() if k.endswith("_v")})
