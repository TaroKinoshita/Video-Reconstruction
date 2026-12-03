"""Muay Thai gym. Set axes: u along the back wall (right), v towards it, z up; ring and people share a scale about the camera."""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "src"))
from vrecon.analysis import garment as G  # noqa: E402

YAW = -26.87
EYE = Vector((.2, -.12, 1.94))
RING = .82   # the ring and the two men are this much smaller than the first estimate
GZ = -1.13   # gym floor
WV = 9.24    # back wall
EU, EV = .23, -.02  # the camera in set axes


def far(u, z, v):
    """A point seen on the back wall plane, moved to depth v."""
    k = (v - EV) / (WV - EV)
    return EU + (u - EU) * k, 1.94 + (z - 1.94) * k


def text(h, s, font, size, M, mat, shear=0.0, extrude=.004, align="CENTER", line=.8):
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body, cu.size, cu.shear, cu.extrude, cu.space_line = s, size, shear, extrude, line
    cu.align_x, cu.align_y = align, "CENTER"
    cu.font = bpy.data.fonts.load("C:/Windows/Fonts/" + font, check_existing=True)
    cu.materials.append(mat)
    ob = bpy.data.objects.new("txt_" + font, cu)
    h.col.objects.link(ob)
    ob.parent, ob.matrix_local = h.root, M
    return ob


def onwall(u, z, v=WV - .03):
    return Matrix.Translation((u, v, z)) @ Matrix.Rotation(np.pi / 2, 4, "X")


def shape_anim(name, Vs, F, ts, a, col, mat, rgb=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(Vs[0].tolist(), [], np.asarray(F).tolist())
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    if rgb is not None:
        at = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
        at.data.foreach_set("color", np.c_[rgb, np.ones(len(rgb))].astype(np.float32).ravel())
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    ob.shape_key_add(name="Basis", from_mix=False)
    for j, t in enumerate(ts):
        k = ob.shape_key_add(name=f"f{int(t):04d}", from_mix=False)
        k.data.foreach_set("co", np.asarray(Vs[j], np.float32).ravel())
        for tt, val in ((ts[j - 1] if j else None, 0.), (t, 1.), (ts[j + 1] if j < len(ts) - 1 else None, 0.)):
            if tt is not None:
                k.value = val
                k.keyframe_insert("value", frame=a + int(tt))
    for fc in me.shape_keys.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    return ob


def vcol_mat(h, name, rough, spec=.3, bump=0., scale=20., sheen=0.):
    m = h.mat(name, (1, 1, 1), rough, spec=spec)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "col"
    nt.links.new(vc.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Sheen Weight"].default_value = sheen
    if bump:
        add_bump(m, bump, scale)
    return m


def printed(h, name, base, rules):
    """Satin whose pattern comes from the 'col' attribute: rules = (colour, [(channel, '<' or '>', value - .5), ..]), later on top."""
    m = h.mat(name, base, .36, spec=.45)
    nt = m.node_tree
    vc, sp = nt.nodes.new("ShaderNodeVertexColor"), nt.nodes.new("ShaderNodeSeparateXYZ")
    vc.layer_name = "col"
    nt.links.new(vc.outputs["Color"], sp.inputs[0])
    col = None
    for rgb, tests in rules:
        on = None
        for ch, op, x in tests:
            n = nt.nodes.new("ShaderNodeMath")
            n.operation = "GREATER_THAN" if op == ">" else "LESS_THAN"
            nt.links.new(sp.outputs[ch], n.inputs[0])
            n.inputs[1].default_value = x + .5
            if on:
                a = nt.nodes.new("ShaderNodeMath")
                a.operation = "MULTIPLY"
                nt.links.new(on, a.inputs[0])
                nt.links.new(n.outputs[0], a.inputs[1])
                n = a
            on = n.outputs[0]
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.inputs[6].default_value, mx.inputs[7].default_value = (*base, 1), (*rgb, 1)
        nt.links.new(on, mx.inputs["Factor"])
        if col:
            nt.links.new(col, mx.inputs[6])
        col = mx.outputs[2]
    nt.links.new(col, nt.nodes["Principled BSDF"].inputs["Base Color"])
    add_bump(m, .8, 16, (1, 1, .35))
    return m


def add_bump(m, strength, scale, stretch=(1, 1, 1)):
    nt = m.node_tree
    tc, mp, no, bu = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeBump"))
    mp.inputs["Scale"].default_value = stretch
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = scale, 4
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = strength, .02
    nt.links.new(tc.outputs["Object"], mp.inputs[0])
    nt.links.new(mp.outputs[0], no.inputs["Vector"])
    nt.links.new(no.outputs["Fac"], bu.inputs["Height"])
    nt.links.new(bu.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])


# ------------------------------------------------------------------ people
def labels(d, pids):
    """Body part per vertex: the vote of many poses (one pose mistakes a hand at the waist for the waist)."""
    names = list(G.BONES)
    votes = np.zeros((len(d["body_0_v"][0]), len(names)))
    for p in pids:
        K = d[f"kp_{p}"].astype(float)
        for i in [G.label_pose(K)] * 3 + list(range(0, len(K), 6)):
            lab = G.part_labels(d[f"body_{p}_v"][i].astype(float), K[i])
            for q, n in enumerate(names):
                votes[lab == n, q] += 1
    return np.array(names, object)[votes.argmax(1)]


def upright(K):
    """The sample standing straightest."""
    def ok(k):
        return min(G.unit(k[a] - k[b])[2] for a, b in ((9, 11), (10, 12), (69, 9), (69, 10)))
    return int(np.argmax([ok(k) for k in K]))


def axes(K):
    pel = G.pt(K, "pelvis")
    up, left = G.unit(K[69] - pel), G.unit(K[9] - K[10])
    left = G.unit(left - (left @ up) * up)
    return pel, up, left, np.cross(left, up)  # the last one: the front


def along(V, a, b):
    return (V - a) @ (b - a) / ((b - a) @ (b - a))


def pose(h, pid):
    K = h.d[f"kp_{pid}"].astype(float)
    return h.d[f"body_{pid}_v"].astype(float), K, h.d[f"body_{pid}_f"], upright(K)


def head_frame(K):
    ears = (K[3] + K[4]) / 2
    fwd, up = G.unit(K[0] - ears), G.unit(ears - K[69])
    up = G.unit(up - (up @ fwd) * fwd)
    return ears, fwd, up, np.cross(up, fwd)


def paint_body(h, pid, who, lab, skin, top=None, tights=None, hide_hands=False, shorts=None):
    V, K, F, i = pose(h, pid)
    v, k = V[i], K[i]
    c = np.tile(np.array(skin, float), (len(v), 1))
    bare = np.ones(len(v))
    if top is not None:
        c[shirt_field(v, k, lab) > .01] = top
    if tights is not None:
        for sd, kn, an in (("l", 11, 13), ("r", 12, 14)):
            on = np.isin(lab, [sd + "thigh", sd + "shin"]) & (along(v, k[kn], k[an]) < .95)
            c[on], bare[on] = tights, .6
        c[lab == "hips"] = tights
    if shorts is not None:
        for sd, hp, kn in (("l", 9, 11), ("r", 10, 12)):
            c[(lab == sd + "thigh") & (along(v, k[hp], k[kn]) < .5)] = shorts
        hips = (v - G.pt(k, "pelvis")) @ axes(k)[1]
        c[(lab == "hips") & (hips < .03)] = shorts
    ears, fwd, up, sd = head_frame(k)
    head = lab == "head"
    r = v - ears
    hair_ = head & ((r @ up > 0.085) | ((r @ up > 0.055) & (r @ fwd < 0.085)) | ((r @ fwd < 0.012) & (r @ up > -0.045)))
    c[hair_] = (.008, .007, .007)
    for e in (1, 2):
        q = v - k[e]
        x, y = q @ sd, q @ up
        on = head & (r @ fwd > .04)
        c[on & ((x / .016) ** 2 + (y / .0065) ** 2 < 1)] = (.02, .012, .01)
        c[on & (np.abs(y - .021 + 6 * x * x) < .0045) & (np.abs(x) < .024)] = (.02, .014, .012)
    q = v - k[0]
    c[head & (r @ fwd > .05) & (((q @ sd) / .024) ** 2 + ((q @ up + .037) / .0075) ** 2 < 1)] = np.array(skin) * (.78, .48, .48)
    if top is None:
        pel, up_, left, front = axes(k)
        r = v - pel
        hh, x, y = r @ up_ / np.linalg.norm(k[69] - pel), r @ left, r @ front
        body, ft = np.isin(lab, ["torso"]), y > .0
        g = np.zeros(len(v))
        g += .30 * np.exp(-(x / .012) ** 2) * ((hh > .1) & (hh < .85)) * ~ft  # spine
        g += .16 * np.exp(-(x / .010) ** 2) * ((hh > .15) & (hh < .8)) * ft
        g += .20 * np.exp(-((hh - .60 - .5 * np.maximum(np.abs(x) - .10, 0)) / .022) ** 2) * ft * (np.abs(x) > .02)  # under the chest
        g += .14 * np.exp(-((np.abs(x) - .085 - .05 * (hh - .5)) / .016) ** 2) * ~ft * ((hh > .45) & (hh < .8))  # shoulder blades
        g += .12 * np.exp(-((np.abs(x) - .07) / .012) ** 2) * ft * ((hh > .12) & (hh < .5))
        c[body] *= (1 - .8 * g[:, None] * np.array([.8, 1., 1.]))[body]
        for q in (-1, 1):
            c[body & ft & ((x - q * .098) ** 2 + ((hh - .665) * .45) ** 2 < .0125 ** 2)] = (.22, .09, .07)
    ob = bpy.data.objects[f"{who}_0_body"]
    ob.data.color_attributes["col"].data.foreach_set("color", np.c_[c, np.ones(len(c))].astype(np.float32).ravel())
    b = ob.data.materials[0].node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = .5, .25 if top is None else .12
    # the measured body carries room for clothes everywhere: bare skin sits closer
    dressed = ~np.isin(lab, ["head", "lhand", "rhand", "lfoot", "rfoot"])
    room = np.ones(len(v))
    for part, kk in (("thigh", 1.5), ("shin", 2.0), ("fore", 1.2)):
        room[np.isin(lab, ["l" + part, "r" + part])] = kk
    soft = dressed.astype(float)
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    for _ in range(6):
        s = np.bincount(e[:, 0], soft[e[:, 1]], len(v)) / np.maximum(np.bincount(e[:, 0], minlength=len(v)), 1)
        soft = np.where(dressed, np.minimum(soft, s), 0)
    w = ((room / 2 * soft * bare) * 20).round()
    vg = ob.vertex_groups.new(name="bare")
    for q in np.unique(w):
        if q:
            vg.add(np.where(w == q)[0].tolist(), float(q / 20), "REPLACE")
    m = ob.modifiers.new("bare", "DISPLACE")
    m.vertex_group, m.strength, m.mid_level, m.direction = "bare", -.031, 0, "NORMAL"
    if hide_hands:
        vg = ob.vertex_groups.new(name="hands")
        vg.add(np.where(np.isin(lab, ["lhand", "rhand"]))[0].tolist(), 1, "REPLACE")
        m = ob.modifiers.new("hands", "MASK")
        m.vertex_group, m.invert_vertex_group = "hands", True
    return ob


def shirt_field(v, k, lab):
    """Above zero inside a T-shirt."""
    pel, up, left, front = axes(k)
    s = np.where(np.isin(lab, ["torso", "hips", "larm", "rarm"]), .2, -.2)
    for sd, a, b in (("l", 5, 7), ("r", 6, 8)):
        on = np.isin(lab, [sd + "arm", sd + "fore"])
        s[on] = np.clip(.68 - along(v, k[a], k[b]), -.2, .2)[on] * .3
    q = v - (k[69] + .01 * up)
    s = np.minimum(s, np.clip(np.sqrt((q @ left) ** 2 + (q @ front * .9) ** 2 + (.75 * np.minimum(q @ up, 0)) ** 2) - .088, -.2, .2))
    return np.where(lab == "head", -.2, s)


def shell(h, pid, name, s, off, mat, rgb_of):
    """A garment: the part of the body where s > 0, moved out by off(verts, keypoints, normals), painted by rgb_of(ref verts)."""
    V, K, F, i = pose(h, pid)
    I, J, W, f = G.clip_mesh(F, s)
    W = W[:, None]

    def mix(x):
        return (1 - W) * x[I] + W * x[J]
    out = [mix(off(v, k, G.vertex_normals(v, F))) for v, k in zip(V, K)]
    ob = shape_anim(name, out, f, h.d[f"body_{pid}_t"], h.slots[0][0], h.col, mat, rgb_of(mix(V[i]), K[i]))
    m = ob.modifiers.new("thick", "SOLIDIFY")
    m.thickness, m.offset = .004, 0
    return ob, out, f, i


def shorts(h, pid, lab, name, waist, hem, mat, rgb_of, flare=.05, seed=0, tight=False):
    V, K, F, i = pose(h, pid)
    v, k = V[i], K[i]
    pel, up, left, front = axes(k)
    hh, x = (v - pel) @ up, (v - pel) @ left
    L, R = along(v, k[9], k[11]), along(v, k[10], k[12])
    t = np.where(x > 0, L, R)
    on = np.isin(lab, ["lthigh", "lshin"])
    t[on] = L[on]
    on = np.isin(lab, ["rthigh", "rshin"])
    t[on] = R[on]
    leg = np.isin(lab, ["lthigh", "rthigh", "lshin", "rshin"])
    s = np.where(np.isin(lab, ["torso", "hips"]) | leg, .2, -.2)
    s = np.minimum(s, np.where(leg, .4 * (hem - t), waist - hh))
    tt = np.clip(np.where(leg, t, 0), 0, 1) / hem  # flare grows downwards; pleats run down the legs
    q = v - np.where((x > 0)[:, None], k[9], k[10])
    ang = np.arctan2(q @ front, q @ left)
    fold = sum(np.sin(ang * f + p) for f, p in zip((7, 11, 17), np.random.default_rng(seed).uniform(0, 6, 3))) / 3
    inner = np.clip(1 + (np.abs(x) - .09) / .06, .15, 1)
    amount = .012 + inner * tt * (flare + .016 * fold) + .004 * fold * (hh < .08)

    if tight:  # the waistband lies on bare skin
        amount = amount - .021 * np.clip((hh - .03) / .06, 0, 1)

    def off(x, kk, nn):
        y = x + amount[:, None] * nn
        y[:, 2] -= .02 * tt
        return y
    return shell(h, pid, name, s, off, mat, rgb_of)


def decal(h, pid, out, f, i, s, font, size, at, mat, name, shear=0.):
    """A word printed on a garment: projected from the front in the reference pose, carried by its triangles."""
    _, K, _, _ = pose(h, pid)
    pel, up, left, front = axes(K[i])
    cu = bpy.data.curves.new(name, "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y, cu.shear, cu.resolution_u = s, size, "CENTER", "CENTER", shear, 3
    cu.font = bpy.data.fonts.load("C:/Windows/Fonts/" + font, check_existing=True)
    tmp = bpy.data.objects.new(name, cu)
    h.col.objects.link(tmp)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.calc_loop_triangles()
    tri = np.array([t.vertices[:] for t in me.loop_triangles])
    P = np.array([v.co[:] for v in me.vertices])
    bpy.data.objects.remove(tmp)
    X = out[i]
    bvh = BVHTree.FromPolygons(X.tolist(), f.tolist())
    hit, B = np.full(len(P), -1), np.zeros((len(P), 3))
    for j, p in enumerate(P):
        o = pel + (at[0] + p[0]) * left + (at[1] + p[1]) * up + .6 * front
        loc, nn, idx, dist = bvh.ray_cast(Vector(o), Vector(-front))
        if idx is None or dist > .75:
            continue
        hit[j] = idx
        B[j] = np.linalg.lstsq(np.r_[X[f[idx]].T, [[1, 1, 1]]], np.r_[np.array(loc), 1], rcond=None)[0]
    ok = (hit[tri] >= 0).all(1)
    if not ok.any():
        return
    T = f[np.maximum(hit, 0)]
    frames = [(x[T] * B[:, :, None]).sum(1) + .007 * G.vertex_normals(x, f)[T[:, 0]] for x in out]
    shape_anim(name, frames, tri[ok], h.d[f"body_{pid}_t"], h.slots[0][0], h.col, mat)


def key(ob, fr, loc, R, q0):
    q = Matrix(R.tolist()).to_quaternion()
    if q0 is not None and q0.dot(q) < 0:
        q.negate()
    ob.location, ob.rotation_quaternion = loc, q
    ob.keyframe_insert("location", frame=fr)
    ob.keyframe_insert("rotation_quaternion", frame=fr)


def rigid(h, ob, pid, A, frames):
    """Keyframe ob like the points A [N,3], which are frames[j] at sample j."""
    q0, ca = None, A.mean(0)
    ob.rotation_mode = "QUATERNION"
    for t, X in zip(h.d[f"body_{pid}_t"], frames):
        cx = X.mean(0)
        u, _, vt = np.linalg.svd((A - ca).T @ (X - cx))
        R = vt.T @ np.diag([1, 1, np.sign(np.linalg.det(vt.T @ u.T))]) @ u.T
        key(ob, h.slots[0][0] + int(t), cx - R @ ca, R, q0)
        q0 = ob.rotation_quaternion.copy()


def hair(h, pid, lab, length, seed, mat, n=2600, part=0., fringe=.05):
    V, K, F, i = pose(h, pid)
    v, k = V[i], K[i]
    ears, fwd, up, sd = head_frame(k)
    head = lab == "head"
    r = v - ears
    x, y, z = r @ sd, r @ fwd, r @ up
    scalp = head & ((z > .078) | ((z > .05) & (y < .07)) | ((y < .0) & (z > -.05)))
    rng = np.random.default_rng(seed)
    area = np.zeros(len(v))
    ta = np.linalg.norm(np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]]), axis=1)
    for q in range(3):
        np.add.at(area, F[:, q], ta)
    ids = np.where(scalp)[0]
    ids = rng.choice(ids, n, p=area[ids] / area[ids].sum())
    c, crown = np.array([0, .005, .035]), np.array([part, -.045, .17])
    VV, FF = [], []
    for p in np.c_[x, y, z][ids] + rng.normal(size=(n, 3)) * .003:
        o, rad = G.unit(p - c), np.linalg.norm(p - c)
        flow = p - crown
        flow = G.unit(flow - (flow @ o) * o) + rng.normal(size=3) * .14 + np.array([0, 0, -.25])
        ln = (fringe if p[1] > .035 else length) * rng.uniform(.65, 1.25)
        w0, q, lift, base = rng.uniform(.006, .012), p.copy(), rng.uniform(.006, .021), len(VV)
        for s in range(5):
            o = G.unit(q - c)
            side = G.unit(np.cross(o, flow))
            wd = w0 * (1, 1, .85, .55, .08)[s]
            m = c + o * (rad + .004 + lift * (0.3, .8, 1, .95, .75)[s])
            VV += [m - side * wd, m + side * wd + o * .001]
            flow = flow - (flow @ o) * o
            q = m + G.unit(flow) * ln / 4
        FF += [(base + 2 * s, base + 2 * s + 1, base + 2 * s + 3, base + 2 * s + 2) for s in range(4)]
    ob = h.mesh(f"hair_{pid}", np.array(VV) @ np.stack([sd, fwd, up]) + ears, FF, mat)
    ob.parent = None
    ob.data.polygons.foreach_set("use_smooth", np.ones(len(FF), bool))
    hd = np.where(head)[0][::10]
    rigid(h, ob, pid, v[hd], V[:, hd])


def loft(sec, n=20):
    """Rings (y, rx, rz, centre z, roundness) joined along y."""
    V, F = [], []
    for y, rx, rz, cz, p in sec:
        for a in np.linspace(0, 2 * np.pi, n, endpoint=False):
            ca, sa = np.cos(a), np.sin(a)
            V.append((rx * np.sign(ca) * abs(ca) ** p, y, cz + rz * np.sign(sa) * abs(sa) ** p))
    for s in range(len(sec) - 1):
        F += [(s * n + i, s * n + (i + 1) % n, (s + 1) * n + (i + 1) % n, (s + 1) * n + i) for i in range(n)]
    F += [tuple(range(n))[::-1], tuple(range((len(sec) - 1) * n, len(sec) * n))]
    return V, F


def glove_mesh(side, mats):
    """Boxing glove: +y ahead, back of the hand up, wrist at the origin, thumb at side * x."""
    body = [(-.015, .050, .045, 0, 1), (.01, .057, .050, 0, .95), (.045, .068, .058, .002, .85), (.085, .075, .063, .002, .8),
            (.125, .075, .062, -.002, .8), (.155, .067, .055, -.008, .82), (.178, .048, .040, -.014, .9), (.188, .018, .016, -.016, 1)]
    cuff = [(-.115, .052, .047, 0, 1), (-.112, .056, .051, 0, 1), (-.02, .055, .050, 0, 1), (-.012, .052, .047, 0, 1)]
    th = [(-.005, .012, .012, 0, 1), (.01, .024, .025, 0, 1), (.045, .028, .029, 0, 1), (.08, .026, .027, 0, 1), (.105, .016, .017, 0, 1),
          (.112, .005, .005, 0, 1)]
    V, F, M = [], [], []
    for sec, mi in ((body, 0), (cuff, 1), (th, 0)):
        v, f = loft(sec)
        if sec is th:
            v = [(x + side * (.066 + .012 * np.sin(y * 20)), y + .015, z - .022) for x, y, z in v]
        k = len(V)
        V += v
        F += [tuple(i + k for i in q) for q in f]
        M += [mi] * len(f)
    k, ar = len(V), np.linspace(.25 * np.pi, .75 * np.pi, 9)  # label round the cuff, badge on the hand
    V += [(.0565 * np.cos(a), y, .0518 * np.sin(a)) for y in (-.095, -.03) for a in ar]
    F += [(k + i, k + i + 1, k + 10 + i, k + 9 + i) for i in range(8)]
    M += [2] * 8
    k = len(V)
    V += [(.017 * np.cos(a), .085 + .027 * np.sin(a), .0663) for a in np.linspace(0, 2 * np.pi, 17)[:-1]]
    F += [tuple(range(k, k + 16))]
    M += [3]
    me = bpy.data.meshes.new("glove")
    me.from_pydata(V, [], F)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", M)
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.update()
    return me


def gloves(h, pid, mats, size=1.04):
    K = h.d[f"kp_{pid}"].astype(float)
    for nm, el, wr, mid, ix, pk, side in (("r", 8, 41, 32, 28, 40, -1), ("l", 7, 62, 53, 49, 61, 1)):
        ob = bpy.data.objects.new(f"glove_{pid}_{nm}", glove_mesh(side, mats))
        h.col.objects.link(ob)
        ob.rotation_mode, ob.scale, q0, fr = "QUATERNION", (size,) * 3, None, []
        for k in K:
            y = G.unit(.6 * G.unit(k[wr] - k[el]) + .4 * G.unit(k[mid] - k[wr]))
            t = k[ix] - k[pk]
            fr.append((y, G.unit(t - (t @ y) * y) * side))
        for j, (t, k) in enumerate(zip(h.d[f"body_{pid}_t"], K)):
            y, x = np.mean([fr[min(max(j + o, 0), len(fr) - 1)] for o in (-1, 0, 1)], 0)
            y = G.unit(y)
            x = G.unit(x - (x @ y) * y)
            key(ob, h.slots[0][0] + int(t), k[wr] + .005 * y, np.stack([x, y, np.cross(x, y)], 1), q0)
            q0 = ob.rotation_quaternion.copy()


def people(h):
    lab = labels(h.d, ["0", "0p1"])
    paint_body(h, "0", "c0_obs_0", lab, (.62, .385, .30), hide_hands=True, shorts=(.3, .01, .015))
    paint_body(h, "0p1", "c0_obs_1", lab, (.56, .34, .25), top=(.006, .006, .008), tights=(.008, .008, .011), hide_hands=True)
    paint_body(h, "0p2", "c0_obs_2", lab, (.36, .21, .15), shorts=(.02, .02, .03))
    paint_body(h, "0p3", "c0_obs_5", lab, (.36, .21, .15), shorts=(.02, .02, .03))
    kid = bpy.data.objects["c0_obs_5_0_body"]
    h.during(kid, 0, 130, 240)
    for attr in ("hide_render", "hide_viewport"):
        setattr(kid, attr, True)
        kid.keyframe_insert(attr, frame=h.slots[0][0])
    hm = h.mat("hair", (.006, .005, .005), .5, spec=.16)
    hair(h, "0", lab, .065, 1, hm, part=.025, fringe=.042)
    hair(h, "0p1", lab, .05, 2, hm, part=-.02, fringe=.03)
    cotton = vcol_mat(h, "cotton", .85, .2, .5, 9)

    V, K, F, i = pose(h, "0p1")
    bw = np.where(np.isin(lab, ["larm", "rarm"]), .014, .004)[:, None]
    shell(h, "0p1", "tshirt", shirt_field(V[i], K[i], lab), lambda x, k, n: x + bw * n, cotton,
          lambda r, k: np.tile((.007, .007, .009), (len(r), 1)))

    def where(r, k):  # left, front, up from the pelvis (+ .5)
        pel, up, left, front = axes(k)
        q = r - pel
        return np.stack([q @ left, q @ front, q @ up], 1) + .5

    blue, gold = (.005, .052, .22), (.36, .17, .022)
    red = printed(h, "satin_red", (.46, .006, .013), [
        (blue, [(0, ">", .09), (1, "<", .030), (1, ">", -.035)]), (blue, [(0, "<", -.09), (1, "<", .030), (1, ">", -.035)]),
        (blue, [(2, ">", .035)]), ((.5, .5, .55), [(2, ">", .05), (2, "<", .115), (0, ">", -.045), (0, "<", .045), (1, ">", 0)])])
    white = printed(h, "satin_white", (.65, .55, .47), [
        (gold, [(0, ">", .015), (1, ">", -.02)]), ((.02, .02, .02), [(2, ">", .03), (2, "<", .044)]), ((.66, .60, .50), [(2, ">", .044)]),
        (gold, [(2, ">", .044), (0, ">", 0), (1, ">", 0)]), ((.02, .018, .016), [(2, "<", -.205)])])

    _, o1, f1, i1 = shorts(h, "0", lab, "shorts_red", .13, .50, red, where, .038, 1, True)
    _, o2, f2, i2 = shorts(h, "0p1", lab, "shorts_white", .12, .60, white, where, .04, 2)
    decal(h, "0", o1, f1, i1, "มวยไทย", "LeelaUIb.ttf", .12, (0, -.055), h.mat("gold_print", (.62, .45, .12), .4), "word_red")
    decal(h, "0p1", o2, f2, i2, "มวย", "LeelaUIb.ttf", .12, (.07, -.13), h.mat("black_print", (.01, .01, .01), .5), "word_white")

    wh, bk = h.mat("glove_label", (.75, .74, .7), .4), h.mat("glove_black", (.02, .02, .02), .4)
    yl, cy = h.mat("glove_yellow", (.86, .45, .03), .4, spec=.45), h.mat("glove_cyan", (.085, .50, .50), .4, spec=.45)
    add_bump(yl, .25, 30)
    add_bump(cy, .25, 30)
    bd = h.mat("glove_badge", (.62, .50, .34), .5)
    gloves(h, "0", [yl, yl, bk, bd])
    gloves(h, "0p1", [cy, cy, wh, h.mat("glove_badge2", (.45, .66, .66), .5)])


# ------------------------------------------------------------------ ring
def ring(h):
    canvas = h.mat("canvas", (.21, .175, .155), .8, noise=.38, scale=1.8, spec=.15)
    add_bump(canvas, .25, 5)
    h.boxes("ring_floor", [(-2.72, -1.2, -.2, 4.6, 7.66, 0)], canvas)
    h.boxes("ring_edge", [(-2.80, -1.3, -.22, -2.66, 7.74, .012), (-2.8, 7.60, -.22, 4.7, 7.74, .012)],
            h.mat("ring_trim", (.22, .21, .20), .8, noise=.3), bevel=.01)
    h.boxes("ring_seams", [(u - .006, -1.2, 0, u + .006, 7.6, .003) for u in (-1.46, -.13, 1.2, 2.53)] +
            [(-2.66, v, 0, 4.6, v + .008, .003) for v in (2.3, 5.0)], h.mat("seam", (.035, .03, .028), .9))
    h.boxes("ring_side", [(-2.76, -1.2, -1.9, 4.6, 7.68, -.2)], h.mat("ring_skirt", (.02, .035, .09), .7))
    red, navy = h.mat("rope_red", (.27, .012, .022), .5, noise=.15), h.mat("rope_navy", (.012, .035, .075), .45)
    tape, wt = h.mat("rope_tape", (.50, .48, .48), .6), h.mat("print_white", (.75, .73, .73), .6)
    zs, U, B, RT, FR, r = (1.47, 1.155, .81, .44), -2.3, 7.1, 4.1, -1.0, .027

    def line(a, b, n=14, sag=.02):
        return [tuple(np.array(a) * (1 - t) + np.array(b) * t - np.array([0, 0, sag * 4 * t * (1 - t)])) for t in np.linspace(0, 1, n)]
    for k, z in enumerate(zs):
        h.tube("rope", [line((U, FR, z), (U, 3.67 + .03 * k, z), sag=0)], r, red)
        h.tube("rope", [line((U, 3.67 + .03 * k, z), (U, B, z), sag=0)], r, navy)
        h.tube("rope", [line((U, B, z + .02), (RT, B, z + .02), sag=.05)], r * .95, red)
        h.tube("rope", [line((RT, B, z), (RT, FR, z))], r, navy)

        def zb(u):
            return z + .02 - .2 * (u - U) * (RT - u) / (RT - U) ** 2
        tp = [line((U, v, z), (U, v + .17, z), 2, 0) for v in np.arange(-.6 + .07 * k, 6.5, 1.02)]
        tp += [line((u, B, zb(u)), (u + .2, B, zb(u + .2)), 2, 0) for u in np.arange(-1.45 + .06 * k, 3.8, 1.0)]
        h.tube("tape", tp, r * 1.06, tape)
    for (u, v, mat, w) in ((U, 2.48, red, .058), (U, 4.8, navy, .035), (.75, B, red, .05)):  # straps between the ropes
        V, F = [], []
        z = np.linspace(1.49, .40, 23)
        for j, zz in enumerate(z):
            ww = w * (.8 + .5 * np.exp(-(min(abs(zz - q) for q in zs) / .04) ** 2)) * (1.25 if j < 2 else 1)
            dv = .10 * (1.49 - zz) if v == 2.48 else .05 * np.sin(zz * 3)
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                V.append((u + sy * .032, v + sx * ww + dv, zz) if u == U else (u + sx * ww + dv, v + sy * .032, zz))
        for j in range(len(z) - 1):
            F += [(4 * j + i, 4 * j + (i + 1) % 4, 4 * j + 4 + (i + 1) % 4, 4 * j + 4 + i) for i in range(4)]
        h.mesh("spacer", V, F + [(0, 1, 2, 3), tuple(4 * len(z) - 1 - i for i in range(4))], mat)
    side = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # readable from inside the ring
    for z in (1.0, .62):
        text(h, "ปิ่นสินชัย", "LeelaUIb.ttf", .085, Matrix.Translation((U + .05, 2.48 + .10 * (1.49 - z), z)) @ side @
             Matrix.Rotation(-np.pi / 2 + .1, 4, "Z"), wt, extrude=.002)
    pad = h.mat("pad_navy", (.008, .022, .065), .5)
    for (u, v, yaw) in ((U + .02, B - .03, 12), (RT, B, -45), (RT, FR, 45), (U, FR, -45)):
        o = h.boxes("corner_pad", [(-.19, -.09, .33, .19, .09, 1.56)], pad, bevel=.03)
        o.matrix_local = Matrix.Translation((u, v, 0)) @ Matrix.Rotation(np.radians(yaw), 4, "Z")
        h.tube("post", [(u + (.1 if u > 0 else -.12), v + .16, -1.2), (u + (.1 if u > 0 else -.12), v + .16, 1.5)], .05,
               h.mat("post", (.2, .2, .2), .4, .6))
    P = Matrix.Translation((U + .02, B - .03, 0)) @ Matrix.Rotation(np.radians(12), 4, "Z")
    face = Matrix.Rotation(np.pi / 2, 4, "X")
    text(h, "ASAWINHORN", "ariblk.ttf", .046, P @ Matrix.Translation((0, -.095, .86)) @ face, wt, extrude=.002)
    st = [[(-.07, 0), (-.04, .06), (.03, .05), (.07, .12), (.10, .10)], [(-.04, .06), (-.10, .03), (-.12, -.02)],
          [(.03, .05), (.07, .01), (.05, -.05)], [(-.03, .05), (-.06, -.02), (-.02, -.06)], [(0, .06), (0, .14), (.02, .17)],
          [(0, .13), (.08, .16)], [(0, .06), (.03, .0)]]
    h.tube("horse", [[(x, y, 0) for x, y in s] for s in st], .009, wt).matrix_local = P @ Matrix.Translation((0, -.095, 1.02)) @ face


# ------------------------------------------------------------------ gym
def gym(h):
    white = h.mat("wall_white", (.76, .79, .84), .8, noise=.05, scale=.8)
    brown, pink = h.mat("steel_brown", (.085, .045, .04), .55, noise=.2), h.mat("steel_pink", (.20, .12, .11), .6)
    dark, frame = h.mat("steel_dark", (.022, .018, .018), .6), h.mat("frame", (.33, .33, .34), .5)
    black = h.mat("black", (.015, .015, .015), .6)
    h.boxes("gym_floor", [(-24, -6, GZ - .1, 8, 16, GZ)], h.mat("concrete", (.52, .515, .54), .55, noise=.12, scale=.9))
    cell = [[], []]
    for i in range(-4, 4):
        for j in range(-5, 2):
            cell[(i + j) % 2].append((-8.9 + i, 5.2 + j, GZ, -7.9 + i, 6.2 + j, GZ + .015))
    wmat, gmat = h.mat("tile_white", (.68, .66, .69), .6), h.mat("tile_grey", (.19, .185, .195), .6)
    for m in (wmat, gmat):
        add_bump(m, .25, 40, (1, 8, 1))
    h.boxes("tiles_white", cell[0], wmat)
    h.boxes("tiles_grey", cell[1], gmat)
    h.boxes("mat_blue", [(-5.95, 8.65, GZ, -3.0, 11.8, GZ + .025)], h.mat("mat_blue", (.07, .30, .42), .6, noise=.25, scale=2))
    h.boxes("mat_grey", [(-8.85, 9.08, GZ, -6.6, 12.2, GZ + .02)], h.mat("mat_grey", (.27, .26, .28), .7, noise=.1))
    for u in (-2.42, -6.43, -10.1, -13.6, -17.2):
        h.tube("column", [(u, WV + .05, GZ), (u, WV + .05, 1.5)], .2, white)
        h.boxes("post", [(u - .09, WV - .07, 1.5, u + .09, WV + .07, 4.2)], brown)
    h.boxes("band", [(-20, WV + .02, 1.53, -2.5, WV + .08, 2.33)], white)
    h.boxes("band_edges", [(-20, WV - .04, 1.45, -2.4, WV + .1, 1.54), (-20, WV - .02, 2.34, -2.4, WV + .1, 2.41)], brown)
    pipe = h.mat("conduit", (.6, .58, .58), .5)
    h.tube("conduit", [[(u, WV - .08, z) for u, z in ((-20, 2.36), (-12, 2.33), (-10.1, 2.36), (-6.4, 2.40), (-2.4, 2.40))]], .02, pipe)
    tube = h.glow("tube", (.9, .97, 1.0), 9)
    for a, b in ((-16.3, -15.2), (-12.56, -11.45), (-8.87, -7.75), (-5.08, -3.90)):
        h.boxes("light_tube", [(a, WV - .14, 2.19, b, WV - .10, 2.245)], tube)
        h.boxes("light_case", [(a, WV - .13, 2.245, b, WV + .02, 2.29)], h.mat("case", (.8, .8, .8), .5))
    z0, z1 = 2.41, 2.76
    h.boxes("truss_wall", [(-20, WV - .04, z1 - .03, -2.4, WV + .04, z1 + .03)], pink)
    L = []
    for k, p in enumerate(np.arange(-19.9, -2.5, 1.22)):
        a, b = (z0, z1) if k % 2 else (z1, z0)
        L += [[(p, WV, z0), (p, WV, z1)], [(p + .1, WV, a), (p + 1.15, WV, b)]]
    h.tube("truss_wall_d", L, .025, pink)
    sheets(h, "sheet_blue", -12.95, -2.4, WV + .45, 2.3, 4.4, (.16, .23, .25))
    sheets(h, "sheet_beige", -2.4, 7, WV + .25, 2.4, 3.2, (.50, .41, .32))
    h.boxes("sheet_posts", [(u, WV + .36, 2.3, u + .07, WV + .42, 4.4) for u in (-12.95, -11.4, -9.5, -8.0, -5.2, -3.9)], dark)
    h.boxes("sheet_stripe", [(u, WV + .37, 2.3, u + .12, WV + .41, 4.4) for u in (-7.6, -5.9)], h.mat("stripe", (.25, .20, .13), .7))
    # the wall on the right
    h.boxes("wall_right", [(-2.35, WV, GZ, 8, WV + .12, 2.42)], h.mat("wall_right", (.68, .71, .74), .85, noise=.06, scale=.7))
    h.tube("wall_pipe", [(-2.05, WV - .02, GZ), (-2.05, WV - .02, 2.4)], .02, white)
    h.boxes("wall_line", [(-2.3, WV - .02, 1.575, 8, WV, 1.595)], white)
    h.boxes("bright_panel", [(-1.32, WV - .015, -.9, 2.4, WV, .98)], h.glow("panel_cream", (.86, .81, .74), .35))
    h.boxes("panel_frame", [(-1.36, WV - .04, .97, 2.4, WV, 1.02)] + [(u, WV - .04, -.9, u + .03, WV, 1.0) for u in (-1.36, -.42, .45, 1.4, 2.37)], frame)
    h.boxes("truss_right", [(-2.4, WV - .12, 2.39, 8, WV + .02, 2.47), (-2.4, WV - .1, 2.86, 8, WV + .02, 2.93)], dark)
    L = []
    for k, p in enumerate(np.arange(-1.47, 6, 1.0)):
        a, b = (2.45, 2.88) if k % 2 == 0 else (2.88, 2.45)
        L += [[(p, WV - .06, 2.45), (p, WV - .06, 2.9)], [(p - .95, WV - .06, a), (p - .05, WV - .06, b)]]
    h.tube("truss_right_d", L, .028, dark)
    # the big truss towards the camera, the dark ceiling on its right
    u = -2.45
    h.boxes("big_truss", [(u - .06, -5, 2.39, u + .06, WV, 2.49), (u - .06, -5, 2.87, u + .06, WV, 2.95)], brown)
    L = []
    for k, p in enumerate(np.arange(WV - .5, -5, -.85)):
        a, b = (2.45, 2.9) if k % 2 else (2.9, 2.45)
        L += [[(u, p, 2.45), (u, p, 2.9)], [(u, p, a), (u, p - .85, b)]]
    h.tube("big_truss_d", L, .038, brown)
    h.boxes("big_truss_pipe", [(u - .1, -5, 2.36, u - .05, WV, 2.385)], pipe)
    h.boxes("roof", [(-2.45, -6, 3.02, 8, WV + .4, 3.06)], h.mat("roof_dark", (.022, .029, .030), .6, noise=.2))
    h.boxes("purlins", [(-2.4, v, 2.95, 8, v + .05, 3.02) for v in np.arange(-5.5, 9, 1.0)] +
            [(p, -6, 2.93, p + .05, WV, 2.99) for p in np.arange(-1.4, 8, 1.35)], h.mat("purlin", (.075, .08, .085), .5))
    h.boxes("roof_left", [(-22, -6, 4.4, -2.45, WV + .6, 4.45)], h.mat("roof_left", (.10, .13, .14), .7))
    # signs
    rd = h.mat("sign_red", (.40, .035, .05), .6)
    h.boxes("sign_kana", [(-9.05, WV, 1.66, -7.56, WV + .02, 2.12)], h.mat("sign_pale", (.72, .75, .80), .7))
    text(h, "ムエタイ", "meiryob.ttc", .25, onwall(-8.33, 1.90, WV - .01), rd)
    h.boxes("sign_thai", [(-5.36, WV - .01, 1.67, -3.58, WV + .02, 2.23)], h.mat("sign_panel", (.64, .67, .74), .7))
    h.tube("sign_frame", [(a, WV - .02, b) for a, b in ((-5.36, 1.67), (-3.58, 1.67), (-3.58, 2.23), (-5.36, 2.23), (-5.36, 1.67))], .011, frame)
    text(h, "ค่ายมวยปิ่นสินชัย", "LeelawUI.ttf", .29, onwall(-4.48, 1.92, WV - .02), h.mat("ink", (.07, .08, .10), .6), shear=.25)
    h.boxes("sign_right", [(-1.22, WV - .03, 1.77, .47, WV, 2.24)], h.mat("sign_lilac", (.55, .53, .58), .7))
    text(h, "มวยไทย", "LeelaUIb.ttf", .30, onwall(-.38, 1.98, WV - .04), rd, shear=.35)
    c = []
    for sx, x in ((1, -1.21), (-1, .46)):
        for sz, z in ((1, 1.78), (-1, 2.23)):
            for n in range(5):
                q, e = .16 - .03 * n, .015 + .012 * n
                c.append([(x + sx * e, WV - .035, z + sz * q * .8), (x + sx * (e + .02), WV - .035, z + sz * (e + .02)), (x + sx * q * 1.2, WV - .035, z + sz * e)])
    h.tube("sign_corners", c, .005, rd)
    h.boxes("banner", [(-1.27, WV - .03, 1.06, .40, WV, 1.515)], h.mat("banner_navy", (.008, .032, .115), .6))
    text(h, "MUAY\nTHAI", "impact.ttf", .265, onwall(-.45, 1.285, WV - .05) @ Matrix.Diagonal((1.4, 1, 1, 1)), h.mat("gold", (.50, .46, .38), .4, .3), extrude=.02, line=.78)
    text(h, "MUAY\nTHAI", "impact.ttf", .278, onwall(-.44, 1.275, WV - .035) @ Matrix.Diagonal((1.42, 1, 1, 1)), h.mat("gold_dark", (.08, .055, .03), .5), extrude=.005, line=.745)
    fig = [[(0, .0), (.03, .12), (0, .22), (.02, .3)], [(.0, .2), (-.1, .16), (-.06, .27)], [(0, .2), (.1, .24), (.12, .33)],
           [(.02, .02), (-.08, -.06), (-.05, -.18)], [(.02, .02), (.12, -.02), (.08, -.15)]]
    for (a, b, lo, hi, bg, ink) in ((-1.96, -1.51, .98, 1.53, (.03, .03, .03), (.45, .28, .18)), (.60, 1.15, .95, 1.53, (.16, .025, .02), (.5, .38, .10)),
                                    (1.5, 2.1, .95, 1.5, (.03, .04, .1), (.5, .4, .3))):
        h.boxes("poster", [(a, WV - .02, lo, b, WV, hi)], h.mat(f"poster{a}", bg, .6))
        h.tube("poster_fig", [[((a + b) / 2 + x, WV - .025, (lo + hi) / 2 - .07 + z) for x, z in s] for s in fig], .022,
               h.mat(f"posterfig{a}", ink, .6, noise=.5, scale=12))
    h.boxes("poster_small", [(-2.2, WV - .03, .44, -1.8, WV, .70)], black)
    h.boxes("note", [(-2.2, WV - .03, .73, -1.95, WV, .85)], white)
    for rr, dy, m in ((.155, 0, dark), (.125, .012, h.mat("clock", (.22, .23, .24), .5))):  # clock on the column
        h.mesh("clock", *loft([(0, rr, rr, 0, 1), (.03, rr, rr, 0, 1)], 28), m).location = (-2.54, WV - .24 - dy, 1.27)
    h.tube("clock_hands", [[(-2.54, WV - .26, 1.27), (-2.47, WV - .26, 1.31)], [(-2.54, WV - .26, 1.27), (-2.58, WV - .26, 1.33)]], .006, white)
    fan(h, -6.50, 1.75, WV - .45, dark)
    shelves(h)
    left(h, white, brown)
    outside(h)


def sheets(h, name, u0, u1, v, z0, z1, rgb):
    """Corrugated metal."""
    us = np.arange(u0, u1, .05)
    n = len(us)
    V = [(u, v + .022 * (i % 4 in (0, 1)), z) for z in (z0, z1) for i, u in enumerate(us)]
    h.mesh(name, V, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], h.mat(name, rgb, .6, noise=.18, scale=1.5))


def fan(h, u, z, v, m):
    L = [[(u + r * np.cos(t), v - .03 * (r < .2), z + r * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 29)] for r in (.05, .11, .17, .23, .26)]
    for t in np.linspace(0, 2 * np.pi, 33)[:-1]:
        L.append([(u + r * np.cos(t), v + y, z + r * np.sin(t)) for r, y in ((.05, -.06), (.18, -.04), (.26, .02), (.18, .08))])
    h.tube("fan_cage", L, .0045, m)
    V, F = [], []
    for k in range(3):
        a, b = k * 2.094 + .4, len(V)
        for r, w in ((.04, .3), (.14, .55), (.23, .5)):
            V += [(u + r * np.cos(a - w), v + .03, z + r * np.sin(a - w)), (u + r * np.cos(a + w), v, z + r * np.sin(a + w))]
        F += [(b, b + 1, b + 3, b + 2), (b + 2, b + 3, b + 5, b + 4)]
    h.mesh("fan_blades", V, F, h.mat("fan_blade", (.07, .075, .08), .4))
    h.tube("fan_arm", [(u, v + .04, z), (u, v + .2, z), (u + .05, v + .4, z + .25), (u + .05, v + .4, z + .5)], .035, m)


def shelves(h):
    h.boxes("shelves", [(-1.95, 8.55, z - .05, 3.6, 9.1, z) for z in (.46, -.22)], h.mat("shelf_steel", (.24, .25, .26), .5, .3))
    h.boxes("shelf_posts", [(u, v, GZ, u + .045, v + .03, .62) for u in (-1.75, -.48, .82, 2.1, 3.4) for v in (8.53, 9.1)], h.mat("shelf_steel", (.24, .25, .26)))
    h.boxes("shelf_holes", [(u + .012, 8.526, z, u + .033, 8.53, z + .025) for u in (-1.75, -.48, .82, 2.1) for z in np.arange(GZ, .6, .06)], h.mat("black", (.015, .015, .015), .6))
    rng = np.random.default_rng(5)
    cols = {"red": (.38, .015, .02), "blue": (.02, .06, .24), "black": (.018, .018, .02), "white": (.62, .62, .62), "grey": (.2, .2, .21), "navy": (.012, .02, .06)}
    M = {k: h.mat("gear_" + k, c, .4, spec=.5) for k, c in cols.items()}
    gl = {k: glove_mesh(1, [m, M["black" if k != "black" else "red"], M["white"], M["white"]]) for k, m in M.items()}

    def put(me, u, v, z, s, e):
        o = bpy.data.objects.new("gear", me)
        h.col.objects.link(o)
        o.parent, o.location, o.scale, o.rotation_euler = h.root, (u, v, z), (s,) * 3 if np.isscalar(s) else s, e
    helm = {}
    for k, m in M.items():  # head guard: a thick open shell
        V, F = loft([(0, .06, .04, 0, 1), (.015, .10, .07, 0, .8), (.10, .13, .10, .01, .8), (.2, .17, .10, .02, .8), (.235, .15, .07, .03, .8), (.22, .10, .03, .03, 1)], 18)
        me = bpy.data.meshes.new("guard_" + k)
        me.from_pydata(V, [], F)
        me.materials.append(m)
        me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
        helm[k] = me
    up = ["blue", "red", "navy", "black", "black", "red", "red", "white", "white", "grey", "grey", "red", "red", "black", "blue", "red", "white", "black", "red", "blue"]
    for i, k in enumerate(up):  # upper shelf as in the film, left to right
        u = -1.72 + i * .235 + rng.uniform(-.03, .03)
        big = i in (5, 7, 11)
        if i in (0, 2, 3, 4, 13):
            for _ in range(3):
                put(gl[k], u + rng.uniform(-.1, .1), rng.uniform(8.65, 8.95), .46 + rng.uniform(.07, .16), .95, (rng.uniform(-.5, .5), rng.uniform(-1, 1), rng.uniform(0, 6)))
        else:
            put(helm[k], u, 8.8, .465, 1.35 if big else .85, (np.pi / 2 + rng.uniform(-.1, .3), rng.uniform(-.35, .35), rng.uniform(-.5, .5)))
            for q in range(2):
                put(gl["black" if q else "navy"], u + .1 * q, 8.72 + .2 * q, .55 + .1 * q, 1.15, (rng.uniform(-.5, .5), rng.uniform(-1, 1), rng.uniform(0, 6)))
    ks = ["blue", "black", "navy", "black", "navy", "blue", "grey", "black", "navy", "red", "black", "black"]
    for i in range(62):
        u = -1.78 + i * .085
        k = ks[int(rng.integers(len(ks)))] if u < .3 else ["red", "red", "black", "blue"][int(rng.integers(4))]
        put(gl[k], u, rng.uniform(8.62, 9.0), -.22 + rng.uniform(.06, .22), rng.uniform(1.05, 1.4), (rng.uniform(-1.2, .6), rng.uniform(-.8, .8), rng.uniform(0, 6.3)))


def bag(h, u, v, z0, z1, r, mat, strap):
    V, F = loft([(z0, r * .75, r * .75, 0, 1), (z0 + .05, r * .97, r * .97, 0, 1), (z0 + .12, r, r, 0, 1), (z1 - .1, r * .98, r * .98, 0, 1), (z1, r * .85, r * .85, 0, 1)], 28)
    o = h.mesh("bag", [(x + u, v + y, z) for x, z, y in V], F, mat)
    o.data.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    h.tube("bag_straps", [[(u + r * .85 * np.cos(a), v + r * .85 * np.sin(a), z1 - .05), (u, v, z1 + .42)] for a in np.arange(.3, 6, 1.57)] +
           [[(u, v, z1 + .4), (u, v, 2.3)]], .014, strap)


def left(h, white, brown):
    dk = h.mat("black", (.015, .015, .015), .6)
    blue = h.mat("bag_blue", (.015, .17, .42), .35, spec=.5)
    bag(h, -5.37, WV + .02, -1.02, .74, .22, blue, dk)
    text(h, "STYLE", "ariblk.ttf", .22, Matrix.Translation((-5.30, WV - .215, -.2)) @ Matrix.Rotation(np.pi / 2, 4, "X") @ Matrix.Rotation(-np.pi / 2, 4, "Z"),
         h.mat("print_white", (.75, .73, .73), .6))
    for u, z, v, m in ((-7.49, -.57, 10.2, blue), (-9.17, -.45, 10.4, white)):
        (uu, a), (_, b) = far(u, z, v), far(u, .72, v)
        bag(h, uu, v, a, b, .24, m, dk)
    bag(h, -3.25, 9.9, -.95, .7, .16, h.mat("bag_red", (.5, .02, .05), .4), dk)
    h.tube("flag_pole", [(-4.1, 9.85, GZ), (-4.2, 9.8, .75)], .015, white)
    h.mesh("flag", [(-4.45, 9.8, -.3), (-4.25, 9.8, -.35), (-4.15, 9.82, .5), (-4.2, 9.8, .5)], [(0, 1, 2, 3)], h.mat("flag_red", (.4, .03, .05), .7))
    # white block with sinks, mirrors, dumbbells behind the columns
    v = 11.2
    h.boxes("back_block", [(-24, v, GZ, -12.75, v + .2, 1.7)], white)
    h.boxes("back_window", [(-17.6, v - .02, .85, -15.2, v, 1.25), (-19.8, v - .02, .85, -18, v, 1.25)], h.mat("dark_glass", (.07, .08, .085), .3))
    h.boxes("block_panel", [(-15.0, v - .02, -.1, -12.75, v, 1.6)], h.mat("panel_grey", (.58, .59, .61), .7))
    gm = h.glow("mirror", (.30, .36, .31), .4)
    for u in (-14.45, -13.35):
        h.mesh("mirror", *loft([(0, .2, .33, 0, 1), (.02, .2, .33, 0, 1)], 24), gm).location = (u, v - .05, .72)
        h.mesh("sink", *loft([(0, .25, .05, 0, 1), (.3, .28, .08, 0, 1)], 20), white).location = (u, v - .35, .05)
    rng = np.random.default_rng(3)
    L = []
    for lv, zz in ((10.55, -.38), (10.4, -.72)):
        for u in np.arange(-15.5, -12.8, .14):
            zq = zz + rng.uniform(-.02, .06)
            L += [[(u, lv - .12, zq), (u + .01, lv - .03, zq)], [(u, lv + .1, zq), (u + .01, lv + .19, zq)]]
    h.tube("dumbbells", L, .075, dk)
    h.boxes("rack", [(-15.6, 10.35, -.48, -12.7, 10.75, -.45), (-15.6, 10.2, -.82, -12.7, 10.6, -.79)], white)
    wood = h.mat("wood", (.26, .19, .15), .6, noise=.2)
    for (a, b, c, d_, z) in ((-12.8, 9.5, -10.5, 10.0, -.62), (-14.7, 8.5, -13.9, 8.9, -.68), (-13.75, 8.6, -13.1, 9.0, -.66), (-10.5, 10.3, -8.9, 10.7, -.68),
                             (-19, 8.5, -16.5, 9.0, -.65)):
        h.boxes("bench", [(a, b, z - .04, c, d_, z)], wood)
        h.boxes("bench_legs", [(x, y, GZ, x + .04, y + .04, z) for x in (a + .03, (a + c) / 2, c - .07) for y in (b + .03, d_ - .07)] +
                [(a, b + .04, z - .3, c, b + .06, z - .27)], brown)
    h.boxes("backpack", [(-10.85, 9.05, GZ, -10.4, 9.35, GZ + .52)], h.mat("backpack", (.035, .045, .05), .7), bevel=.08)
    h.boxes("shoes", [(u, 9.1 + .1 * (i % 2), GZ, u + .12, 9.35, GZ + .07) for i, u in enumerate((-11.6, -11.45, -11.15, -11.0))], white, bevel=.02)
    for _ in range(14):
        u, vv, s = rng.uniform(-13.4, -12.6), rng.uniform(9.6, 10.1), rng.uniform(.08, .2)
        h.boxes("stuff", [(u, vv, GZ, u + s * 1.3, vv + s, GZ + s)], h.mat(["shelf_steel", "gear_red", "gear_black", "wood"][int(rng.integers(4))], (.2, .2, .2)), bevel=.03)
    h.box("blue_board", (-16.6, 9.6, -.4, -15.5, 9.65, .35), h.mat("blue_board", (.01, .08, .45), .5))
    e = -21.75  # the far left end: same building
    h.boxes("end_steel", [(e - .05, -6, 1.45, e + .05, 16, 1.54), (e - .05, -6, 2.34, e + .05, 16, 2.42), (e - .05, -6, 2.73, e + .05, 16, 2.79)] +
            [(e - .06, y, -.25, e + .06, y + .16, 4.4) for y in np.arange(-5.9, 16, 3.)], brown)
    h.boxes("end_sheet", [(e - .03, y, 2.42, e + (.02 if k % 2 else -.01), y + .1, 4.4) for k, y in enumerate(np.arange(-6, 16, .1))], h.mats["sheet_blue"])
    L = []
    for k, p in enumerate(np.arange(-6, 15.5, 1.22)):
        a, b = (2.42, 2.76) if k % 2 else (2.76, 2.42)
        L += [[(e + .04, p, a), (e + .04, p + 1.22, b)], [(e + .04, p, 2.42), (e + .04, p, 2.76)]]
    h.tube("end_truss", L, .025, brown)
    h.boxes("end_tubes", [(e + .06, y, 2.19, e + .1, y + 1.1, 2.245) for y in (1.0, 4.2, 7.4)], h.mats["tube"])
    h.boxes("end_wall", [(-22, -6, GZ, -21.8, 16, -.25), (-22, -6, 1.5, -21.8, 16, 4.4)] + [(-22, y, GZ, -21.8, y + .4, 4) for y in np.arange(-6, 16, 3.)], white)


def outside(h):
    rng = np.random.default_rng(7)
    h.boxes("daylight", [(-34, 24, -2, 12, 24.1, 9), (-34, -8, -2, -33.9, 24, 9)], h.glow("daylight", (.86, .95, .90), 1.0))
    h.boxes("yard", [(-34, 16, GZ - .12, 12, 24, GZ - .02), (-34, -8, GZ - .12, -24, 16, GZ - .02)], h.mat("yard", (.50, .50, .46), .9, noise=.2))
    h.boxes("fence", [(-24, 14, z, 8, 14.04, z + .03) for z in (-.95, -.5, -.05)] + [(u, 14, GZ, u + .022, 14.03, 0) for u in np.arange(-12.5, 4, .3)],
            h.glow("fence", (.60, .63, .61), .15))
    h.boxes("outer_frame", [(u, 12.4, GZ, u + .09, 12.5, 2.3) for u in (-11.7, -8.15, -4.3, -1.2)] + [(-13, 12.4, 1.15, 0, 12.46, 1.22), (-9, 12.4, 1.42, 0, 12.44, 1.46)],
            h.mat("steel_brown", (.085, .045, .04)))
    bark = h.glow("bark", (.24, .19, .14), .35)
    for u, v, r, dx in ((-9.9, 15.2, .14, .3), (-12.9, 16, .12, -.2), (-5.2, 14.6, .16, -1.3), (-4.6, 14.8, .13, -.9), (-4.3, 14.6, .1, .6), (-7.6, 17, .1, .2),
                        (-14.5, 16.5, .13, .3), (-17.5, 17, .15, .5), (-10.6, 17, .08, -.1)):
        h.tube("trunk", [(u, v, GZ), (u + dx * .4, v, .3), (u + dx, v + .2, 2.2), (u + dx * 1.5, v + .2, 5)], r, bark)
    for k, rgb in enumerate([(.16, .30, .10), (.26, .42, .15), (.45, .58, .32), (.09, .17, .07)]):
        V, F = [], []

        def leaf(p, a, s):
            b = len(V)
            V.extend([p, p + a * .5 + s, p + a, p + a * .5 - s])
            F.append((b, b + 1, b + 2, b + 3))
        for q in range(150):  # clumps
            c = np.array([rng.uniform(-22, 1), rng.uniform(14.6, 20), rng.uniform(-.4, 4)])
            if q > 95:
                c = np.array([rng.uniform(-30, -23.5), rng.uniform(-5, 15), rng.uniform(-.4, 4)])
            for _ in range(34):
                a = G.unit(rng.normal(size=3) + [0, 0, -.5]) * rng.uniform(.10, .26) * (2.2 if q > 95 else 1)
                leaf(c + rng.normal(size=3) * (.5, .4, .38), a, G.unit(np.cross(a, rng.normal(size=3))) * .035 * (2.5 if q > 95 else 1))
        for _ in range(14):  # palm fronds
            c = np.array([rng.uniform(-14, 0), rng.uniform(14.5, 17), rng.uniform(.2, 2.6)])
            for _ in range(8):
                d = G.unit(rng.normal(size=3) * (1, .5, .3) + [0, 0, .5])
                for t in np.linspace(.2, 1.5, 20):
                    for sgn in (-1, 1):
                        a = G.unit(np.cross(d, [0, 1, .2])) * sgn * .30 * (1.6 - t) / 1.4 + d * .12 - np.array([0, 0, .08])
                        leaf(c + d * t - np.array([0, 0, .45 * t * t]), a, d * .016)
        h.mesh(f"leaves{k}", V, F, h.glow(f"leaf{k}", rgb, .55))


def light(h):
    sc = h.sc
    sc.world = w = bpy.data.worlds.new("World")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.78, .90, 1.0, 1), .40

    def area(name, loc, to, size, power, rgb, reach=0):
        li = bpy.data.lights.new(name, "AREA")
        li.energy, li.size, li.color = power, size, rgb
        if reach:  # fills a part of the building only
            li.use_shadow, li.use_custom_distance, li.cutoff_distance = False, True, reach
        ob = bpy.data.objects.new(name, li)
        ob.location = loc
        ob.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        h.col.objects.link(ob)
    area("front_soft", (-1.5, -3.2, 2.5), (.6, 3.5, 1.0), 3.0, 75, (1, .95, .90))
    area("left_day", (-6.5, 3.0, 2.4), (.6, 3.5, .9), 2.0, 330, (1, .98, .95))
    area("gym_day", (-7, 6, 4.0), (-6, 10, -1), 6, 270, (.92, .96, 1))
    area("back_day", (-5.2, 15.3, 2.4), (-5.2, 15.1, -1), 5, 250, (.95, 1, .97), 6)
    area("back_day2", (-.6, 12.6, 2.2), (-.5, 12.5, -1), 4, 110, (.95, 1, .97), 5)
    area("wall_day", (3.6, 5.6, 2.75), (4.6, 8.3, .6), 2, 38, (.95, .98, 1))
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "Medium High Contrast"
    sc.view_settings.exposure = .22
    sc.eevee.use_raytracing = True
    sc.use_nodes = True  # soft bloom round the tubes and windows, muted colours
    nt = sc.node_tree
    nt.nodes.clear()
    rl, gl, hs, cb, co = (nt.nodes.new("CompositorNode" + n) for n in ("RLayers", "Glare", "HueSat", "ColorBalance", "Composite"))
    gl.glare_type = "BLOOM"
    for k, x in (("Threshold", 1.0), ("Strength", .35), ("Size", .5)):
        if k in gl.inputs:
            gl.inputs[k].default_value = x
    hs.inputs["Saturation"].default_value = .97
    cb.lift, cb.gain = (.992, 1.0, 1.006), (.98, 1.0, 1.02)
    for a, b in ((rl, gl), (gl, hs), (hs, cb), (cb, co)):
        nt.links.new(a.outputs["Image"], b.inputs["Image"])


def build(h):
    h.origin((0, 0), YAW)
    gym(h)
    big = h.root
    h.root = bpy.data.objects.new("RingRoot", None)
    h.col.objects.link(h.root)
    h.root.matrix_world = Matrix.Translation(EYE) @ Matrix.Scale(RING, 4) @ Matrix.Translation(-EYE) @ Matrix.Rotation(np.radians(YAW), 4, "Z")
    ring(h)
    h.root = big
    people(h)
    light(h)
