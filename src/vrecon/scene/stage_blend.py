"""Blender-side builder: measured cameras and bodies (scripts/stage_prep.py) + a set written freely as a bpy script.

    blender -b --factory-startup -P src/vrecon/scene/stage_blend.py -- STAGE.npz SET.py OUT.blend
        [--stills DIR cut:frame[:turn_deg[:dolly]] ...]

SET.py defines build(h): h gives helpers (box, cyl, mat, poly, ...) in the set's own axes; it may use bpy as it likes.
Cuts follow each other on one timeline (markers switch the cameras); a person's body shows only in its own cut.
--stills renders the given film frames; turn_deg orbits the camera about the person, to look from where the film never did.
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]


class Stage(dict):
    files = property(lambda s: list(s))


d = Stage(np.load(argv[0]))
info = json.loads(str(d["info"]))
fit = Path(argv[1]).with_suffix(".fit.json")  # corrections against the film (scripts/stage_fit.py)
fit = json.loads(fit.read_text("utf-8")) if fit.exists() else {"fields": [], "cuts": {}}
spec = importlib.util.spec_from_file_location("set_fit", Path(__file__).parents[1] / "analysis/set_fit.py")
set_fit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(set_fit)
for c_, steps in fit["cuts"].items():  # a whole cut (camera and people) moves in the common world, slowly changing
    own = re.compile(rf"(?:body|kp|hair|face|jacket|skirt|wear)_({c_}(?:p\d+)?)(?:_[a-z0-9]+)?(_v)?$")
    low = {k_[5:-2]: np.percentile(d[k_][:, :, 2], 0.3, axis=1) for k_ in d if re.match(rf"body_{c_}(p\d+)?_v$", k_)}
    for step in steps:
        n_ = len(d[f"cam_{c_}"])
        d[f"cam_{c_}"] = set_fit.carry(np.arange(n_), step) @ d[f"cam_{c_}"]
        for k_ in list(d):
            m_ = own.match(k_)
            if m_ and d[k_].ndim == 3 and d[k_].shape[-1] == 3:
                E_ = set_fit.carry(d[f"body_{m_[1]}_t"], step)
            elif re.match(rf"pts_{c_}$|extra{c_}_[^_]+_v$", k_):
                E_ = set_fit.carry(np.array([0]), step)
            else:
                continue
            d[k_] = (d[k_] @ E_[:, :3, :3].transpose(0, 2, 1) + E_[:, None, :3, 3]).reshape(d[k_].shape).astype(d[k_].dtype)
    for pid_, was in low.items():  # who stood on the floor still does: a little nearer or farther, the rest straight up
        if np.median(np.abs(was)) > 0.12:
            continue
        ts_ = d[f"body_{pid_}_t"]
        eye_ = d[f"cam_{c_}"][np.clip(ts_.astype(int), 0, len(d[f"cam_{c_}"]) - 1), :3, 3][:, None]
        now = np.percentile(d[f"body_{pid_}_v"][:, :, 2], 0.3, axis=1)
        s_ = np.clip(np.median((eye_[:, 0, 2] - was) / np.maximum(eye_[:, 0, 2] - now, 0.1)), 0.9, 1.1)
        rise = np.median(was - (eye_[:, 0, 2] + s_ * (now - eye_[:, 0, 2])))
        most_ = 0.008 * np.linalg.norm(d[f"kp_{pid_}"][:, 9] - eye_[:, 0], axis=1)  # about 10 px: the place in the film counts more
        rise = np.clip(rise, -most_, most_)
        for k_ in list(d):
            m_ = own.match(k_)
            if m_ and m_[1] == pid_ and d[k_].ndim == 3 and d[k_].shape[-1] == 3:
                q_ = eye_ + s_ * (d[k_] - eye_)
                q_[:, :, 2] += rise[:, None]
                d[k_] = q_.astype(d[k_].dtype)
        print("on the floor again:", pid_, "size", round(float(s_), 2), "up", round(float(rise[0]), 2))
out = argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
W, H = info.get("size", [1280, 534])
sc.render.resolution_x, sc.render.resolution_y = W, H
fps = info.get("fps", 24.0)
sc.render.fps = max(1, round(fps))
sc.render.fps_base = sc.render.fps / fps


def beside(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


materials = beside("materials")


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

    def section(self, name):
        """Everything built from here on goes into this folder of the set: Build, Furniture, Decorations, Lighting, Outside."""
        top = bpy.data.collections["Set"]
        self.col = top.children.get(name) or collection(name, top)

    def soft_edges(self, most=0.012):
        """Round every hard edge a little: plain shapes catch the light and stop looking like cardboard."""
        for ob in bpy.data.collections["Set"].all_objects:
            if ob.type != "MESH" or ob.get("hard") or len(ob.data.polygons) > 1500 or any(m.type == "BEVEL" for m in ob.modifiers):
                continue
            m = ob.modifiers.new("soft edges", "BEVEL")
            m.width, m.segments, m.limit_method, m.angle_limit = min(most, 0.12 * max(min(ob.dimensions), 0.02)), 2, "ANGLE", 0.7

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
        if alpha < 1:
            m.surface_render_method = "BLENDED"  # clear, without grain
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

    def stuff(self, name, kind, rgb):
        """A material by kind (scene/materials.py: wood, fabric, plaster, metal, ...) in any colour."""
        return materials.stuff(self, name, kind, rgb)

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
        hands, way = K[:, mid] * .6 + K[:, wrist] * .4, K[:, wrist] - K[:, elbow]
        if isinstance(aim, str):
            way = np.array([d[f"kp_{aim}"][int(np.argmin(np.abs(d[f"body_{aim}_t"] - t)))][0] for t in ts]) - hands
        elif aim is not None:
            way = np.asarray(aim) - hands
        way = way / np.linalg.norm(way, axis=1, keepdims=True)
        near = np.exp(-0.5 * ((ts[:, None] - ts[None]) / 3.0) ** 2)  # a forearm is short: its direction shakes, a held gun does not
        way = near @ way / near.sum(1, keepdims=True)
        for hand, to, t in zip(hands, way, ts):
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


def animated(name, V, F, ts, a, n, col, rgb=None, colour=None, rough=0.7, seen=None):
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
    s, e = seen[:2] if seen else (0, n)
    gone = seen[2] if seen and len(seen) > 2 else []
    s, e = s if s > 5 else 0, e + 1 if e < n - 6 else n  # the film does not show this person before and after
    keys = [(0, True), (a + s, False)] + [(a + e, True)]
    gaps = [k for g0, g1 in gone for k in ((a + g0, True), (a + g1 + 1, False))]
    for attr in ("hide_render", "hide_viewport"):
        for fr, v in sorted(keys + (gaps if attr == "hide_render" else [])):
            setattr(ob, attr, v)
            ob.keyframe_insert(attr, frame=fr)
    if gone:  # hidden in the film's view only while the film loses them (MAVE's people_as_video): they are still there,
        ob["film_gaps"] = [[a + g0, a + g1] for g0, g1 in gone]  # so a moved camera shows them (stage_control.py)
    return ob


def stripes(ob, up, rgb, every, share):
    """Level stripes on a garment; up: height on it in metres, per vertex."""
    at = ob.data.attributes.new("up", "FLOAT", "POINT")
    at.data.foreach_set("value", np.asarray(up, np.float32))
    nt = ob.data.materials[0].node_tree
    b, a = nt.nodes["Principled BSDF"], nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "up"
    m = [nt.nodes.new("ShaderNodeMath") for _ in range(3)]
    for n, op, v in zip(m, ("MULTIPLY", "FRACT", "LESS_THAN"), (1 / every, 0, share)):
        n.operation, n.inputs[1].default_value = op, v
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    nt.links.new(a.outputs["Fac"], m[0].inputs[0])
    nt.links.new(m[0].outputs[0], m[1].inputs[0])
    nt.links.new(m[1].outputs[0], m[2].inputs[0])
    nt.links.new(m[2].outputs[0], mx.inputs["Factor"])
    mx.inputs[6].default_value, mx.inputs[7].default_value = b.inputs["Base Color"].default_value, (*rgb, 1)
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])


def under(o, hidden, name):
    vg = o.vertex_groups.new(name="under clothes")
    vg.add(np.flatnonzero(hidden).tolist(), 1.0, "REPLACE")
    m = o.modifiers.new(name, "MASK")
    m.vertex_group, m.invert_vertex_group = vg.name, True


def wear(name, pid, ts, a, n, col, seen, w):
    """Everything this person wears, each thing an object of its own."""
    for k in sorted(d):
        m_ = re.match(rf"wear_{re.escape(pid)}_([a-z0-9]+)_v$", k)
        if m_:
            g = k[:-2]
            o = animated(f"{name}_{m_[1]}", d[k], d[g + "_f"], ts, a, n, col, colour=d[g + "_rgb"].tolist(), rough=0.35 if m_[1] == "shoes" else 0.75, seen=seen)
            if g + "_hidden" in d.files:
                under(o, d[g + "_hidden"], "under the jacket (off: whole shirt)")
            if m_[1] != "shoes" and 100 < len(d[g + "_f"]) < 2000:
                sm = o.modifiers.new("smooth", "SUBSURF")  # few, level rows; rounded when shown
                sm.levels = sm.render_levels = 1
            if m_[1] in ("top", "sleeves") and w.get("stripes"):
                stripes(o, d[g + "_up"], *w["stripes"])
            if m_[1] != "shoes":
                materials.cloth(o, d[k][0], d[f"kp_{pid}"][0] if f"kp_{pid}" in d.files else None)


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
        seen = info["cuts"][str(c)].get("seen", {}).get(pid)
        if seen:  # and the stretches in between where the film loses them (stage_prep: "gone")
            seen = [*seen[:2], info["cuts"][str(c)].get("gone", {}).get(pid, [])]
        kp_, rgb_ = d[f"kp_{pid}"][0], d[f"body_{pid}_col"]
        rgb_ = materials.lips(materials.blood(rgb_, d[f"body_{pid}_v"][0], materials.face_spots(kp_)), d[f"body_{pid}_v"][0], kp_, w.get("lips"))
        bo = animated(f"{who}_{c}_body", d[f"body_{pid}_v"], d[f"body_{pid}_f"], ts, a, n, pc, rgb=rgb_, seen=seen)
        materials.skin(bo, d[f"body_{pid}_v"][0])
        if f"body_{pid}_hidden" in d.files:  # skin under clothes is masked, not cut away: switch the modifier off to undress
            under(bo, d[f"body_{pid}_hidden"], "under clothes (off: bare skin)")
        wear(f"{who}_{c}", pid, ts, a, n, pc, seen, w)
        if f"suit_{pid}" in d.files:
            suit(bo, d[f"suit_{pid}"], w["shirt"], w.get("tie", [0.01] * 3))
        if f"hair_{pid}_v" in d.files:
            ho = animated(f"{who}_{c}_hair", d[f"hair_{pid}_v"], d[f"hair_{pid}_f"], ts, a, n, pc, colour=w.get("hair", [0.015, 0.01, 0.008]), rough=0.7, seen=seen)
            materials.hair(ho, d[f"hair_{pid}_v"][0])
        if f"face_{pid}_v" in d.files:
            animated(f"{who}_{c}_face", d[f"face_{pid}_v"], d[f"face_{pid}_f"], ts, a, n, pc, rgb=d[f"face_{pid}_col"], rough=0.3, seen=seen)
        for g in ("jacket", "skirt"):
            if f"{g}_{pid}_v" in d.files:
                o = animated(f"{who}_{c}_{g}", d[f"{g}_{pid}_v"], d[f"{g}_{pid}_f"], ts, a, n, pc,
                             colour=w.get("coat_colour", [0.01] * 3), rough=0.55, seen=seen)
                m = o.modifiers.new("thick", "SOLIDIFY")
                m.thickness = 0.008
                V_ = d[f"{g}_{pid}_v"]
                if g == "skirt" and w.get("skirt"):
                    R_ = V_[0].reshape(-1, 48, 3)  # rings of skirt_fit
                    up = -np.repeat(np.r_[0, np.cumsum(np.linalg.norm(np.diff(R_.mean(1), axis=0), axis=1))], 48)
                    if w.get("stripes"):
                        stripes(o, up, *w["stripes"])
                    materials.cloth(o, V_[0], d[f"kp_{pid}"][0] if w.get("jacket") else None)
                    if w.get("petticoat"):
                        Q_ = V_.reshape(len(V_), -1, 48, 3)
                        mid = Q_.mean(2, keepdims=True)
                        pv = (mid + 0.93 * (Q_ - mid)).reshape(V_.shape)
                        animated(f"{who}_{c}_petticoat", pv.astype(np.float32), d[f"{g}_{pid}_f"], ts, a, n, pc, colour=w["petticoat"], seen=seen)

for e in info.get("extras", []):
    k, (a, n) = f"extra{e['cut']}_{e['from']}", slots[e["cut"]]
    eo = animated(k, d[k + "_v"], d[k + "_f"], [0], a, n, people, rgb=d[k + "_col"])
    src = str(e["from"])
    wear(k, k, [0], a, n, people, None, info["people"][info["cuts"][src.split("p")[0]]["bodies"][src]])
    if k + "_suit" in d.files:
        src = str(e["from"])
        w = info["people"][info["cuts"][src.split("p")[0]]["bodies"][src]]
        suit(eo, d[k + "_suit"], w["shirt"], w.get("tie", [0.01] * 3))

props = beside("set_props")
spec = importlib.util.spec_from_file_location("set_script", argv[1])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
h = Help()
h.slots, h.sc, h.cams, h.props, h.materials = slots, sc, cam_obs, props, materials
mod.build(h)
sc["left_out"] = json.dumps(getattr(mod, "LEFT_OUT", {}))  # what the set leaves out on purpose, and why (stage_check)


def set_boxes():
    """Every mesh of the set as a box in the set's own axes (the plan's): {"name", "min", "max"}."""
    bpy.context.view_layer.update()
    inv = np.array(bpy.data.objects["SetRoot"].matrix_world.inverted())
    out = []
    for o in bpy.data.collections["Set"].all_objects:
        if o.type != "MESH" or o.hide_render:
            continue
        q = np.array([list(o.matrix_world @ Vector(c)) for c in o.bound_box]) @ inv[:3, :3].T + inv[:3, 3]
        out.append({"name": o.name, "min": q.min(0).tolist(), "max": q.max(0).tolist()})
    return out


def complete_set():
    """What the code adds after the set script (MAVE's complete.auto, analysis/complete.py): measured wall stretches with
    nothing standing on them, corners left open, measured ceilings with nothing there; each tested against the film
    (a wall the film sees through keeps only the 1 m pieces it does not). Skipped for whatever the set's LEFT_OUT
    names ("wall x=3.20", "ceiling z=2.70", or a plan wall id). Plain plaster, in the set's folder "Completed"."""
    pf, vf = Path(argv[0]).with_name("plan.json"), Path(argv[0]).with_name("views.npz")
    if not pf.exists() or not vf.exists() or "--no-complete" in argv:
        return
    spec_ = importlib.util.spec_from_file_location("complete", Path(__file__).parents[1] / "analysis" / "complete.py")
    cm = importlib.util.module_from_spec(spec_)
    spec_.loader.exec_module(cm)
    plan_ = json.loads(pf.read_text("utf-8"))
    left = json.loads(sc["left_out"])
    walls_ = [w for w in plan_.get("walls", []) if w.get("id") not in left and cm.key("wall", w) not in left]
    ceil_ = [c for c in plan_.get("ceilings", []) if cm.key("ceiling", c) not in left]
    V = np.load(vf)
    views = [(V["eye"][n].astype(float), V[f"p{n}"].astype(float)) for n in range(len(V["eye"]))]
    kept, dropped = cm.checked(cm.proposals(walls_, ceil_, set_boxes(), V["eye"]), views)
    if not kept and not dropped:
        return
    h.section("Completed")
    plaster = h.mat("completed_plaster", (0.55, 0.52, 0.48), rough=0.85)
    for i, k in enumerate(kept):
        h.box(f"auto_{k['kind']}_{i:02d}", (*k["min"], *k["max"]), plaster)
        print(f"COMPLETED {k['for']} | auto_{k['kind']}_{i:02d} | {k['why']}")
    for k in dropped:
        print(f"COMPLETED dropped {k['for']} | {k['why']} | the film sees through it ({k['front_share']:.0%})")


complete_set()


def box_mesh(name, lo, hi):
    me = bpy.data.meshes.new(name)
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    V = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    me.from_pydata(V, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    return me


def wheel_mesh(name, r, w, k=16):
    me = bpy.data.meshes.new(name)
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    V = [(r * np.cos(t), y, r * np.sin(t)) for y in (-w / 2, w / 2) for t in a]
    F = [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)] + [tuple(range(k))[::-1], tuple(range(k, 2 * k))]
    me.from_pydata(V, [], F)
    return me


def vehicles():
    """Vehicles of scripts/stage_vehicles.py (vehicles.json beside stage.npz) as cars (as MAVE builds them): body, cabin,
    four wheels, in the film's colour, heading along +x. A driving one follows its way and is shown only on the frames
    of its cut that show it; a parked one stands where it was measured, as part of the place (the set script does not
    build it again)."""
    f = Path(argv[0]).with_name("vehicles.json")
    if not f.exists():
        return
    vs = [v for v in json.loads(f.read_text("utf-8"))["vehicles"] if v["cut"] in slots]
    if not vs:
        return
    col = collection("Vehicles")
    for v in vs:
        w, l, ht = v["size"]
        lin = [c ** 2.2 for c in v["rgb"]]
        paint = h.mat(f"{v['id']}_paint", lin, rough=0.35, spec=0.6)
        glass, tyre = h.mat("vehicle_glass", (0.02, 0.025, 0.03), rough=0.1, spec=0.8), h.mat("vehicle_tyre", (0.015,) * 3, rough=0.9)
        r = min(0.36, 0.22 * ht)
        root = bpy.data.objects.new(v["id"], None)
        col.objects.link(root)
        parts = [(box_mesh(v["id"] + "_body", (-l / 2, -w / 2, 0.6 * r), (l / 2, w / 2, 0.55 * ht)), paint),
                 (box_mesh(v["id"] + "_cabin", (-0.3 * l, -0.45 * w, 0.55 * ht), (0.2 * l, 0.45 * w, ht)), glass)]
        for i, (x, y) in enumerate(((0.32 * l, 0.42 * w), (0.32 * l, -0.42 * w), (-0.32 * l, 0.42 * w), (-0.32 * l, -0.42 * w))):
            me = wheel_mesh(f"{v['id']}_wheel{i}", r, 0.22)
            ob = bpy.data.objects.new(me.name, me)
            ob.location = (x, y, r)
            parts.append((ob, tyre))
        for p, m in parts:
            ob = p if isinstance(p, bpy.types.Object) else bpy.data.objects.new(p.name, p)
            ob.data.materials.append(m)
            col.objects.link(ob)
            ob.parent = root
        a, n = slots[v["cut"]]
        if not v["moving"]:
            _, x, y, z, yaw = v["path"][0]
            root.location, root.rotation_euler = (x, y, z), (0, 0, yaw)
            print("vehicle", v["id"], "parked, size", v["size"])
            continue
        for fr, x, y, z, yaw in v["path"]:
            root.location, root.rotation_euler = (x, y, z), (0, 0, yaw)
            root.keyframe_insert("location", frame=a + fr)
            root.keyframe_insert("rotation_euler", frame=a + fr)
        s0, s1 = v["seen"]
        for fr, s in ((1, 0.0), (a + s0, 1.0), (a + s1 + 1, 0.0)):
            root.scale = (s, s, s)
            root.keyframe_insert("scale", frame=fr)
        act = root.animation_data.action
        try:  # Blender 5: curves live in the slot's channel bag
            from bpy_extras.anim_utils import action_get_channelbag_for_slot
            curves = action_get_channelbag_for_slot(act, root.animation_data.action_slot).fcurves
        except (ImportError, AttributeError):
            curves = act.fcurves
        for fc in curves:
            if fc.data_path == "scale":  # shown or not, no fading in between
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"
        print("vehicle", v["id"], "driving, size", v["size"], "frames", a + s0, a + s1)


vehicles()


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


def fit_set():
    """Mark what stands still in the set and apply the corrections to it."""
    bpy.context.view_layer.update()
    body = set(people.all_objects)

    def moves(ob):
        while ob:
            act = ob.animation_data and ob.animation_data.action
            if act and any(not fc.data_path.startswith("hide_") for fc in act.fcurves) or ob.constraints or ob.parent_type != "OBJECT":
                return True
            ob = ob.parent
        return False

    todo = [o for o in sc.objects if o.type in ("MESH", "CURVE", "FONT", "LIGHT") and o not in body and not o.get("sudden")
            and not moves(o) and not (o.type == "MESH" and o.data.shape_keys) and not o.particle_systems]
    for o in todo:
        o["still"] = True
    if not fit["fields"]:
        return
    def moved(P):
        for fi in fit["fields"]:
            P = np.concatenate([set_fit.move(P[i:i + 20000], fi) for i in range(0, len(P), 20000)])
        return P

    reach = np.concatenate([fi["reach"] for fi in fit["fields"]])
    spots = np.concatenate([fi["at"] for fi in fit["fields"]])
    solid = [o for o in todo if o.type != "LIGHT" and o.visible_get()]
    bpy.ops.object.select_all(action="DESELECT")  # modifiers, curves and letters become plain meshes
    for o in solid:
        o.select_set(True)
    if solid:
        bpy.context.view_layer.objects.active = solid[0]
        bpy.ops.object.make_single_user(object=False, obdata=True)
        bpy.ops.object.convert(target="MESH")
    count = 0
    for o in todo:
        M = np.array(o.matrix_world)
        if o.type == "LIGHT":
            o.matrix_world = Matrix.Translation((moved(M[None, :3, 3])[0] - M[:3, 3]).tolist()) @ o.matrix_world
            continue
        if o.type != "MESH" or not len(o.data.vertices):
            continue
        bm = bmesh.new()
        bm.from_mesh(o.data)
        for _ in range(7):  # long edges get points in between, so that a big wall bends like the sign on it
            P = np.array([v.co for v in bm.verts]) @ M[:3, :3].T + M[:3, 3]
            bm.verts.index_update()
            E = np.array([[v.index for v in e.verts] for e in bm.edges]).reshape(-1, 2)
            if not len(E) or len(E) > 60000:
                break
            far, mid = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1), (P[E[:, 0]] + P[E[:, 1]]) / 2
            near = np.full(len(E), np.inf)
            for i in range(0, len(E), 5000):  # the finest movement this edge takes part in
                gap = np.linalg.norm(mid[i:i + 5000, None] - spots[None], axis=2) - far[i:i + 5000, None] / 2
                near[i:i + 5000] = np.where(gap < 2 * reach, reach, np.inf).min(1)
            long = np.flatnonzero((far > 0.7 * near) & (far > 0.15))
            if not len(long):
                break
            edges = list(bm.edges)
            long = [edges[i] for i in long]
            big = {f for e in long for f in e.link_faces if len(f.verts) > 3}
            if big:
                bmesh.ops.triangulate(bm, faces=list(big))
            bmesh.ops.subdivide_edges(bm, edges=[e for e in long if e.is_valid], cuts=1)
        P = np.array([v.co for v in bm.verts]) @ M[:3, :3].T + M[:3, 3]
        P = (moved(P) - M[:3, 3]) @ np.linalg.inv(M[:3, :3]).T
        for v, p in zip(bm.verts, P):
            v.co = p
        bm.to_mesh(o.data)
        bm.free()
        count += 1
    print("set parts", len(todo), "fitted", count)
    meet_feet([o for o in todo if o.type == "MESH" and len(o.data.vertices)])


def meet_feet(parts, reach=0.6):
    """People stay where the film has them; the floor under them is raised or lowered softly to their soles."""
    soles = [V[np.arange(len(V)), V[:, :, 2].argmin(1)] for k, V in d.items() if re.match(r"body_.+_v$", k)]
    if not soles:
        return
    soles = np.concatenate(soles).astype(float)
    V, F, n, own = [], [], 0, []
    for o in parts:
        M = np.array(o.matrix_world)
        P = np.empty(3 * len(o.data.vertices))
        o.data.vertices.foreach_get("co", P)
        P = P.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        own.append((o, M, P))
        if ((soles > P.min(0) - 1) & (soles < P.max(0) + 1)).all(1).any():
            V.extend(P.tolist())
            F.extend([[i + n for i in f.vertices] for f in o.data.polygons])
            n += len(P)
    if not F:
        return
    tree, at, gap = BVHTree.FromPolygons(V, F), [], []
    for q in soles:  # a level surface at most 0.7 m above or below the sole
        h_ = [tree.ray_cast(Vector((q[0], q[1], q[2] + z)), Vector((0, 0, -1)), 0.7 + z) for z in (0.05, 0.35, 0.7)]
        g = [q[2] - x[0].z for x in h_ if x[0] is not None and abs(x[1].z) > 0.8]
        if g:
            at.append(q)
            gap.append(min(g, key=abs))
    if not at:
        return
    at, gap = np.array(at), np.array(gap)
    D = np.exp(-0.5 * ((at[:, None] - at[None]) ** 2).sum(2) / reach**2)
    gap = np.array([np.median(gap[w > 0.6]) for w in D])  # one lifted foot says nothing
    for o, M, P in own:
        if not ((at > P.min(0) - 2 * reach) & (at < P.max(0) + 2 * reach)).all(1).any():
            continue
        dz = np.zeros(len(P))
        for i in range(0, len(P), 4000):
            w = np.exp(-0.5 * ((P[i:i + 4000, None] - at[None]) ** 2).sum(2) / reach**2)
            dz[i:i + 4000] = (w @ gap) / np.maximum(w.sum(1), 1e-9) * np.minimum(1.5 * w.max(1), 1)
        P = P + np.c_[0 * dz, 0 * dz, dz]
        o.data.vertices.foreach_set("co", ((P - M[:3, 3]) @ np.linalg.inv(M[:3, :3]).T).ravel())
        o.data.update()
    print("floor to the soles:", len(at), "spots, gaps", np.percentile(gap, [5, 50, 95]).round(2))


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


def tone():
    """Colours and lamps corrected against the film (scripts/stage_tone.py)."""
    f = Path(argv[1]).with_suffix(".tone.json")
    if not f.exists():
        return
    t = json.loads(f.read_text("utf-8"))
    sc.view_settings.gamma = 1 / t.get("contrast", 1.0)  # the film stock's contrast
    for m in bpy.data.materials:
        k = t["materials"].get(materials.key(m.name))
        b = k and m.node_tree and m.node_tree.nodes.get("Principled BSDF")
        if b:
            i = b.inputs["Base Color"]
            if i.is_linked:
                m.node_tree.links.new(materials.mixed(m.node_tree, 1.0, i.links[0].from_socket, k, "MULTIPLY"), i)
            else:
                i.default_value = (*[min(0.9, x * y) for x, y in zip(i.default_value, k)], 1)
    for o in sc.objects:
        k = o.type == "LIGHT" and t["lights"].get(materials.key(o.name))
        if k:
            e = max(max(x * y for x, y in zip(o.data.color, k)), 1e-6)
            o.data.color, o.data.energy = [x * y / e for x, y in zip(o.data.color, k)], o.data.energy * e
    w = sc.world and sc.world.node_tree.nodes.get("Background")
    if w and "world" in t["lights"]:
        w.inputs[0].default_value = (*[x * y for x, y in zip(w.inputs[0].default_value, t["lights"]["world"])], 1)


in_step()
fit_set()
clear_camera()
tone()
above = bpy.data.collections.new("NotLitByAreaLamps")  # a lamp right under the ceiling would burn a patch into it
for o in bpy.data.objects:
    if o.type == "MESH" and (o.name.startswith(("ceiling", "cornice")) or o.active_material and o.active_material.name == "mirror_glass"):  # nor show in a mirror
        above.objects.link(o)
for e in above.collection_objects:
    e.light_linking.link_state = "EXCLUDE"
for o in bpy.data.objects:
    if o.type == "LIGHT" and o.data.type == "AREA" and len(above.objects):
        o.light_linking.receiver_collection = above
        if o.get("only"):
            c = bpy.data.collections.new(o.name + "_lights")
            for q in bpy.data.objects:
                if q.type == "MESH" and q.name.startswith(tuple(o["only"])):
                    c.objects.link(q)
            o.light_linking.receiver_collection = c
sc.render.engine = "BLENDER_EEVEE_NEXT"
sc.eevee.taa_render_samples = 40
sc.eevee.use_shadows = sc.eevee.use_raytracing = sc.eevee.use_fast_gi = True  # light bounces off walls and floor
sc.eevee.shadow_ray_count = 2
sc.eevee.shadow_pool_size = "1024"
sc.eevee.light_threshold = 0.001  # many weak lamps: each of them reaches the walls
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
