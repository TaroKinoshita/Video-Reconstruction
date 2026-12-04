"""Blender-side builder: measured cameras and bodies (scripts/stage_prep.py) + a set written freely as a bpy script.

    blender -b --factory-startup -P src/vrecon/scene/stage_blend.py -- STAGE.npz SET.py OUT.blend
        [--stills DIR cut:frame[:turn_deg[:dolly]] ...]

SET.py defines build(h): h gives helpers (box, cyl, mat, poly, ...) in the set's own axes; it may use bpy as it likes.
Cuts follow each other on one timeline (markers switch the cameras); a person's body shows only in its own cut.
--stills renders the given film frames; turn_deg orbits the camera about the person, to look from where the film never did.
"""
import importlib.util
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
d = np.load(argv[0])
info = json.loads(str(d["info"]))
out = argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
W, H = info.get("size", [1280, 534])
sc.render.resolution_x, sc.render.resolution_y = W, H
fps = info.get("fps", 24.0)
sc.render.fps = max(1, round(fps))
sc.render.fps_base = sc.render.fps / fps


def collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or sc.collection).children.link(c)
    return c


class Help:
    """Building helpers for set scripts. root: an empty; everything built is parented to it (the set's own axes)."""

    def __init__(self):
        self.col = collection("Set")
        self.root = bpy.data.objects.new("SetRoot", None)
        self.col.objects.link(self.root)
        self.mats, self.d, self.info = {}, d, info

    def origin(self, xy, yaw_deg):
        self.root.location = (*xy, 0)
        self.root.rotation_euler = (0, 0, np.radians(yaw_deg))

    def group(self, name):
        c = collection(name, self.col)
        return c

    def mat(self, name, rgb, rough=0.8, metal=0.0, noise=0.0, scale=3.0, alpha=1.0, spec=0.3):
        if name in self.mats:
            return self.mats[name]
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        b.inputs["Specular IOR Level"].default_value = spec
        b.inputs["Alpha"].default_value = alpha
        if noise:
            tc, no, ra = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeMapRange"))
            no.inputs["Scale"].default_value = scale
            no.inputs["Detail"].default_value = 8
            ra.inputs["From Min"].default_value, ra.inputs["From Max"].default_value = 0.3, 0.7
            ra.inputs["To Min"].default_value, ra.inputs["To Max"].default_value = 1 - noise, 1 + noise
            mx = nt.nodes.new("ShaderNodeVectorMath")
            mx.operation = "SCALE"
            mx.inputs[0].default_value = rgb
            nt.links.new(tc.outputs["Object"], no.inputs["Vector"])
            nt.links.new(no.outputs["Fac"], ra.inputs["Value"])
            nt.links.new(ra.outputs["Result"], mx.inputs["Scale"])
            nt.links.new(mx.outputs["Vector"], b.inputs["Base Color"])
        self.mats[name] = m
        return m

    def mesh(self, name, V, F, mat, group=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F])
        me.update()
        if mat:
            me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        (group or self.col).objects.link(ob)
        ob.parent = self.root
        return ob

    def boxes(self, name, items, mat, group=None, bevel=0.0):
        """One object from many boxes: (x0, y0, z0, x1, y1, z1)."""
        V, F = [], []
        for x0, y0, z0, x1, y1, z1 in items:
            k = len(V)
            V += [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            F += [(k, k + 3, k + 2, k + 1), (k + 4, k + 5, k + 6, k + 7)] + \
                 [(k + i, k + (i + 1) % 4, k + 4 + (i + 1) % 4, k + 4 + i) for i in range(4)]
        ob = self.mesh(name, V, F, mat, group)
        if bevel:
            m = ob.modifiers.new("bevel", "BEVEL")
            m.width, m.segments = bevel, 2
        return ob

    def box(self, name, b, mat, group=None, bevel=0.0, yaw=0.0, pivot=None):
        ob = self.boxes(name, [b], mat, group, bevel)
        if yaw:
            p = Vector(pivot or (b[0], b[1], 0))
            ob.matrix_local = Matrix.Translation(p) @ Matrix.Rotation(np.radians(yaw), 4, "Z") @ Matrix.Translation(-p)
        return ob

    def tube(self, name, pts, r, mat, group=None):
        cu = bpy.data.curves.new(name, "CURVE")
        cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", r, 3
        for line in (pts if isinstance(pts[0][0], (list, tuple)) else [pts]):
            s = cu.splines.new("POLY")
            s.points.add(len(line) - 1)
            for p, q in zip(s.points, line):
                p.co = (*q, 1)
        cu.materials.append(mat)
        ob = bpy.data.objects.new(name, cu)
        (group or self.col).objects.link(ob)
        ob.parent = self.root
        return ob

    def only_in(self, ob_or_col, cuts):
        """Show objects only in these cuts (effects, things that moved between cuts)."""
        obs = ob_or_col.objects if hasattr(ob_or_col, "objects") else [ob_or_col]
        for ob in obs:
            for c, (a, n) in slots.items():
                for attr in ("hide_render", "hide_viewport"):
                    setattr(ob, attr, c not in cuts)
                    ob.keyframe_insert(attr, frame=a)

    def wild(self, ob_or_col, cut, first, last):
        """A wild wall: taken away for frames first..last of a cut, while the camera is behind it."""
        a, n = slots[cut]
        for ob in (ob_or_col.objects if hasattr(ob_or_col, "objects") else [ob_or_col]):
            for attr in ("hide_render", "hide_viewport"):
                for f, v in ((1, False), (a + first, True), (a + last + 1, False)):
                    setattr(ob, attr, v)
                    ob.keyframe_insert(attr, frame=f)

    def pistol(self, name):
        """A plain pistol, barrel along +y, grip below the origin."""
        g = self.boxes(name, [(-.016, -.03, .02, .016, .19, .055), (-.013, -.03, -.09, .013, .02, .02),
                              (-.005, .02, -.025, .005, .07, -.018)], self.mat("gun", (.012, .013, .014), .35, metal=.5), bevel=.004)
        g.parent = None
        return g

    def in_hand(self, ob, cut, side="r", pid=None, aim=None, first=0, last=None):
        """Put an object (its +y pointing ahead) in a person's hand for frames first..last of a cut. It points along the
        forearm, or at `aim` (a point, or another person's id: their head). Returns the positions of y = 0.22 (the muzzle)."""
        elbow, wrist, mid = (8, 41, 29) if side == "r" else (7, 62, 50)
        pid = pid or str(cut)
        a, n = slots[cut]
        K, ts = d[f"kp_{pid}"], d[f"body_{pid}_t"]
        ob.rotation_mode = "QUATERNION"
        tips, side_ = [], None
        for i, (k, t) in enumerate(zip(K, ts)):
            hand = k[mid] * .6 + k[wrist] * .4
            to = k[wrist] - k[elbow]
            if isinstance(aim, str):
                to = d[f"kp_{aim}"][int(np.argmin(np.abs(d[f"body_{aim}_t"] - t)))][0] - hand
            elif aim is not None:
                to = np.asarray(aim) - hand
            y = Vector(to.tolist()).normalized()
            x = y.cross(Vector((0, 0, 1)))
            if side_ is not None:  # pointing nearly straight up or down, "level" flips: keep the last roll there
                x = x * x.length + (side_ - y * side_.dot(y)) * (1 - x.length) if x.dot(side_) > 0 else side_ - y * side_.dot(y)
            x = side_ = x.normalized()
            R = Matrix((x, y, x.cross(y))).transposed()
            ob.location = Vector(hand.tolist()) + R @ Vector((0, .05, .04))
            ob.rotation_quaternion = R.to_quaternion()
            ob.keyframe_insert("location", frame=a + int(t))
            ob.keyframe_insert("rotation_quaternion", frame=a + int(t))
            tips.append((int(t), ob.location + R @ Vector((0, .22, .04)), y))
        self.during(ob, cut, first, n - 1 if last is None else last)
        return tips

    def during(self, ob, cut, first, last):
        """Show an object only in frames first..last of a cut."""
        a, n = slots[cut]
        for attr in ("hide_render", "hide_viewport"):
            for f, v in ((0, True), (a + first, False), (a + last + 1, True)):
                setattr(ob, attr, v)
                ob.keyframe_insert(attr, frame=f)

    def glow(self, name, rgb, power, alpha=1.0):
        m = self.mat(name, rgb, alpha=alpha)
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*rgb, 1), power
        return m

    def flash(self, name, cut, tips, frame, size=.16, frames=2):
        """Muzzle flash with its light at the muzzle positions in_hand returned."""
        _, p, y = min(tips, key=lambda q: abs(q[0] - frame))
        rng, V, F = np.random.default_rng(frame), [], []
        q = y.to_track_quat("Y", "Z")
        for _ in range(9):
            e = Vector((rng.normal() * .35, 1, rng.normal() * .35)).normalized() * size * float(rng.uniform(.6, 1.5))
            s = e.cross(Vector((rng.normal(), rng.normal(), rng.normal()))).normalized() * size * .16
            k = len(V)
            V += [p + q @ v for v in (Vector((0, 0, 0)), e * .45 + s, e, e * .45 - s)]
            F.append((k, k + 1, k + 2, k + 3))
        ob = self.mesh(name, V, F, self.glow("flash", (1.0, .78, .42), 9))
        li = bpy.data.lights.new(name, "POINT")
        li.energy, li.color, li.shadow_soft_size = 35, (1, .75, .4), .05
        lo = bpy.data.objects.new(name + "Light", li)
        lo.location = p + y * .1
        self.col.objects.link(lo)
        ob["sudden"] = True
        for o in (ob, lo):
            self.during(o, cut, frame, frame + frames - 1)

    def wake(self, name, cut, p0, p1, first, last, r=.035, step=.07, rgb=(.10, .25, .34)):
        """A slow-motion bullet's wake: a row of thin rings from p0 to p1."""
        p0, p1 = Vector(p0), Vector(p1)
        y, n = (p1 - p0).normalized(), int((p1 - p0).length / step)
        q = y.to_track_quat("Z", "Y")
        rings = [[tuple(p0 + y * step * i + q @ Vector((r * np.cos(t), r * np.sin(t), 0))) for t in np.linspace(0, 2 * np.pi, 13)] for i in range(n)]
        ob = self.tube(name, rings, .004, self.glow("wake", rgb, .5, .3))
        ob.visible_shadow, ob["sudden"] = False, True
        self.during(ob, cut, first, last)


def weights(ts, frames):
    """Share of every sample in every frame: a smooth curve through the samples (Hermite, slopes from both neighbours)."""
    t, n = np.array(ts, float), len(ts)
    S = np.zeros((n, n))  # slope at each sample, as shares
    for j in range(n):
        p, q = max(0, j - 1), min(n - 1, j + 1)
        S[j, q] += 1 / (t[q] - t[p])
        S[j, p] -= 1 / (t[q] - t[p])
    eye, W = np.eye(n), []
    for f in frames:
        j = int(np.clip(np.searchsorted(t, f, "right") - 1, 0, n - 2))
        h = t[j + 1] - t[j]
        u = (f - t[j]) / h
        W.append((2 * u**3 - 3 * u**2 + 1) * eye[j] + (u**3 - 2 * u**2 + u) * h * S[j]
                 + (3 * u**2 - 2 * u**3) * eye[j + 1] + (u**3 - u**2) * h * S[j + 1])
    return np.array(W)


def redraw(fc, frames, values):
    """An animation curve with a value on every frame."""
    fc.keyframe_points.clear()
    fc.keyframe_points.add(len(frames))
    fc.keyframe_points.foreach_set("co", np.stack([frames, values], 1).astype(np.float32).ravel())
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"
    fc.update()


def animated(name, V, F, ts, a, n, col, rgb=None, colour=None, rough=0.7):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V[0]))
    me.vertices.foreach_set("co", V[0].ravel())
    me.loops.add(3 * len(F))
    me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(F), 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.15
    if rgb is not None:
        at = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
        at.data.foreach_set("color", np.c_[rgb, np.ones(len(rgb), np.float32)].astype(np.float32).ravel())
        vc = m.node_tree.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = "col"
        m.node_tree.links.new(vc.outputs["Color"], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = (*colour, 1)
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    ob.shape_key_add(name="Basis", from_mix=False)
    ts = [int(t) for t in ts]
    keys = []
    for j, t in enumerate(ts):
        k = ob.shape_key_add(name=f"f{t:04d}", from_mix=False)
        k.data.foreach_set("co", V[j].ravel())
        k.slider_min = -1.0
        keys.append(k)
    if len(ts) == 1:
        keys[0].value = 1.0
    else:
        frames = np.arange(ts[0], ts[-1] + 1)
        W = weights(ts, frames)
        for j, k in enumerate(keys):
            on = np.flatnonzero(np.abs(W[:, j]) > 1e-6)
            on = np.arange(max(0, on[0] - 1), min(len(frames), on[-1] + 2))
            k.value = 0.0
            k.keyframe_insert("value", frame=a + ts[0])
            fc = me.shape_keys.animation_data.action.fcurves.find(f'key_blocks["{k.name}"].value')
            redraw(fc, a + frames[on], W[on, j])
    for attr in ("hide_render", "hide_viewport"):
        for fr, v in ((0, True), (a, False), (a + n, True)):
            setattr(ob, attr, v)
            ob.keyframe_insert(attr, frame=fr)
    return ob


def suit(ob, uvw, shirt, tie):
    """Shirt and tie on the body's material, drawn from garment.suit_coords."""
    me = ob.data
    at = me.color_attributes.new("suit", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.c_[uvw, np.ones(len(uvw), np.float32)].astype(np.float32).ravel())
    nt = me.materials[0].node_tree
    b, base = nt.nodes["Principled BSDF"], next(n for n in nt.nodes if n.type == "VERTEX_COLOR")
    vc, sp = nt.nodes.new("ShaderNodeVertexColor"), nt.nodes.new("ShaderNodeSeparateColor")
    vc.layer_name = "suit"
    nt.links.new(vc.outputs["Color"], sp.inputs[0])

    def m(op, *xs):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for i, x in enumerate(xs):
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                nt.links.new(x, n.inputs[i])
        return n.outputs[0]

    x, hh, front = sp.outputs[0], sp.outputs[1], m("GREATER_THAN", sp.outputs[2], 0.5)
    on = m("MULTIPLY", front, m("MULTIPLY", m("GREATER_THAN", hh, 0.36), m("LESS_THAN", hh, 1.03)))
    col = base.outputs["Color"]
    for rgb, half in ((shirt, m("MULTIPLY", m("SUBTRACT", hh, 0.34), 0.14)), (tie, m("SUBTRACT", 0.042, m("MULTIPLY", hh, 0.024)))):
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        nt.links.new(m("MULTIPLY", on, m("LESS_THAN", x, half)), mx.inputs["Factor"])
        nt.links.new(col, mx.inputs[6])
        mx.inputs[7].default_value = (*rgb, 1)
        col = mx.outputs[2]
    nt.links.new(col, b.inputs["Base Color"])


slots, start = {}, 1
for key in sorted(info["cuts"], key=int):
    slots[int(key)] = (start, info["cuts"][key]["frames"])
    start += info["cuts"][key]["frames"]
sc.frame_start, sc.frame_end = 1, start - 1
cams, people = collection("Cameras"), collection("People")
cam_obs = {}
for c, (a, n) in slots.items():
    cd = bpy.data.cameras.new(f"Cam_{c}")
    cd.sensor_width, cd.lens = 36, info["cuts"][str(c)]["lens_35mm"]
    cd.clip_start, cd.clip_end = 0.05, 2000
    ob = bpy.data.objects.new(f"Cam_{c}", cd)
    ob.rotation_mode = "QUATERNION"
    cams.objects.link(ob)
    q0 = None
    for i in range(n):
        M = Matrix(d[f"cam_{c}"][i].tolist())
        q = M.to_quaternion()
        if q0 is not None and q0.dot(q) < 0:
            q.negate()
        q0 = q
        ob.location, ob.rotation_quaternion = M.to_translation(), q
        ob.keyframe_insert("location", frame=a + i)
        ob.keyframe_insert("rotation_quaternion", frame=a + i)
    mk = sc.timeline_markers.new(f"cut{c}", frame=a)
    mk.camera = ob
    cam_obs[c] = ob
    for pid, who in info["cuts"][str(c)].get("bodies", {}).items():
        w = info["people"][who]
        pc = collection(f"{who}_cut{c}", people)
        ts = d[f"body_{pid}_t"]
        bo = animated(f"{who}_{c}_body", d[f"body_{pid}_v"], d[f"body_{pid}_f"], ts, a, n, pc, rgb=d[f"body_{pid}_col"])
        if f"suit_{pid}" in d.files:
            suit(bo, d[f"suit_{pid}"], w["shirt"], w.get("tie", [0.01] * 3))
        if f"hair_{pid}_v" in d.files:
            animated(f"{who}_{c}_hair", d[f"hair_{pid}_v"], d[f"hair_{pid}_f"], ts, a, n, pc, colour=w.get("hair", [0.015, 0.01, 0.008]), rough=0.45)
        if f"face_{pid}_v" in d.files:
            animated(f"{who}_{c}_face", d[f"face_{pid}_v"], d[f"face_{pid}_f"], ts, a, n, pc, rgb=d[f"face_{pid}_col"], rough=0.3)
        for g in ("jacket", "skirt"):
            if f"{g}_{pid}_v" in d.files:
                o = animated(f"{who}_{c}_{g}", d[f"{g}_{pid}_v"], d[f"{g}_{pid}_f"], ts, a, n, pc,
                             colour=w.get("coat_colour", [0.01] * 3), rough=0.55)
                m = o.modifiers.new("thick", "SOLIDIFY")
                m.thickness = 0.008

for e in info.get("extras", []):
    k, (a, n) = f"extra{e['cut']}_{e['from']}", slots[e["cut"]]
    eo = animated(k, d[k + "_v"], d[k + "_f"], [0], a, n, people, rgb=d[k + "_col"])
    if k + "_suit" in d.files:
        src = str(e["from"])
        w = info["people"][info["cuts"][src.split("p")[0]]["bodies"][src]]
        suit(eo, d[k + "_suit"], w["shirt"], w.get("tie", [0.01] * 3))

spec = importlib.util.spec_from_file_location("set_script", argv[1])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
h = Help()
h.slots, h.sc, h.cams = slots, sc, cam_obs
mod.build(h)


def in_step():
    """Everything a set script animates on the bodies' samples (clothes, hair, things held) moves on the same smooth
    curve as the bodies; with straight lines in between, it would shake against them."""
    for me in bpy.data.meshes:  # shape keys that take turns: 0, 1, 0 in straight lines
        act = me.shape_keys and me.shape_keys.animation_data and me.shape_keys.animation_data.action
        hats = []
        for fc in act.fcurves if act else []:
            co = np.array([kp.co[:] for kp in fc.keyframe_points])
            if len(co) <= 3 and fc.data_path.endswith(".value") and abs(co[:, 1].max() - 1) < 1e-4:
                hats.append((int(round(co[co[:, 1].argmax(), 0])), fc))
        hats.sort(key=lambda q: q[0])
        ts = [t for t, _ in hats]
        if len(ts) < 4 or len(set(ts)) < len(ts) or len(hats) < len(act.fcurves):
            continue
        frames = np.arange(ts[0], ts[-1] + 1)
        W = weights(ts, frames)
        for k in me.shape_keys.key_blocks:
            k.slider_min = -1.0
        for j, (_, fc) in enumerate(hats):
            on = np.flatnonzero(np.abs(W[:, j]) > 1e-6)
            on = np.arange(max(0, on[0] - 1), min(len(frames), on[-1] + 2))
            redraw(fc, frames[on], W[on, j])
    for ob in sc.objects:  # things keyed as a whole
        act = ob.type != "CAMERA" and ob.animation_data and ob.animation_data.action
        fl, fq = ([act.fcurves.find(p, index=i) for i in range(n)] if act else [None]
                  for p, n in (("location", 3), ("rotation_quaternion", 4)))
        if None in fl:
            continue
        ts = np.array([kp.co[0] for kp in fl[0].keyframe_points]).round().astype(int)
        turns = None not in fq and all(len(f.keyframe_points) == len(ts) for f in fq)
        if len(ts) < 5 or any(len(f.keyframe_points) != len(ts) for f in fl) or np.median(np.diff(ts)) > 6 or np.diff(ts).min() < 1:
            continue
        frames = np.arange(ts[0], ts[-1] + 1)
        W = weights(ts.tolist(), frames)
        Y, m = (np.array([[kp.co[1] for kp in f.keyframe_points] for f in fl]).T), np.zeros(3)
        if turns:
            Q = np.array([[kp.co[1] for kp in f.keyframe_points] for f in fq]).T
            for i in range(1, len(Q)):
                Q[i] *= -1 if Q[i] @ Q[i - 1] < 0 else 1
            if ob.type == "MESH" and len(ob.data.vertices):  # the thing's own middle follows the curve: turning about a
                co = np.empty(3 * len(ob.data.vertices), np.float32)  # far away origin would swing it
                ob.data.vertices.foreach_get("co", co)
                m = co.reshape(-1, 3).mean(0) * np.array(ob.scale)
            Y = Y + np.array([Quaternion(q) @ Vector(m) for q in Q])
            P = np.pad(Q, ((2, 2), (0, 0)), mode="edge")  # directions from a few points shake more than the body
            Q = W @ ((P[:-4] + 4 * P[1:-3] + 6 * P[2:-2] + 4 * P[3:-1] + P[4:]) / 16)
            Q /= np.linalg.norm(Q, axis=1, keepdims=True)
            for i, f in enumerate(fq):
                redraw(f, frames, Q[:, i])
        D = W @ Y
        if turns:
            D = D - np.array([Quaternion(q) @ Vector(m) for q in Q])
        for i, f in enumerate(fl):
            redraw(f, frames, D[:, i])


def clear_camera(margin=0.15):
    """Take away a standing part of the set (column, post: over 1 m tall, under 2 m wide) while the camera is inside it."""
    bpy.context.view_layer.update()
    for ob in [o for o in sc.objects if o.type == "MESH" and people not in o.users_collection]:
        B = np.array(ob.bound_box)
        lo, hi = B.min(0), B.max(0)
        if (hi - lo)[2] < 1 or max((hi - lo)[:2]) > 2 or any(people.children.get(c.name) for c in ob.users_collection):
            continue
        inv = np.array(ob.matrix_world.inverted())
        for c, (a, n) in slots.items():
            q = d[f"cam_{c}"][:n, :3, 3] @ inv[:3, :3].T + inv[:3, 3]
            inside = np.flatnonzero(((q > lo - margin) & (q < hi + margin)).all(1))
            for run in np.split(inside, np.flatnonzero(np.diff(inside) > 1) + 1) if len(inside) else []:
                f0, f1 = a + int(run[0]), a + int(run[-1]) + 1
                for attr in ("hide_render", "hide_viewport"):
                    cu = ob.animation_data and ob.animation_data.action and ob.animation_data.action.fcurves.find(attr)
                    was = [bool(cu.evaluate(f)) if cu else False for f in (f0 - 1, f1)]
                    for f, v in ((f0 - 1, was[0]), (f0, True), (f1, was[1])):
                        setattr(ob, attr, v)
                        ob.keyframe_insert(attr, frame=f)
                print("camera inside", ob.name, "cut", c, "frames", run[0], run[-1])


in_step()
clear_camera()
sc.render.engine = "BLENDER_EEVEE_NEXT"
sc.eevee.taa_render_samples = 24
sc.frame_set(1)
sc.camera = cam_obs[min(slots)]
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("saved", out)

if "--movie" in argv:  # every frame of the timeline at half size, as PNG files
    sc.render.resolution_x, sc.render.resolution_y = 640, 2 * round(320 * H / W)
    sc.eevee.taa_render_samples = 12
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = str(Path(argv[argv.index("--movie") + 1]) / "f")
    if "--range" in argv:
        k = argv.index("--range")
        sc.frame_start, sc.frame_end = int(argv[k + 1]), int(argv[k + 2])
    bpy.ops.render.render(animation=True)

if "--stills" in argv:
    args = argv[argv.index("--stills") + 1:]
    sc.render.resolution_x, sc.render.resolution_y = 640, round(640 * H / W)
    sc.render.image_settings.file_format = "PNG"
    for s in args[1:]:
        p = s.split(":")
        c, t = int(p[0]), int(p[1])
        turn, dolly = (float(p[2]) if len(p) > 2 else 0.0), (float(p[3]) if len(p) > 3 else 1.0)
        a, n = slots[c]
        sc.timeline_markers.clear()
        sc.frame_set(a + t)
        cam = cam_obs[c]
        if turn or dolly != 1:
            if f"kp_{c}" in d.files:
                K = d[f"kp_{c}"][int(np.argmin(np.abs(d[f"body_{c}_t"] - t)))]
                o = Vector(((K[9] + K[10]) / 2).tolist())
            else:  # a scene without measured people: the set script says where to look
                o = Vector(getattr(h, "pivot", None) or cam.matrix_world @ Vector((0, 0, -5)))
            M = Matrix.Translation(o) @ Matrix.Rotation(np.radians(turn), 4, "Z") @ Matrix.Translation(-o) @ \
                cam.matrix_world
            M.translation = o + dolly * (M.translation - o)
            cd = cam.data.copy()
            cam = bpy.data.objects.new("novel", cd)
            sc.collection.objects.link(cam)
            cam.matrix_world = M
        sc.camera = cam
        sc.render.filepath = str(Path(args[0]) / (s.replace(":", "_") + ".png"))
        bpy.ops.render.render(write_still=True)
