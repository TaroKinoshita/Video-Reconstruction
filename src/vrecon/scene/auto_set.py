"""Set script for stage_blend.py: the things of the plan (thing_*), low-poly and each on its own, and the background
(auto_*: floor, walls, ceiling, rest) with few faces. Both come from scripts/stage_autoset.py."""
import bpy
import numpy as np

FACES = 12000  # of one background surface


def few(ob, most):
    """Fewer faces; the map stays."""
    if len(ob.data.polygons) <= most:
        return
    m = ob.modifiers.new("few", "DECIMATE")
    m.ratio = most / len(ob.data.polygons) / 2  # it counts triangles
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
    ob.modifiers.clear()
    ob.data = me


def split(ob, kind, names):
    """One object per part of the place."""
    me = ob.data
    uv, n = np.empty(2 * len(me.loops), np.float32), len(me.polygons)
    me.uv_layers["film"].data.foreach_get("uv", uv)
    st = np.empty(n, int)
    me.polygons.foreach_get("loop_start", st)
    u = (uv.reshape(-1, 2)[st] + uv.reshape(-1, 2)[st + 1] + uv.reshape(-1, 2)[st + 2]) / 3
    h, w = kind.shape
    k = kind[np.clip(((1 - u[:, 1]) * h).astype(int), 0, h - 1), np.clip((u[:, 0] * w).astype(int), 0, w - 1)]
    out = []
    for i in np.unique(k):
        o = ob.copy()
        o.data = me.copy()
        o.name = o.data.name = f"{names[i]}_{ob.name[5:]}"
        for c in ob.users_collection:
            c.objects.link(o)
        import bmesh
        b = bmesh.new()
        b.from_mesh(o.data)
        b.faces.ensure_lookup_table()
        bmesh.ops.delete(b, geom=[b.faces[j] for j in np.flatnonzero(k != i)], context="FACES")
        b.to_mesh(o.data)
        b.free()
        out.append(o)
    bpy.data.objects.remove(ob)
    return out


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
        few(ob, FACES)
        for o in split(ob, h.d[k + "_k"], ("background", "floor", "walls", "ceiling")) if k + "_k" in h.d else [ob]:
            o.data.polygons.foreach_set("use_smooth", np.ones(len(o.data.polygons), bool))
            o["own_map"] = True
            if len(h.slots) > 1:  # every cut shows what it measured itself: cuts do not have to agree
                h.only_in(o, [int(k.split("_")[1])])
    for k in sorted(k[:-2] for k in h.d if k.startswith("thing_") and k.endswith("_v")):
        c, name = k.split("_", 2)[1:]
        V = h.d[k + "_v"].astype(float)
        at = np.r_[(V[:, :2].min(0) + V[:, :2].max(0)) / 2, V[:, 2].min()]  # its foot: there it is held, turned and scaled
        ob = h.mesh(name if len(h.slots) == 1 else f"{name}_cut{c}", (V - at).tolist(), h.d[k + "_f"].tolist(), m)
        ob.location = at
        ob["whole"] = True
        if len(h.slots) > 1:
            h.only_in(ob, [int(c)])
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
