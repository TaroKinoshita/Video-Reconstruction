"""Reference video for V2V from a stage .blend: one cut's frame range as grey clay, from the film's camera or a turned one.

    blender -b STAGE.blend -P src/vrecon/scene/stage_control.py -- CUT FIRST COUNT TURN_DEG WIDTH HEIGHT OUT_DIR [CATEGORIES.json]

With CATEGORIES.json ({"categories": {thing: category}}, things = SetRoot's children, as scripts/categorize_blend.py
writes them) the clay is coloured by category, the semantic clay of PLAN v2 P5: people orange, held things cyan, ground,
structure, furniture, props and nature each one fixed colour (scripts/export_clay_blend.py SEMANTIC). Shading stays.

TURN_DEG may be a ramp "A:B[:RISE_M]": the swing goes from A to B degrees over the clip and the camera rises RISE_M metres
by the end (a bold move made while the people act). CATEGORIES.json may instead hold {"colours": {thing: [r, g, b]}}: one
colour per thing (scripts/stage_colours.py), people under "person:<name>" keys.
TURN_DEG swings the whole camera path about the person (vertical axis, their hips in the middle frame). Smoke and other
volumes are left out (they would be solid boxes). The set's shapes and the people are exactly the scene's. Writes PNGs.
"""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

_a = sys.argv[sys.argv.index("--") + 1:]
cut, first, count, turn, w, h, out = _a[:7]
_cj = __import__("json").load(open(_a[7], encoding="utf-8")) if len(_a) > 7 else None
cats = _cj.get("categories") if _cj else None
colours = _cj.get("colours") if _cj else None
SEMANTIC = {"person": (0.95, 0.55, 0.15), "held": (0.15, 0.85, 0.95), "ground": (0.45, 0.6, 0.4),
            "structure": (0.55, 0.55, 0.75), "furniture": (0.75, 0.55, 0.35), "prop": (0.9, 0.85, 0.3),
            "vehicle": (0.85, 0.3, 0.3), "nature": (0.3, 0.7, 0.35), "sky": (0.8, 0.88, 0.95)}
first, count, w, h = int(first), int(count), int(w), int(h)
sc = bpy.context.scene
a = next(m.frame for m in sc.timeline_markers if m.name == f"cut{cut}")
cam = bpy.data.objects[f"Cam_{cut}"]
for ob in bpy.data.objects:
    if ob.get("film_gaps") and any(float(x) for x in str(turn).split(":")):  # a moved camera sees people the film loses behind a wall
        for g0, g1 in ob["film_gaps"]:
            for fr in (g0, g1):
                ob.hide_render = False
                ob.keyframe_insert("hide_render", frame=fr)
    if ob.name.startswith(("Wake", "Flash")):  # light effects, not shapes
        ob.animation_data_clear()
        ob.hide_render = True
    if ob.type == "MESH" and any(s.material and s.material.node_tree and any(n.type == "PRINCIPLED_VOLUME" or n.type == "VOLUME_PRINCIPLED"
                                 for n in s.material.node_tree.nodes) for s in ob.material_slots):
        ob.animation_data_clear()
        ob.hide_render = True
sc.frame_set(a + first + count // 2)
dg = bpy.context.evaluated_depsgraph_get()
body = next(o for o in bpy.data.objects if o.name.endswith(f"_{cut}_body"))
ev = body.evaluated_get(dg)
co = np.zeros(3 * len(ev.data.vertices), np.float32)
ev.data.vertices.foreach_get("co", co)
o = Vector([float(x) for x in np.median(co.reshape(-1, 3), 0)])
_t = [float(x) for x in str(turn).split(":")]
a0, a1, rise = (_t[0], _t[0], 0.0) if len(_t) == 1 else (_t[0], _t[1], _t[2] if len(_t) > 2 else 0.0)


def T_at(i):
    k = i / max(1, count - 1)
    k = k * k * (3 - 2 * k)  # ease in and out
    return Matrix.Translation(Vector((0, 0, rise * k))) @ Matrix.Translation(o) @         Matrix.Rotation(np.radians(a0 + (a1 - a0) * k), 4, "Z") @ Matrix.Translation(-o)
sc.timeline_markers.clear()
c2 = bpy.data.objects.new("ControlCam", cam.data.copy())
sc.collection.objects.link(c2)
sc.camera = c2
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type, sh.single_color = "STUDIO", "SINGLE", (0.75, 0.75, 0.75)
if cats is not None or colours is not None:
    sh.color_type = "OBJECT"

    def top(o):
        while o.parent is not None and o.parent.name != "SetRoot" and not o.parent.name.startswith("fix_"):
            o = o.parent
        return o
    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        t = top(ob)
        if t.parent is not None and t.parent.name.startswith("fix_") or "People" in [c.name for c in ob.users_collection]                 or ob.name.startswith(("man_", "woman_", "person_")):
            cat = "person"
        else:
            cat = cats.get(t.name.split(".")[0], "prop") if cats else None
        if colours is not None:
            if cat == "person":
                key = "person:" + next((x for x in ("man", "woman", "person") if ob.name.startswith(x + "_")), ob.name.split("_")[0]) +                     "_" + ob.name.split("_")[1] if "_" in ob.name else "person:" + ob.name
                ob.color = (*colours.get(key, (0.95, 0.55, 0.15)), 1)
            else:
                ob.color = (*colours.get(t.name.split(".")[0], (0.6, 0.6, 0.6)), 1)
        else:
            ob.color = (*SEMANTIC.get(cat, SEMANTIC["prop"]), 1)
sh.show_cavity, sh.show_shadows, sh.shadow_intensity = True, True, 0.35
sh.background_type, sh.background_color = "VIEWPORT", (0.9, 0.9, 0.9)
sc.display.render_aa = "8"
sc.view_settings.view_transform = "Standard"
sc.render.film_transparent = False
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
sc.render.image_settings.file_format = "PNG"
AIM = None
if a0 != a1 or rise:  # the people's middle over the clip (every 8th frame): a fixed point for the moved camera to look at
    _pts, _ts, _mids = [], [], []
    for _i in list(range(0, count, 4)) + [count - 1]:
        sc.frame_set(a + first + _i)
        _dg = bpy.context.evaluated_depsgraph_get()
        _f = [ob.matrix_world @ Vector(c) for ob in bpy.data.objects
              if ob.type == "MESH" and ob.visible_get() and (ob.name.startswith(("man_", "woman_", "person_"))
                                                            or (ob.parent and ob.parent.name.startswith("fix_")))
              for c in ob.evaluated_get(_dg).bound_box]
        if _f:
            _pts += _f; _ts.append(_i); _mids.append(sum(_f, Vector()) / len(_f))
    AIM = sum(_pts, Vector()) / len(_pts) if _pts else o.copy()
    # where to look in each frame: the people's middle, smoothed over about two seconds (sideways only, height fixed),
    # so the people stay centred while the camera never jiggles with their steps
    _ts_a = np.array(_ts, float); _m = np.array([[v.x, v.y] for v in _mids])
    _all = np.arange(count, dtype=float)
    _raw = np.stack([np.interp(_all, _ts_a, _m[:, j]) for j in (0, 1)], 1) if len(_ts) else np.tile([AIM.x, AIM.y], (count, 1))
    _sig = 48.0
    _ker = np.exp(-0.5 * (np.arange(-150, 151) / _sig) ** 2); _ker /= _ker.sum()
    _pad = np.pad(_raw, ((150, 150), (0, 0)), mode="edge")
    LOOK = np.stack([np.convolve(_pad[:, j], _ker, mode="valid") for j in (0, 1)], 1)
_only = {int(x) for x in __import__("os").environ.get("STAGE_ONLY", "").split(",") if x.strip()}  # preview: these frames only
for i in range(count):
    if _only and i not in _only:
        continue
    sc.frame_set(a + first + i)
    M = T_at(i) @ cam.matrix_world
    if a0 != a1 or rise:  # a moved camera must stay inside the room: pull it in towards the people when a wall is between
        dg_ = bpy.context.evaluated_depsgraph_get()
        eye_ = M.translation.copy()
        piv = Vector((AIM.x, AIM.y, eye_.z))
        d_ = eye_ - piv
        dist, start = d_.length, piv.copy()
        dirn = d_.normalized()
        travelled = 0.0
        while travelled < dist:
            ok, loc, _, _, hob, _ = sc.ray_cast(dg_, start, dirn, distance=dist - travelled)
            if not ok:
                break
            step_ = (loc - start).length
            if hob.name.startswith(("man_", "woman_", "person_")) or (hob.parent and hob.parent.name.startswith("fix_")):
                start = loc + dirn * 1e-3; travelled += step_ + 1e-3
                continue
            M = M.copy(); M.translation = piv + dirn * max(0.8, travelled + step_ - 0.35)
            break
    if a0 != a1 or rise:  # look at one fixed point (the people's middle over the whole clip), never follow their motion
        fwd_now = -(M.to_3x3() @ Vector((0, 0, 1)))
        want = (Vector((LOOK[i][0], LOOK[i][1], AIM.z)) - M.translation).normalized()
        k = min(1.0, i / max(1, (count - 1) / 3))  # from the film's framing to centred within the first third
        k = k * k * (3 - 2 * k)
        q = fwd_now.rotation_difference(fwd_now.lerp(want, k).normalized())
        loc = M.translation.copy()
        M = Matrix.Translation(loc) @ q.to_matrix().to_4x4() @ Matrix.Translation(-loc) @ M
    c2.matrix_world = M
    sc.render.filepath = str(Path(out) / f"{i:04d}.png")
    bpy.ops.render.render(write_still=True)
