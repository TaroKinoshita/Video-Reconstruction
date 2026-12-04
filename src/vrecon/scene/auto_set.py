"""Set script for stage_blend.py: the surfaces scripts/stage_autoset.py measured (auto_*_v/f/u in the stage), plus a floor."""
import bpy
import numpy as np


def build(h):
    m = h.mat("measured", (0.35, 0.35, 0.35), 0.9)
    for k in sorted(k[:-2] for k in h.d if k.startswith("auto_") and k.endswith("_v")):
        V, Q, U = h.d[k + "_v"], h.d[k + "_f"], h.d[k + "_u"]
        ob = h.mesh(k, V.tolist(), Q.tolist(), m)
        me = ob.data
        uv = me.uv_layers.new(name="film")
        vi = np.empty(len(me.loops), int)
        me.loops.foreach_get("vertex_index", vi)
        uv.data.foreach_set("uv", U[vi].astype(np.float32).ravel())
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
        ob["own_map"] = True
        if len(h.slots) > 1:  # every cut shows what it measured itself: cuts do not have to agree
            h.only_in(ob, [int(k.split("_")[1])])
    w = bpy.data.worlds.new("Sky")
    w.use_nodes = True
    rgb = h.d["auto_light"] if "auto_light" in h.d else (0.5, 0.5, 0.5)
    w.node_tree.nodes["Background"].inputs[0].default_value = (*[float(x) for x in rgb], 1)
    h.sc.world = w
    li = bpy.data.lights.new("Sun", "SUN")
    li.energy, li.angle = 1.5, 0.5
    o = bpy.data.objects.new("Sun", li)
    o.rotation_euler = (0.6, -0.35, 0)
    h.col.objects.link(o)
    h.sc.view_settings.view_transform = "Standard"
