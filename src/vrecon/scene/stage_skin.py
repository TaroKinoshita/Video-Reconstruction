"""Film colours for a finished scene, the Blender half (the colours are worked out by gpu/match/paint.py).

    blender -b SCENE.blend -P src/vrecon/scene/stage_skin.py -- dump WORK FRAME [FRAME ...]
    blender -b SCENE.blend -P src/vrecon/scene/stage_skin.py -- wear WORK OUT.blend [--movie DIR]

dump: every part of the set that stands still gets its own map (uv "film"); WORK gets the parts' triangles, the depth of the
set without people at the frames, the cameras, and the scene with the maps. wear: the painted pictures are put on.
"""
import json
import re
import shutil
import sys
from pathlib import Path

import bpy
import numpy as np

mode, work, *rest = sys.argv[sys.argv.index("--") + 1:]
work, sc = Path(work), bpy.context.scene
MOST = 60000  # faces: more than that is not mapped


def clear(ob):
    """Glass, smoke and flashes are looked through."""
    for s in ob.material_slots:
        nt = s.material and s.material.use_nodes and s.material.node_tree
        b = nt and nt.nodes.get("Principled BSDF")
        if nt and (not b or b.inputs["Alpha"].is_linked or b.inputs["Alpha"].default_value < 0.6 or any(n.type.startswith("VOLUME") for n in nt.nodes)):
            return True
    return False


if mode == "dump":
    sc.frame_set(1)
    parts = [o for o in sc.objects if o.get("still") and o.type in ("MESH", "CURVE", "FONT") and (o.get("own_map") or o.visible_get() and not o.hide_render)
             and not clear(o) and not o.get("sudden")]
    for o in parts:  # shown in some cuts only
        for at in ("hide_render", "hide_viewport") if o.get("own_map") else ():
            cu = o.animation_data and o.animation_data.action and o.animation_data.action.fcurves.find(at)
            if cu:
                cu.mute = True
            setattr(o, at, False)
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.make_single_user(object=False, obdata=True)
    bpy.ops.object.convert(target="MESH")
    bpy.context.view_layer.update()
    folk = [o for o in sc.objects if o.type == "MESH" and o.data.shape_keys and any(re.fullmatch(r"f\d{4}", k.name) for k in o.data.shape_keys.key_blocks)
            and not clear(o)]  # people and their clothes: they change shape from frame to frame
    for o in folk:  # shown for now, so that they can be mapped
        for at in ("hide_render", "hide_viewport"):
            for m in (o.animation_data, ):
                cu = m and m.action and m.action.fcurves.find(at)
                if cu:
                    cu.mute = True
            setattr(o, at, False)
    out, names = {}, []
    for o in parts + folk:
        me = o.data
        if not len(me.polygons) or len(me.polygons) > MOST and not o.get("own_map"):
            print("not mapped:", o.name, len(me.polygons))
            continue
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        me.uv_layers.active = me.uv_layers.get("film") or me.uv_layers.new(name="film", do_init=False)
        if not o.get("own_map"):
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(angle_limit=np.radians(40), island_margin=0.002, scale_to_bounds=False)
            bpy.ops.object.mode_set(mode="OBJECT")
        me = o.data
        me.calc_loop_triangles()
        M, n = np.array(o.matrix_world), len(me.loop_triangles)
        V, L, uv = np.empty(3 * len(me.vertices)), np.empty(3 * n, int), np.empty(2 * len(me.loops))
        me.vertices.foreach_get("co", V)
        me.loop_triangles.foreach_get("loops", L)
        me.uv_layers["film"].data.foreach_get("uv", uv)
        vi = np.empty(len(me.loops), int)
        me.loops.foreach_get("vertex_index", vi)
        V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        if o in folk:
            out[f"I{len(names)}"] = vi[L].reshape(-1, 3)
        out[f"P{len(names)}"], out[f"U{len(names)}"] = V[vi[L]].reshape(-1, 3, 3).astype(np.float32), uv.reshape(-1, 2)[L].reshape(-1, 3, 2).astype(np.float32)
        names.append(o.name)
    for o in folk + parts:
        for at in ("hide_render", "hide_viewport"):
            cu = o.animation_data and o.animation_data.action and o.animation_data.action.fcurves.find(at)
            if cu:
                cu.mute = False
    bpy.ops.wm.save_as_mainfile(filepath=str(work / "mapped.blend"), compress=True, copy=True)
    for o in sc.objects:
        if o.type in ("MESH", "CURVE", "FONT", "VOLUME") and (clear(o) or o.get("sudden")):
            o.animation_data_clear()
            o.hide_render = True
    sc.render.engine, sc.eevee.taa_render_samples = "BLENDER_EEVEE_NEXT", 1
    sc.view_layers[0].use_pass_z = True
    sc.use_nodes = True
    nt = sc.node_tree
    nt.nodes.clear()
    rl, fo = nt.nodes.new("CompositorNodeRLayers"), nt.nodes.new("CompositorNodeOutputFile")
    fo.base_path = str(work)
    fo.format.file_format, fo.format.color_mode, fo.format.color_depth = "OPEN_EXR", "RGB", "32"
    fo.file_slots[0].path = "z"
    nt.links.new(rl.outputs["Depth"], fo.inputs[0])
    W, H = sc.render.resolution_x, sc.render.resolution_y
    marks = sorted((m.frame, m.name) for m in sc.timeline_markers if m.camera)
    Z, ZP, C, lens, where = [], [], [], [], []

    def depth(f):
        bpy.ops.render.render()
        p = work / f"z{f:04d}.exr"
        im = bpy.data.images.load(str(p))
        z = np.array(im.pixels[:], np.float32).reshape(H, W, -1)[::-1, :, 0]
        bpy.data.images.remove(im)
        p.unlink()
        return np.where(z > 0.99 * sc.camera.data.clip_end, 1e10, z)  # nothing there: sky

    shape = {o.name: [] for o in folk if o.name in names}
    for o in folk:
        for m in o.modifiers:
            m.show_viewport = False  # thickness is not needed to know where a spot is
    for f in map(int, rest):  # with people
        sc.frame_set(f)
        ZP.append(depth(f))
        dg = bpy.context.evaluated_depsgraph_get()
        for k in shape:
            o = sc.objects[k]
            e = o.evaluated_get(dg)
            n = len(o.data.vertices)
            if o.hide_render or len(e.data.vertices) != n:
                shape[k].append(np.full((n, 3), np.nan, np.float32))
                continue
            v = np.empty(3 * n, np.float32)
            e.data.vertices.foreach_get("co", v)
            M = np.array(o.matrix_world)
            shape[k].append((v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]).astype(np.float32))
    for k, v in shape.items():
        out[f"V{names.index(k)}"] = np.stack(v)
    keep = set(parts)
    for o in sc.objects:  # the set alone
        if o not in keep and o.type not in ("CAMERA", "EMPTY"):
            o.animation_data_clear()
            o.hide_render = True
    for f in map(int, rest):
        sc.frame_set(f)
        Z.append(depth(f))
        c = sc.camera
        C.append(np.array(c.matrix_world))
        lens.append(c.data.lens / c.data.sensor_width * W)
        a, k = [m for m in marks if m[0] <= f][-1]
        where.append((int(k.replace("cut", "")), f - a))
    np.savez(work / "dump.npz", z=np.array(Z), zp=np.array(ZP), cam=np.array(C), f=np.array(lens), where=np.array(where), names=np.array(names),
             solid=np.array([bool(sc.objects[k].get("own_map") or sc.objects[k].get("whole")) for k in names]),
             whole=np.array([bool(sc.objects[k].get("whole")) for k in names]), **out)
    print("dumped", len(names), "parts,", len(Z), "depths")

if mode == "wear":
    todo, gain = json.loads((work / "skins.json").read_text("utf-8")), 2.0 ** -sc.view_settings.exposure

    marks = sorted((m.frame, m.name.replace("cut", "")) for m in sc.timeline_markers if m.camera)
    final = "--again" not in rest
    tex = Path(rest[0]).with_suffix("").with_name(Path(rest[0]).stem + "_tex")  # pictures that change from cut to cut
    if final and tex.exists():
        shutil.rmtree(tex)

    def film(nt, f, uv):
        n = nt.nodes.new("ShaderNodeTexImage" if uv else "ShaderNodeTexEnvironment")
        f, own = f if isinstance(f, list) else (f, None)
        path = work / f
        if own and final:
            tex.mkdir(exist_ok=True)
            for p in work.glob(f.replace("_0001.png", "_*.png")):
                if int(p.stem[-4:]) <= len(own) + 1:
                    shutil.copy(p, tex / p.name)
            path = tex / f
        n.image = bpy.data.images.load(str(path))
        n.image.alpha_mode = "CHANNEL_PACKED"
        if own:
            n.image.source = "SEQUENCE"
            u = n.image_user
            u.frame_duration, u.frame_start, u.use_auto_refresh = 1, 1, True
            for a, c in marks:
                u.frame_offset = own.get(c, 0)
                u.keyframe_insert("frame_offset", frame=a)
            for fc in nt.animation_data.action.fcurves:
                for k in fc.keyframe_points:
                    k.interpolation = "CONSTANT"
        elif final:
            n.image.pack()
        if uv:
            u = nt.nodes.new("ShaderNodeUVMap")
            u.uv_map = "film"
            nt.links.new(u.outputs[0], n.inputs[0])
        return n

    def dress(m, f):
        """The film where it saw the part (the picture's alpha), the material the set was given everywhere else."""
        nt = m.node_tree
        o = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
        if not o.inputs[0].links:
            return
        was, new, link = o.inputs[0].links[0].from_socket, nt.nodes.new, nt.links.new
        t, e, mx = film(nt, f, True), new("ShaderNodeEmission"), new("ShaderNodeMixShader")
        # the film's light is in its colours already; only nearness to feet and things darkens a floor
        ao, g, up, near, flat, st = (new(k) for k in ("ShaderNodeAmbientOcclusion", "ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ",
                                                      "ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeMix"))
        ao.inputs["Distance"].default_value = 0.35
        near.inputs["To Min"].default_value, near.inputs["To Max"].default_value = 0.45 * gain, gain
        flat.operation, flat.inputs[1].default_value = "GREATER_THAN", 0.8
        st.inputs[2].default_value = gain
        link(g.outputs["Normal"], up.inputs[0])
        link(ao.outputs["AO"], near.inputs["Value"])
        link(up.outputs["Z"], flat.inputs[0])
        link(flat.outputs[0], st.inputs[0])
        link(near.outputs[0], st.inputs[3])
        link(t.outputs["Color"], e.inputs["Color"])
        link(st.outputs[0], e.inputs["Strength"])
        link(t.outputs["Alpha"], mx.inputs[0])
        link(was, mx.inputs[1])
        link(e.outputs[0], mx.inputs[2])
        link(mx.outputs[0], o.inputs[0])

    for name, f in todo["parts"].items():
        ob = sc.objects[name]
        if not ob.data.materials or not any(ob.data.materials):
            ob.data.materials.clear()
            m = bpy.data.materials.new("plain")
            m.use_nodes = True
            ob.data.materials.append(m)
        for s in ob.material_slots:
            if s.material:
                s.material = s.material.copy()
                dress(s.material, f)
    if todo.get("sky") and sc.world:
        sc.world.use_nodes = True
        nt = sc.world.node_tree
        o = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
        was = o.inputs[0].links[0].from_socket if o.inputs[0].links else None
        t, b, lp, mx = film(nt, todo["sky"], False), nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
        b.inputs[1].default_value = gain
        nt.links.new(t.outputs[0], b.inputs[0])
        nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
        if was:
            nt.links.new(was, mx.inputs[1])
        nt.links.new(b.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], o.inputs[0])
    sc.use_nodes = False  # bloom and grading are in the film's colours
    if "--again" not in rest:
        bpy.ops.wm.save_as_mainfile(filepath=rest[0], compress=True)
    print("painted", len(todo["parts"]), "parts")
    if "--again" in rest:  # the painted scene at the film's frames, to be laid over the film
        sc.render.image_settings.file_format = "PNG"
        sc.eevee.taa_render_samples = 8
        for f in rest[rest.index("--again") + 1:]:
            sc.frame_set(int(f))
            sc.render.filepath = str(work / f"r{int(f):04d}.png")
            bpy.ops.render.render(write_still=True)
    if "--movie" in rest:
        sc.render.resolution_x, sc.render.resolution_y = 640, 2 * round(320 * sc.render.resolution_y / sc.render.resolution_x)
        sc.eevee.taa_render_samples = 12
        sc.render.image_settings.file_format = "PNG"
        sc.render.filepath = str(Path(rest[rest.index("--movie") + 1]) / "f")
        bpy.ops.render.render(animation=True)
    if "--turn" in rest:  # FRAME:DEGREES ... stills from beside the film's camera
        from mathutils import Matrix, Vector
        k = rest.index("--turn")
        sc.render.image_settings.file_format = "PNG"
        sc.render.resolution_x, sc.render.resolution_y = 640, 2 * round(320 * sc.render.resolution_y / sc.render.resolution_x)
        for s in rest[k + 2:]:
            fr, deg, far = (float(x) for x in s.split(":"))
            sc.frame_set(int(fr))
            c = sc.camera
            M = c.matrix_world.copy()
            p = M @ Vector((0, 0, -far))
            cam = bpy.data.objects.new("beside", c.data.copy())
            sc.collection.objects.link(cam)
            cam.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(np.radians(deg), 4, "Z") @ Matrix.Translation(-p) @ M
            was = [(m, m.camera) for m in sc.timeline_markers]
            for m, _ in was:
                m.camera = cam
            sc.camera = cam
            sc.render.filepath = str(Path(rest[k + 1]) / f"turn_{int(fr)}_{int(deg)}.png")
            bpy.ops.render.render(write_still=True)
            for m, q in was:
                m.camera = q
