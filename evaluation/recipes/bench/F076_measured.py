import bpy
import numpy as np

F2 = 73.59132671356201 / 36 * 1920  # focal length in 1920-wide pixels
UP = np.array([0, 0, 1.0])


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# ---------------------------------------------------------------- people: clothes
def labels(V, K):
    pel = (K[9] + K[10]) / 2
    B = {"head": (K[0], K[69]), "torso": (K[69], pel), "larm": (K[5], K[7]), "rarm": (K[6], K[8]), "lfore": (K[7], K[62]),
         "rfore": (K[8], K[41]), "lhand": (K[62], K[50]), "rhand": (K[41], K[29]), "lleg": (K[9], K[11]), "rleg": (K[10], K[12]),
         "lshin": (K[11], K[13]), "rshin": (K[12], K[14]), "lfoot": (K[13], K[15]), "rfoot": (K[14], K[18]), "hips": (K[9], K[10])}
    D = []
    for n, (a, b) in B.items():
        t = np.clip((V - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        D.append(np.linalg.norm(V - a - t[:, None] * (b - a), axis=1) - (.06 if n in ("torso", "hips") else 0))
    return np.array(list(B), object)[np.argmin(D, 0)]


def wrap(P, t, levels, margin, band, n=48, decay=.012, pleat=0.0, waves=9, phase=0.):
    """Cloth around a cloud of points: convex outline at each level, hanging from what is above. P [N,2], t level."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    U = np.stack([np.cos(a), np.sin(a)], 1)
    dots = P @ U.T
    cosm = np.cos(a[:, None] - a[None])
    prev, out = None, []
    for i, (l, m) in enumerate(zip(levels, margin)):
        on = np.abs(t - l) < band
        S = np.percentile(dots[on], 99.5, axis=0) + m if on.sum() > 4 else None
        if S is None:
            S = prev
        elif prev is not None:
            S = np.maximum(S, prev - decay)
        if S is None:
            S = np.full(n, .1)
        prev = S
        c = 2 / n * (S[:, None] * U).sum(0)
        r = np.where(cosm > .2, (S - U @ c)[None] / np.maximum(cosm, .2), 9).min(1)
        k = i / max(1, len(levels) - 1)
        fold = np.abs(np.sin(waves * a / 2 + phase + .5 * np.sin(3 * a))) - .6
        r = r * (1 + pleat * (.25 + .75 * k) * fold)
        ring = c + r[:, None] * U
        out.append(np.concatenate([ring, ring[:1]]))
    return np.stack(out)


def grid_faces(rows, cols, k=0):
    i = (np.arange((rows - 1) * cols).reshape(rows - 1, cols)[:, :-1]).ravel() + k
    return np.stack([i, i + 1, i + cols + 1, i + cols], 1)


def smooth(X):
    X = np.array(X)
    if len(X) > 2:
        X[1:-1] = .25 * X[:-2] + .5 * X[1:-1] + .25 * X[2:]
    return X


class Anim:
    def __init__(self, h):
        self.h, (self.a, self.n) = h, h.slots[0]

    def add(self, name, Vs, F, ts, mat, uv=None, col=None, first=0, last=None, flat=False):
        me = bpy.data.meshes.new(name)
        me.from_pydata(np.asarray(Vs[0]).tolist(), [], np.asarray(F).tolist())
        me.polygons.foreach_set("use_smooth", np.full(len(F), not flat))
        for nm, x in (("uvm", uv), ("col", col)):
            if x is not None:
                at = me.color_attributes.new(nm, "FLOAT_COLOR", "POINT")
                x = np.c_[x, np.ones((len(x), 4 - x.shape[1]))].astype(np.float32)
                at.data.foreach_set("color", x.ravel())
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        self.h.col.objects.link(ob)
        ob.shape_key_add(name="Basis", from_mix=False)
        for j, t in enumerate(ts):
            k = ob.shape_key_add(name=f"f{int(t)}", from_mix=False)
            k.data.foreach_set("co", np.asarray(Vs[j], np.float32).ravel())
            for tt, v in ((ts[j - 1] if j else None, 0.), (t, 1.), (ts[j + 1] if j < len(ts) - 1 else None, 0.)):
                if tt is not None:
                    k.value = v
                    k.keyframe_insert("value", frame=self.a + int(tt))
        if me.shape_keys.animation_data:
            for fc in me.shape_keys.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
        self.h.during(ob, 0, first, self.n - 1 if last is None else last)
        return ob


def head_frame(K):
    e = (K[3] + K[4]) / 2
    f = unit(K[0] - e)
    u = unit(e - K[69])
    u = unit(u - (u @ f) * f)
    u = unit(u + .18 * f)  # the nose sits below the ears
    f = unit(f - (f @ u) * u)
    return e, np.cross(f, u), f, u


def wig(hero):
    """In the head's axes (side, ahead, up) about the middle of the ears."""
    R, C = 22, 36
    V = []
    for i in range(R):
        p = np.pi * i / (R - 1)
        for j in range(C + 1):
            a = 2 * np.pi * j / C
            V.append((.086 * np.sin(p) * np.cos(a), -.006 + .108 * np.sin(p) * np.sin(a), .034 + .112 * np.cos(p)))
    V = np.array(V)
    F = grid_faces(R, C + 1)
    m = V[F].mean(1)
    keep = ~((m[:, 1] > .018) & (m[:, 2] < .078)) & (m[:, 2] > -.055 + .3 * np.maximum(0, m[:, 1]))
    keep &= ~((m[:, 1] > .062) & (m[:, 2] < .1))
    if hero:
        keep &= ~((np.abs(m[:, 0]) < .058) & (m[:, 2] > .055) & (m[:, 1] > -.045))
    F = F[keep]
    # topknot: a folded tail of hair
    pts = np.array([(0, -.085, .125), (0, -.082, .155), (0, -.06, .172), (0, -.02, .168), (0, .012, .156)])
    rad = np.array([.018, .013, .017, .015, .011])
    if not hero:
        pts = pts + [0, .012, .006]
        rad = rad * 1.25
    T = []
    for p, r in zip(pts, rad):
        for j in range(11):
            a = 2 * np.pi * j / 10
            T.append(p + [r * 1.2 * np.cos(a), .4 * r * np.sin(a), r * np.sin(a)])
    F = np.concatenate([F, grid_faces(5, 11, len(V))])
    V = np.concatenate([V, np.array(T)])
    for c, r in (((.032, .098, .037), (.013, .009, .0032)), ((-.032, .098, .037), (.013, .009, .0032)), ((.034, .104, .060), (.018, .008, .0026)),
                 ((-.034, .104, .060), (.018, .008, .0026)), ((0, .104, -.042), (.018, .007, .002))):  # eyes, brows, mouth
        e = [np.array(c) + np.array(r) * (np.sin(p) * np.cos(a), np.sin(p) * np.sin(a), np.cos(p)) for p in np.linspace(0, np.pi, 5) for a in np.linspace(0, 2 * np.pi, 9)]
        F = np.concatenate([F, grid_faces(5, 9, len(V))])
        V = np.concatenate([V, e])
    return V, F


def sleeve(S, E, W, big, rows=10, n=22):
    end = E + (W - E) * .74
    out = []
    d0, d1 = unit(E - S), unit(W - E)
    for i in range(rows):
        u = i / (rows - 1)
        q = S + (E - S) * u / .55 if u < .55 else E + (end - E) * (u - .55) / .45
        k = np.clip((u - .4) / .3, 0, 1)
        d = unit((1 - k) * d0 + k * d1)
        g = -UP + (UP @ d) * d
        m = np.linalg.norm(g)
        g = unit(g + 1e-4)
        s = np.cross(d, g)
        hang = .075 + big * u ** 1.3 * m
        w = .072 + .012 * u
        a = np.linspace(0, 2 * np.pi, n)
        c, r = (hang - .068) / 2, (hang + .068) / 2
        out.append(q + s * (w * np.cos(a) * (1 - .25 * np.sin(a)))[:, None] + g * (c + r * np.sin(a))[:, None])
    return np.stack(out)


def ray_tip(h, t, hand, off, L, near):
    """Direction of a blade of length L from the hand whose tip is seen `off` pixels away."""
    M = h.d["cam_0"][min(int(t), len(h.d["cam_0"]) - 1)]
    R, T = M[:3, :3], M[:3, 3]
    q = (hand - T) @ R
    f = F2 / 2
    px = np.array([f * q[0] / -q[2], -f * q[1] / -q[2]]) + off
    r = unit(np.array([px[0] / f, -px[1] / f, -1.0]) @ R.T)
    b = r @ (hand - T)
    k = np.sqrt(max(L * L - ((hand - T) @ (hand - T) - b * b), 0))
    return unit(T + (b - k if near else b + k) * r - hand), -R[:, 2]


def katana(y, view):
    z = unit(np.cross(y, view))  # blade seen broad
    z = z if z[2] > 0 or abs(z[2]) < .05 else -z
    x = np.cross(y, z)
    V, w = [], .0125
    for i in range(13):
        s = i / 12
        p = y * (.1 + .7 * s) + z * (-.07 * s * s + .03 * s)
        ww = w * (1 if s < .95 else .35)
        V += [p + z * ww, p + x * .004, p - z * ww, p - x * .004]
    Fb = [(4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j) for i in range(12) for j in range(4)]
    G = []
    for s, r in ((-.17, .015), (.08, .016), (.085, .036), (.1, .036), (.1, .004)):
        for j in range(9):
            a = 2 * np.pi * j / 8
            G.append(y * s + (x * np.cos(a) + z * np.sin(a)) * r)
    return np.array(V), np.array(Fb), np.array(G), grid_faces(5, 9)


def dress(h, an, name, ts, V, K, F, lab, look, X=None, first=0, last=None, blade=None, recol=None):
    """V, K standing on the floor; X: a rigid transform per sample applied at the end (people who fall)."""
    n = len(ts)

    def add(nm, P, f, m, uv=None, **k):
        P = [p if X is None else p @ X[i][:3, :3].T + X[i][:3, 3] for i, p in enumerate(P)]
        an.add(name + nm, P, f, ts, m, uv=uv, first=first, last=last, **k)

    legs = {s: np.isin(lab, [s + "leg", s + "shin"]) for s in "lr"}
    core, hip = np.isin(lab, ["torso", "hips"]), lab == "hips"
    if recol is not None:
        add("_body", V, F, look["skinmat"], col=recol)
        bare(bpy.data.objects[name + "_body"], look["keep"])
    # skirt (hero) or hakama: each leg hangs for itself
    hero = look.get("hero")
    rows, cols = 16, 96
    G = []
    for i in range(n):
        v, k = V[i], K[i]
        pel = (k[9] + k[10]) / 2
        top = pel[2] + .13 + .16 * np.linalg.norm(unit(k[69] - pel)[:2])
        P = []
        for j, tb in enumerate(["lr"] if hero else ["l", "r"]):
            on = np.any([legs[s] for s in tb], 0)
            low = min(k[13 if s == "l" else 14][2] for s in tb) + (.10 if hero else -.035)
            low = min(low, top - .35)
            near = core & (v[:, 2] < top + .05) & (v[:, 2] > pel[2] - .06)
            if not hero:
                near &= (v - pel) @ (k[9] - k[10]) * (1 if tb == "l" else -1) > -.006
            q = v[on | near | (hip if hero else on)][::2]
            s = np.linspace(0, 1, rows)
            lev = top + (low - top) * s
            w = wrap(q[:, :2], q[:, 2], lev, .014 + (.035 if hero else .075) * s, .05, cols, decay=.004,
                     pleat=.07 if hero else .17, waves=9 if hero else 24, phase=j * 1.3)
            P.append(np.concatenate([w.reshape(-1, 2), np.repeat(lev, cols + 1)[:, None]], 1))
        G.append(np.concatenate(P))
    G = smooth(G)
    c1, nt = cols + 1, 1 if hero else 2
    uv = np.concatenate([np.stack([np.tile(np.linspace(0, 1, c1), rows), np.repeat(np.linspace(0, 1, rows), c1), np.full(rows * c1, j)], 1)
                         for j in range(nt)])
    add("_skirt", G, np.concatenate([grid_faces(rows, c1, j * rows * c1) for j in range(nt)]), look["skirt"], uv)
    # robe, belt, sleeves, hair, scabbard, collar
    Rb, Ob, Sl, Wg, Sh, Cl, Ch = [], [], [], [], [], [], []
    wv, wf = wig(hero)
    for i in range(n):
        v, k = V[i], K[i]
        pel = (k[9] + k[10]) / 2
        up = unit(k[69] - pel)
        L = np.linalg.norm(k[69] - pel)
        sd = unit(k[5] - k[6])
        sd = unit(sd - (sd @ up) * up)
        fw = np.cross(sd, up)
        q = v[core][::2] - pel
        l2, t = np.stack([q @ sd, q @ fw], 1), q @ up
        for lst, lev, mg in ((Rb, np.linspace(.84 * L, -.12, 12), np.array([.016, .022, .027, .031, .033, .034, .034, .036, .022, -.008, -.03, -.04])), (Ob, np.linspace(.17, .05, 4), np.full(4, .042))):
            w = wrap(l2, t, lev, mg, .045, 36, decay=.012, pleat=.02 if lst is Rb else 0, waves=8)
            lst.append(pel + w.reshape(-1, 2) @ np.stack([sd, fw]) + np.repeat(lev, 37)[:, None] * up)
        Sl.append(np.concatenate([sleeve(k[a], k[b], k[c], look["sleeve"]).reshape(-1, 3) for a, b, c in ((5, 7, 62), (6, 8, 41))]))
        e, hs, hf, hu = head_frame(k)
        Wg.append(e + wv @ np.stack([hs, hf, hu]))
        hsd = unit((k[9] - k[10]) * [1, 1, 0])
        hfw = np.cross(hsd, UP)
        p0 = pel + hsd * .2 + UP * .1 + hfw * .16
        dr = unit(-hfw * .8 - UP * .5 + hsd * .22)
        s1 = unit(np.cross(dr, UP))
        s2 = np.cross(s1, dr)
        Sh.append(np.array([p0 + dr * s + UP * .05 * s * s + (s1 * .7 * np.cos(a) + s2 * np.sin(a)) * r
                            for s, r in ((0, .004), (0, .022), (.35, .022), (.74, .019), (.75, .004)) for a in np.linspace(0, 2 * np.pi, 9)]))
        band = []
        for sgn, lift in ((1, .012), (-1, .006)):
            for s in np.linspace(0, 1, 12):
                hh = L * (1.04 - .62 * s)
                x = sgn * (.075 * (1 - s) - .05 * s)
                near = (np.abs(t - hh) < .04) & (np.abs(l2[:, 0] - x) < .05)
                y = (l2[near, 1].max() if near.sum() > 3 else .07) + .02 + lift
                y = y - .07 * max(0, 1 - s / .22)
                for o in (-.02, .02):
                    band.append(pel + sd * (x + o) + fw * y + up * (hh + o * .45 * sgn))
        Cl.append(np.array(band))
        vee = []
        for s in np.linspace(.14, .58, 8):
            hh = L * (1.04 - .62 * s)
            near = (np.abs(t - hh) < .04) & (np.abs(l2[:, 0]) < .06)
            y = (l2[near, 1].max() if near.sum() > 3 else .07) + .022
            vee += [pel + sd * x * (.08 - .115 * s) + fw * (y - .02 * abs(x)) + up * hh for x in (-1, 0, 1)]
        Ch.append(np.array(vee))
    uvr = np.stack([np.tile(np.linspace(0, 1, 37), 12), np.repeat(np.linspace(0, .5, 12), 37), np.full(444, 2)], 1)
    add("_robe", smooth(Rb), grid_faces(12, 37), look["top"], uvr)
    add("_obi", smooth(Ob), grid_faces(4, 37), look["obi"], np.stack([np.tile(np.linspace(0, 1, 37), 4), np.repeat(np.linspace(0, 1, 4), 37)], 1))
    uvs = np.stack([np.tile(np.linspace(0, .35, 22), 20), np.tile(np.repeat(np.linspace(0, .5, 10), 22), 2), np.full(440, 3)], 1)
    add("_sleeves", smooth(Sl), np.concatenate([grid_faces(10, 22), grid_faces(10, 22, 220)]), look["top"], uvs)
    add("_hair", Wg, wf, look["hair"])
    add("_scabbard", Sh, grid_faces(5, 9), look["black"])
    add("_collar", smooth(Cl), np.concatenate([grid_faces(12, 2), grid_faces(12, 2, 24)]), look["collar"])
    add("_chest", smooth(Ch), grid_faces(8, 3), look["chest"])
    if blade:
        bt = np.array([b[0] for b in blade], float)
        Bv, Gv = [], []
        for i, t in enumerate(ts):
            hand = .6 * K[i][29] + .4 * K[i][41]
            if X is not None:
                hand = X[i][:3, :3] @ hand + X[i][:3, 3]
            off = np.array([np.interp(t, bt, [b[j] for b in blade]) for j in (1, 2)])
            y, view = ray_tip(h, t, hand, off, .8, blade[int(np.argmin(np.abs(bt - t)))][3])
            a, fa, b, fb = katana(y, view)
            Bv.append(a + hand)
            Gv.append(b + hand)
        an.add(name + "_blade", Bv, fa, ts, look["steel"], first=first, last=last, flat=True)
        an.add(name + "_grip", Gv, fb, ts, look["black"], first=first, last=last)


def cloth(name, rgb, kind="plain"):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = .95, .04
    at = nt.nodes.new("ShaderNodeVertexColor")
    at.layer_name = "uvm"
    sp = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(at.outputs[0], sp.inputs[0])

    def put(x, s):
        if isinstance(x, (int, float)):
            s.default_value = x
        elif isinstance(x, tuple):
            s.default_value = (*x, 1)
        else:
            nt.links.new(x, s)

    def ma(op, *xs):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for i, x in enumerate(xs):
            put(x, n.inputs[i])
        return n.outputs[0]

    def vec(*xs):
        n = nt.nodes.new("ShaderNodeCombineXYZ")
        for i, q in enumerate(xs):
            put(q, n.inputs[i])
        return n.outputs[0]

    def noise(v, scale, det=4):
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, det
        nt.links.new(v, n.inputs["Vector"])
        return n.outputs[0]

    def mix(f, a, c):
        n = nt.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        for i, q in ((0, f), (6, a), (7, c)):
            put(q, n.inputs[i])
        return n.outputs[2]

    def mul(x, k):
        return ma("MULTIPLY", x, float(k))

    u, v, w = sp.outputs[0], sp.outputs[1], sp.outputs[2]
    col = mix(ma("MULTIPLY_ADD", noise(vec(mul(u, 14), mul(v, 2), w), 1.5), 2.4, -.7), tuple(.72 * x for x in rgb), tuple(1.35 * x for x in rgb))
    fold = noise(vec(mul(u, 17), ma("ADD", mul(v, 2.2), mul(u, 5)), w), 1.0, 2)
    shade = ma("MULTIPLY_ADD", fold, 1.7, -.25)
    if kind == "stripes":
        wob = noise(vec(mul(u, 45), mul(v, 16), w), 1.0)
        s = ma("SINE", ma("ADD", mul(u, 6.2832 * 42), mul(wob, 5)))
        col = mix(ma("MULTIPLY_ADD", s, 1.1, .45), (.022, .016, .012), (.135, .100, .066))
    if kind == "speck":
        f = noise(vec(u, mul(v, .7), w), 130., 2)
        col = mix(ma("MULTIPLY_ADD", f, 6., -2.9), col, tuple(1.9 * x for x in rgb))
    if kind == "plaid":
        f = noise(vec(mul(u, 3), mul(v, 34), w), 1.0, 2)
        col = mix(ma("MULTIPLY_ADD", f, 2.2, -.9), col, (.055, .032, .022))
    if kind in ("petals", "few"):
        vo = nt.nodes.new("ShaderNodeTexVoronoi")
        vo.inputs["Scale"].default_value = 1.
        nt.links.new(vec(mul(u, 58), mul(v, 32), w), vo.inputs["Vector"])
        den = noise(vec(mul(u, 7), mul(v, 3), w), 1.0, 1)
        f = ma("LESS_THAN", vo.outputs["Distance"], ma("MINIMUM", mul(ma("SUBTRACT", den, .47 if kind == "petals" else .57), 1.9), .30))
        col = mix(f, col, (.40, .41, .42))
    if kind == "bands":
        col = mix(ma("GREATER_THAN", ma("SINE", mul(v, 6.2832 * 4)), .35), col, (.16, .17, .2))
    k = nt.nodes.new("ShaderNodeClamp")
    nt.links.new(shade, k.inputs[0])
    k.inputs[1].default_value, k.inputs[2].default_value = .35, 1.2
    dim = nt.nodes.new("ShaderNodeVectorMath")
    dim.operation = "SCALE"
    nt.links.new(col, dim.inputs[0])
    nt.links.new(ma("MULTIPLY", k.outputs[0], 1.6), dim.inputs["Scale"])
    nt.links.new(dim.outputs[0], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = .9, .07
    nt.links.new(noise(vec(mul(u, 22), mul(v, 3.5), w), 1.3, 3), bp.inputs["Height"])
    nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m


def redo(h, an, old, lab, keep, first, last):
    """The same measured body, shown only while it was measured and only where no cloth covers it."""
    ob = bpy.data.objects.new(old.name + "_shown", old.data)
    h.col.objects.link(ob)
    bpy.data.objects.remove(old)
    bare(ob, keep)
    ob.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .05
    h.during(ob, 0, first, last)
    return ob


def bare(ob, keep):
    g = ob.vertex_groups.new(name="bare")
    g.add(np.flatnonzero(keep).tolist(), 1., "REPLACE")
    m = ob.modifiers.new("bare", "MASK")
    m.vertex_group = "bare"


def people(h):
    d, an = h.d, Anim(h)
    data = {p: (d[f"body_{p}_t"], d[f"body_{p}_v"].astype(float), d[f"kp_{p}"].astype(float), d[f"body_{p}_f"]) for p in ("0", "0p1", "0p2", "0p3")}
    i0 = int(np.argmin(np.abs(data["0"][0] - 33)))
    lab = labels(data["0"][1][i0], data["0"][2][i0])
    K0, V0 = data["0"][2][i0], data["0"][1][i0]
    pel = (K0[9] + K0[10]) / 2
    up = K0[69] - pel
    keep = ~np.isin(lab, ["hips", "lleg", "rleg"]) & ~((lab == "torso") & ((V0 - pel) @ up / (up @ up) < .6))
    skin = bpy.data.materials.new("bodycol")
    skin.use_nodes = True
    vc = skin.node_tree.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "col"
    b = skin.node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = .7, .05
    skin.node_tree.links.new(vc.outputs[0], b.inputs["Base Color"])
    steel = h.glow("steel", (.45, .46, .46), .12)
    steel.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .35
    base = dict(skinmat=skin, keep=keep, chest=h.mat("chest", (.36, .19, .125), .7, spec=.1), hair=h.mat("hair", (.010, .0065, .005), .75, spec=.04), steel=steel,
                black=h.mat("lacquer", (0.0045, 0.0045, 0.0055), .35, spec=.2), sleeve=.2)
    blk = cloth("c_black", (0.0050, 0.0050, 0.0065))
    L = {
        "C": dict(base, top=cloth("c_brown", (.028,.021,.021)), skirt=cloth("c_hakC", (.046,.031,.025), "plaid"),
                  obi=cloth("c_obiC", (0.0310, 0.0217, 0.0167)), collar=cloth("c_colC", (0.0112, 0.0108, 0.0128))),
        "B": dict(base, top=cloth("c_olive", (0.0465, 0.0299, 0.0135)), skirt=cloth("c_hakB", (.1, .08, .05), "stripes"),
                  obi=cloth("c_obiB", (0.0750, 0.0550, 0.0350), "stripes"), collar=cloth("c_colB", (0.0200, 0.0150, 0.0070))),
        "A": dict(base, top=cloth("c_green", (.0125, .0175, .0165)), skirt=cloth("c_hakA", (.045, .047, .037)),
                  obi=cloth("c_obiA", (.04, .042, .034)), collar=cloth("c_colA", (0.0150, 0.0190, 0.0200))),
        "D": dict(base, top=blk, skirt=cloth("c_hakD", (.041, .041, .040), "speck"), obi=cloth("c_obiD", (.04, .04, .04)), collar=blk),
        "H": dict(base, top=cloth("c_navyT", (.0075, .0105, .0225), "few"), skirt=cloth("c_navy", (.0075, .0105, .0225), "petals"),
                  obi=cloth("c_obiH", (0.0050, 0.0080, 0.0250), "bands"), collar=cloth("c_colH", (0.0040, 0.0065, 0.0225)), hero=True, sleeve=.25),
    }
    # blade: frame, tip minus hand in 960-wide pixels, pointing nearer (True) or farther
    blades = {
        "0": [(0, -95, 60, True), (10, -98, 70, True), (34, 0, 85, True), (58, -55, -128, False), (82, -40, -55, False),
              (107, -38, -55, False), (155, -8, -58, False), (180, -15, -130, False), (204, -40, -30, False), (252, 45, 95, True)],
        "0p1": [(78, 110, -40, False), (107, 140, -45, False), (155, 60, -40, False), (204, 40, -20, False), (252, 30, 60, False)],
        "0p2": [(0, -80, 10, False), (10, -100, 10, False), (58, -45, 14, True), (82, -110, 30, False), (107, -115, -102, False),
                (130, 2, -115, False), (155, 8, -75, False), (204, 66, -115, True), (252, -5, -80, False)],
        "0p3": [(0, -60, 50, True), (10, -60, 50, True), (58, 60, 40, False), (107, 130, -40, False), (123, 130, -40, False)],
    }
    for pid, who, nm, a, z in (("0", "C", "brown", 0, 263), ("0p1", "B", "olive", 78, 263), ("0p2", "H", "hero", 0, 263), ("0p3", "A", "green", 0, 123)):
        ts, V, K, F = data[pid]
        dress(h, an, who, ts, V, K, F, lab, L[who], first=a, last=z, blade=blades[pid])
        ob = bpy.data.objects[f"{nm}_0_body"]
        ob = redo(h, an, ob, lab, keep, a, z)
        if who == "H":  # shaved crown
            e, hs, hf, hu = head_frame(K[0])
            c, q = d["body_0p2_col"].copy(), (V[0] - e) @ np.stack([hs, hf, hu]).T
            c[(lab == "head") & (q[:, 2] > .03) & (np.abs(q[:, 0]) < .062) & (q[:, 1] > -.05)] = [.36, .20, .14]
            ob.data.color_attributes["col"].data.foreach_set("color", np.c_[c, np.ones(len(c))].astype(np.float32).ravel())

    # people the film shows but nobody measured: borrowed poses, put where the film has them
    def floor(t, px, py):
        M = d["cam_0"][int(t)]
        r = np.array([(px - 480) / (F2 / 2), -(py - 270) / (F2 / 2), -1.]) @ M[:3, :3].T
        return (M[:3, 3] - M[2, 3] / r[2] * r)[:2]

    def local(pid, t):
        ts, V, K, _ = data[pid]
        i = int(np.argmin(np.abs(ts - t)))
        v, k = V[i], K[i]
        pel = (k[9] + k[10]) / 2
        f = np.cross(k[9] - k[10], UP)
        a = -np.arctan2(f[1], f[0])
        R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
        o = np.array([pel[0], pel[1], v[:, 2].min()])
        return (v - o) @ R.T, (k - o) @ R.T

    def borrowed(name, who, keys, step, blade=None):
        """keys: frame, whose pose, at which frame, hips above this film pixel of the floor, heading, pitch (90 = face down)."""
        kt = [k[0] for k in keys]
        P = [local(k[1], k[2]) for k in keys]
        ts = np.unique(np.r_[np.arange(kt[0], kt[-1] + 1, step), kt])
        xy = np.array([floor(k[0], k[3], k[4]) for k in keys])
        V, K, X = [], [], []
        for t in ts:
            j = min(int(np.searchsorted(kt, t, "right")) - 1, len(keys) - 2)
            w = (t - kt[j]) / (kt[j + 1] - kt[j])
            w = w * w * (3 - 2 * w)
            V.append((1 - w) * P[j][0] + w * P[j + 1][0])
            K.append((1 - w) * P[j][1] + w * P[j + 1][1])
            hd, pt = (np.radians((1 - w) * keys[j][i] + w * keys[j + 1][i]) for i in (5, 6))
            c, s, cp, sn = np.cos(hd), np.sin(hd), np.cos(pt), np.sin(pt)
            M = np.eye(4)
            M[:3, :3] = R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ np.array([[cp, 0, sn], [0, 1, 0], [-sn, 0, cp]])
            M[:2, 3] = (1 - w) * xy[j] + w * xy[j + 1] - (R @ np.array([0, 0, .9 * sn]))[:2]
            M[2, 3] = -np.percentile(V[-1] @ R.T[:, 2], .5) - (.34 if who == "D" else .17) * max(0, sn) ** 2
            X.append(M)
        col = d["body_0p1_col" if who == "B" else "body_0p3_col"].copy()
        if who == "D":
            col[np.abs(col - np.array([.0085, .0135, .014])).max(1) < 1e-4] = [.005, .005, .0065]
        dress(h, an, name, ts, V, K, data["0"][3], lab, L[who], X=X, first=int(ts[0]), last=int(ts[-1]), blade=blade, recol=col)

    borrowed("B0", "B", [(40, "0p1", 190, 330, 505, 70, 0), (58, "0p1", 190, 278, 524, 60, 0), (77, "0p1", 81, 245, 530, 70, 0)], 4,
             [(40, 90, -60, False), (58, 45, -75, False), (77, 110, -40, False)])
    borrowed("A1", "A", [(124, "0p3", 120, 165, 492, 60, 0), (155, "0p3", 111, 200, 480, 60, 0), (180, "0p3", 57, 381, 478, 75, 0),
                         (204, "0p1", 252, 12, 503, -35, 6), (235, "0p1", 204, 30, 505, 0, 14), (248, "0p1", 130, 125, 516, -4, 92),
                         (263, "0p1", 130, 125, 516, -4, 92)], 4)
    borrowed("D0", "D", [(0, "0", 57, 368, 480, 25, 14), (10, "0", 57, 378, 480, 20, 14), (34, "0", 33, 862, 498, 50, 0),
                         (46, "0", 60, 1010, 500, 80, 0), (58, "0", 60, 1110, 500, 80, 0), (80, "0", 108, 915, 500, 165, 0), (155, "0", 156, 928, 500, 165, 0),
                         (180, "0", 180, 655, 498, 150, 0), (204, "0", 180, 243, 478, 130, -8), (220, "0", 180, 170, 480, -60, 0),
                         (235, "0", 180, 130, 480, -20, 10), (250, "0", 120, 72, 468, 25, 52), (263, "0", 120, 72, 468, 25, 52)], 4,
             [(0, 150, 50, True), (10, 150, 58, True), (34, 80, 60, True), (80, -70, -20, False), (155, -70, -20, False),
              (204, -60, 60, False), (263, 60, 10, False)])


# ---------------------------------------------------------------- the street
class Wall:
    """A vertical wall through two floor points; things on it are given in pixels of the (1920 wide) film picture."""

    def __init__(self, h, p, q, out=0.):
        self.M = h.d["cam_0"][130]
        p, q = np.array(p, float), np.array(q, float)
        self.u = unit(q - p)
        self.n = np.array([self.u[1], -self.u[0]])  # towards the camera
        self.p = p + out * self.n
        self.parts = {}

    def at(self, px, py):
        r = np.array([(px - 960) / F2, -(py - 540) / F2, -1.]) @ self.M[:3, :3].T
        T = self.M[:3, 3]
        X = T + ((self.p - T[:2]) @ self.n) / (r[:2] @ self.n) * r
        return (X[:2] - self.p) @ self.u, X[2]

    def m(self, mat, u0, u1, z0, z1, a=0., b=.04, slope=0.):
        """Box in metres: along the wall, height, from a to b out of it."""
        self.parts.setdefault(mat.name, []).append((u0, u1, z0, z1, a, b, slope))

    def px(self, mat, x0, x1, y0, y1, a=0., b=.04, ref=None, slope=0.):
        ref = (x0 + x1) / 2 if ref is None else ref
        self.m(mat, self.at(x0, y0)[0], self.at(x1, y0)[0], self.at(ref, y1)[1], self.at(ref, y0)[1], a, b, slope)

    def build(self, h, name):
        for mat, it in self.parts.items():
            V, F = [], []
            for u0, u1, z0, z1, a, b, sl in it:
                k = len(V)
                for z, e in ((z0, sl), (z1, 0.)):
                    for u, o in ((u0, a), (u1, a), (u1, b + e), (u0, b + e)):
                        V.append((*(self.p + u * self.u + o * self.n), z))
                F += [(k, k + 1, k + 2, k + 3), (k + 4, k + 7, k + 6, k + 5)]
                F += [(k + i, k + 4 + i, k + 4 + (i + 1) % 4, k + (i + 1) % 4) for i in range(4)]
            h.mesh(f"{name}_{mat}", V, F, bpy.data.materials[mat])


def tiles(h, name, p, q, depth, z0, z1, mat, step=.27):
    """A tiled roof strip: lower edge p-q at z0, rising to z1 over `depth` behind it. Round ribs down the slope."""
    p, q = np.array(p, float), np.array(q, float)
    u = unit(q - p)
    n = np.array([-u[1], u[0]]) * depth
    L = np.linalg.norm(q - p)
    cols = int(L / step * 8) + 1
    rows = max(3, int(np.hypot(depth, z1 - z0) / .22))
    V = []
    for i in range(rows * 2):
        s = (i // 2 + i % 2) / rows
        for j in range(cols):
            x = L * j / (cols - 1)
            rib = .05 * max(0, np.cos(2 * np.pi * x / step)) ** .6
            V.append((*(p + u * x + n * s), z0 + (z1 - z0) * s + rib + (.028 if i % 2 == 0 else 0.)))
    h.mesh(name, V, grid_faces(rows * 2, cols), mat)
    a = [(*p, z0 - .1), (*q, z0 - .1), (*(q + n), z1 - .1), (*(p + n), z1 - .1), (*p, z0 + .02), (*q, z0 + .02), (*(q + n), z1), (*(p + n), z1)]
    h.mesh(name + "_under", a, [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], h.mats["wood"])


def leaves(h, name, P, D, size, mat, rng, w=.3):
    """One small blade per point P, growing along D."""
    n = len(P)
    D = unit(D + rng.normal(0, .25, (n, 3)))
    S = unit(np.cross(D, rng.normal(size=(n, 3)))) * w
    s = (size * rng.uniform(.6, 1.3, n))[:, None]
    V = np.stack([P, P + s * (.5 * D + .5 * S), P + s * D, P + s * (.5 * D - .5 * S)], 1).reshape(-1, 3)
    return h.mesh(name, V, np.arange(4 * n).reshape(-1, 4), mat)


def ground(h):
    gr = bpy.data.materials.new("ground")
    gr.use_nodes = True
    nt = gr.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = .95, .1
    tc = nt.nodes.new("ShaderNodeTexCoord")

    def noise(scale, det=6, sc=(1, 1, 1)):
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = sc
        nn = nt.nodes.new("ShaderNodeTexNoise")
        nn.inputs["Scale"].default_value, nn.inputs["Detail"].default_value = scale, det
        nt.links.new(tc.outputs["Object"], mp.inputs[0])
        nt.links.new(mp.outputs[0], nn.inputs["Vector"])
        return nn.outputs[0]

    def ramp(x, stops):
        r = nt.nodes.new("ShaderNodeValToRGB")
        el = r.color_ramp.elements
        while len(el) < len(stops):
            el.new(.5)
        for i, (p, c) in enumerate(stops):
            el[i].position = p
            el[i].color = (*c, 1)
        nt.links.new(x, r.inputs[0])
        return r.outputs[0]

    def muladd(x, a, c):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = "MULTIPLY_ADD"
        nt.links.new(x, n.inputs[0])
        n.inputs[1].default_value = a
        if isinstance(c, float):
            n.inputs[2].default_value = c
        else:
            nt.links.new(c, n.inputs[2])
        return n.outputs[0]

    sx = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sx.inputs[0])
    far = muladd(sx.outputs[1], 1 / 30, muladd(noise(.5, 4), .12, -.06))
    beige, orange, pale = (.51, .43, .325), (.475, .325, .22), (.36, .33, .285)
    base = ramp(far, [(.36, beige), (.43, orange), (.54, orange), (.6, pale)])
    spk = ramp(noise(60, 9, (1, .5, 1)), [(.36, (.34, .30, .25)), (.48, (.95, .94, .92)), (.68, (1.1, 1.1, 1.1))])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    mx.inputs[0].default_value = 1
    nt.links.new(base, mx.inputs[6])
    nt.links.new(spk, mx.inputs[7])
    worn = ramp(noise(1.1, 9, (.8, 1.2, 1)), [(.34, (.80, .77, .72)), (.47, (.97, .97, .97)), (.7, (1.06, 1.05, 1.03))])
    m2 = nt.nodes.new("ShaderNodeMix")
    m2.data_type, m2.blend_type = "RGBA", "MULTIPLY"
    m2.inputs[0].default_value = 1
    nt.links.new(mx.outputs[2], m2.inputs[6])
    nt.links.new(worn, m2.inputs[7])
    nt.links.new(m2.outputs[2], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = .5, .03
    nt.links.new(noise(14, 8), bp.inputs["Height"])
    nt.links.new(bp.outputs[0], b.inputs["Normal"])
    h.mesh("ground", [(-60, -10, 0), (60, -10, 0), (60, 80, 0), (-60, 80, 0)], [(0, 1, 2, 3)], gr)


def street(h):
    rng = np.random.default_rng(3)
    wood = h.mat("wood", (0.0052, 0.0036, 0.0028), .75, spec=.06, noise=.35, scale=9)
    woodL = h.mat("woodL", (0.0275, 0.0187, 0.0149), .75, spec=.06, noise=.35, scale=9)
    woodR = h.mat("woodR", (0.0372, 0.0276, 0.0222), .75, spec=.06, noise=.3, scale=9)
    pan = h.mat("panelL", (.18, .10, .064), .8, spec=.06, noise=.45, scale=5)
    panR = h.mat("panelR", (.015, .011, .0085), .8, spec=.06, noise=.35, scale=5)
    panB = h.mat("panelB", (.056, .037, .029), .8, spec=.06, noise=.35, scale=5)
    pl = h.mat("plaster", (0.7600, 0.7000, 0.5500), .9, spec=.06, noise=.06, scale=3)
    plR = h.mat("plasterR", (0.1518, 0.1200, 0.0792), .9, spec=.06, noise=.10, scale=2)
    plD = h.mat("plasterD", (0.1200, 0.1080, 0.0780), .9, spec=.06, noise=.1, scale=2)
    stone = h.mat("stone", (0.4500, 0.3445, 0.2300), .9, noise=.2, scale=6)
    dark = h.mat("dark", (.006, .005, .005), .9, spec=.06)
    tile = h.mat("tile", (0.1035, 0.1125, 0.1215), .6, spec=.06, noise=.4, scale=7)
    tileD = h.mat("tileD", (0.0250, 0.0235, 0.0225), .7, spec=.06, noise=.4, scale=7)
    joint = h.mat("joint", (.09, .08, .06))

    C0, LE, RE = np.array([.26, 18.8]), np.array([-2.55, 21.3]), np.array([2.75, 19.85])
    # ---- left face, running back to the left
    W = Wall(h, LE, C0)
    W.m(pl, 0, np.linalg.norm(C0 - LE), .5, 6.5, -.15, 0)
    W.px(woodL, 484, 1030, 378, 392, 0, .1, ref=490)
    W.px(pan, 490, 1015, 390, 668, -.1, .02, ref=490)
    W.px(woodL, 490, 1015, 664, 694, 0, .05, ref=490)
    W.px(stone, 440, 1030, 690, 830, 0, .08, ref=490, slope=.1)
    for x, w in ((497, 15), (645, 18), (829, 18), (1012, 30)):
        W.px(woodL, x - w / 2, x + w / 2, 370, 690, 0, .07)
    for x in (535, 571, 606, 690, 740, 780, 868, 905, 943, 978):
        W.px(woodL, x - 4, x + 4, 380, 690, 0, .045)
    for y in (400, 455, 508, 561, 614, 664):
        W.px(woodL, 492, 1015, y - 3.5, y + 3.5, 0, .035, ref=500)
    W.px(woodL, 483, 506, -300, 385, 0, .07)
    W.px(woodL, 500, 1015, 145, 198, 0, .06, ref=530)
    W.px(woodL, 829, 843, -300, 365, 0, .06)
    W.px(wood, 868, 984, 180, 197, 0, .1)  # louvred window
    W.px(wood, 876, 889, 185, 350, 0, .08)
    W.px(wood, 962, 972, 185, 345, 0, .08)
    for y in (212, 240, 268, 296, 322):
        W.px(woodL, 885, 966, y - 7, y + 7, 0, .05)
    W.build(h, "L")
    # ---- lattice bay sticking out
    Y = Wall(h, LE, C0, .54)
    u0, u1, zt, zb = Y.at(567, 0)[0], Y.at(752, 0)[0], Y.at(660, 78)[1], Y.at(660, 335)[1]
    Y.m(dark, u1 - .05, u1 - .02, zb, zt, -.54, 0)
    Y.m(wood, u1 - .03, u1, zb - .02, zt, -.5, -.06)
    Y.m(h.glow("shoji", (.24, .21, .175), .5), u0 + .05, u1 - .06, zb + .1, zt, -.05, -.02)
    Y.m(woodL, u0, u1, zb, zb + .17, -.5, .03)
    Y.m(woodL, u0, u1, zt - .1, zt + .02, -.5, .03)
    for u in (u0 + .03, u1 - .04):
        Y.m(woodL, u - .04, u + .04, zb - .13, zt, -.08, .03)
    for u in np.linspace(u0 + .07, u1 - .08, 16)[1:-1]:
        Y.m(wood, u - .017, u + .017, zb + .1, zt, -.018, -.005)
    for s in (.42, .5):
        zz = zt + (zb + .17 - zt) * s
        Y.m(wood, u0, u1, zz - .015, zz + .015, -.018, -.003)
    Y.build(h, "bay")
    e0, e1 = (Y.p + u * Y.u + .3 * Y.n for u in (u0 - .3, u1 + .35))
    tiles(h, "bayroof", e0, e1, .9, zt + .06, zt + .62, tileD, .17)
    # ---- right face, in the shade of the eaves
    R = Wall(h, C0, RE)
    R.m(dark, 0, R.at(1475, 0)[0], .3, 6.5, -.12, -.02)
    R.px(plR, 1058, 1338, -200, 82, -.02, .01)
    R.px(plR, 1058, 1385, 152, 357, -.02, .01)
    R.px(plR, 1398, 1472, 95, 303, -.02, .01)
    R.px(wood, 1030, 1480, 86, 152, 0, .08, ref=1200)
    R.px(wood, 1016, 1058, -300, 700, 0, .1)
    R.px(wood, 1338, 1480, -300, 90, 0, .06)
    R.px(wood, 1384, 1399, 90, 700, 0, .08)
    R.px(wood, 1472, 1512, -300, 780, 0, .12)
    R.px(wood, 1000, 1480, 354, 372, 0, .12, ref=1030)
    R.px(panR, 1040, 1475, 372, 680, -.02, .015, ref=1100)
    for x in (1058, 1176, 1262, 1365, 1440):
        R.px(wood, x - 6, x + 6, 372, 680, 0, .04)
    for y in (392, 448, 506, 562, 618):
        R.px(wood, 1040, 1475, y - 3, y + 3, 0, .032, ref=1100)
    R.px(wood, 1030, 1478, 672, 704, 0, .06, ref=1100)
    R.px(stone, 1016, 1398, 702, 830, 0, .1, ref=1100)
    R.build(h, "R")
    # gate recess with a half open door
    g0, g1 = R.p + R.at(1490, 0)[0] * R.u, np.array([3.02, 16.75])
    G = Wall(h, g0 - .9 * R.n, g0 - .9 * R.n + 2.2 * R.u)
    G.m(dark, -.3, 2.6, 0, 6, -.1, 0)
    G.px(panR, 1588, 1700, 60, 800, 0, .05)
    for x in (1590, 1625, 1660):
        G.px(wood, x - 4, x + 4, 60, 800, 0, .08)
    for y in (240, 480, 660):
        G.px(wood, 1588, 1700, y - 10, y + 10, 0, .09)
    G.build(h, "gate")
    s0 = RE + [.3, 1.2]
    S = Wall(h, s0, g1)
    S.m(h.mat("gateplank", (.022, .013, .010), .85, noise=.4, scale=6, spec=.05), 0, np.linalg.norm(g1 - s0), 0, 6, -.1, 0)
    S.m(dark, 0, 2.1, 0, 6, 0, .02)
    for q in (2.1, 2.75, 3.4):
        S.m(wood, q, q + .05, 0, 6, 0, .02)
    for z in (.8, 1.6, 2.5):
        S.m(dark, 2.1, 3.1, z, z + .07, 0, .04)
    S.build(h, "side")
    # ---- right block, nearer
    b0, b1 = np.array([3.0, 16.6]), np.array([3.8, 15.5])
    far = b0 + 8 * unit(b1 - b0)
    Q = Wall(h, b0, far)
    batten = h.mat("batten", (.014, .010, .008), .8, spec=.06)
    Q.m(pl, 0, 8, .5, 6.5, -.15, 0)
    Q.px(woodR, 1664, 1700, -300, 720, 0, .09)
    z2 = Q.at(1700, 75)[1]
    Q.m(woodR, 0, 8, z2, z2 + .34, 0, .07)
    zr = Q.at(1700, 325)[1]
    Q.m(woodR, -.12, 8, zr + .02, zr + .05, 0, .14)
    Q.m(batten, -.1, 8, zr - .06, zr + .02, 0, .1)
    zs = Q.at(1700, 692)[1]
    Q.m(panB, 0, 8, zs, zr, -.1, .02)
    Q.m(h.mat("sillQ", (.085, .055, .040), .8, noise=.3, scale=6, spec=.06), 0, 8, zs - .11, zs + .01, 0, .05)
    Q.m(h.mat("stoneQ", (.235, .205, .150), .9, noise=.2, scale=6, spec=.06), -.05, 8, -.1, zs - .12, 0, .16, .16)
    us = [Q.at(x, 400)[0] for x in (1703, 1762, 1822, 1886)]
    us += [us[-1] + .24 * i for i in range(1, 24)]
    for i, u in enumerate(us):
        Q.m(batten, u - .02, u + .02, zs, zr, 0, .05)
        if i % 2 == 1:
            Q.m(joint, u - .005, u + .005, 0, zs - .13, .1, .166, .14)
    for s in np.linspace(0, 1, 7)[1:-1]:
        Q.m(batten, 0, 8, zs + s * (zr - zs) - .015, zs + s * (zr - zs) + .015, 0, .035)
    Q.px(wood, 1738, 1870, 102, 120, 0, .1)
    Q.px(wood, 1752, 1766, 105, 300, 0, .08)
    Q.px(wood, 1752, 1900, 248, 266, 0, .07, ref=1760)
    for y in (140, 172, 204, 236):
        Q.px(woodR, 1764, 1870, y - 7, y + 7, 0, .05)
    Q.build(h, "Q")
    Z = Wall(h, b0, far, .4)
    a0 = Z.at(1857, 0)[0]
    a1 = a0 + 1.3
    t0, t1 = Z.at(1880, 250)[1], Z.at(1880, -120)[1]
    Z.m(dark, a0 + .03, a1, t0, t1, -.4, -.06)
    Z.m(woodR, a0, a1, t0, t0 + .16, -.4, .02)
    for u in np.linspace(a0 + .03, a1 - .03, 18):
        Z.m(wood, u - .016, u + .016, t0, t1, -.05, 0)
    Z.m(woodR, a0, a0 + .07, t0 - .14, t1, -.4, .03)
    Z.build(h, "bayQ")
    # ---- eaves above the picture: they shade the right face
    h.boxes("upper", [(.6, 19.6, 4.3, 9, 24, 7)], wood)
    tiles(h, "eaveR", C0 + [-.5, -1.0], RE + [.6, -1.1], 2.6, 4.12, 5.3, tileD)
    tiles(h, "eaveL", LE + [-.9, -.2], C0 + [-.5, -1.0], 2.2, 4.45, 5.6, tileD)
    tiles(h, "eaveQ", b0 + [-.8, -.4], far + [-.8, -.4], 2.4, 4.3, 5.5, tileD)
    # gable board at the far left corner, and the house's side behind it
    E = Wall(h, LE + [-2, 0], LE)
    c = [E.at(*p) for p in ((400, 215), (405, 252), (487, 188), (487, 112))]
    V = [(*(E.p + u * E.u + o * E.n), z) for o in (0, .12) for u, z in c]
    h.mesh("barge", V, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (1, 5, 6, 2), (0, 4, 5, 1)], h.mat("barge", (0.0800, 0.0384, 0.0240), .8, spec=.06, noise=.3, scale=6))
    x, y = LE
    h.mesh("sideeave", [(x - .62, y, 3.12), (x + .05, y, 3.75), (x + .05, y + 5, 3.75), (x - .62, y + 5, 3.12)], [(0, 1, 2, 3)], tile)
    h.boxes("sidewall", [(x, y, 0, x + .15, y + 6, 6)], plD)
    # ---- kerb in front of the house
    M = h.d["cam_0"][130]

    def fl(px, py, z=0.):
        r = np.array([(px - 960) / F2, -(py - 540) / F2, -1.]) @ M[:3, :3].T
        return (M[:3, 3] + (z - M[2, 3]) / r[2] * r)[:2]

    k = [fl(740, 786, .1), fl(1180, 805, .1), fl(1640, 826, .1), np.array([3.2, 17]), np.array([3.2, 20.5]), np.array([0, 20])]
    n = len(k)
    h.mesh("kerb", [(*p, 0) for p in k] + [(*p, .1) for p in k], [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)],
           h.mat("kerb", (0.3990, 0.3610, 0.2850), .9, noise=.2, scale=5))
    ground(h)
    # ---- street lantern
    D = 19.2
    cx = (230 - 960) / F2 * D
    blk = h.mat("lantern", (0.012, 0.013, 0.0135), .55, spec=.06, noise=.5, scale=8)

    def Z0(y):
        return max(0., .92 + (618 - y) / F2 * D)

    yaw = np.radians(14) + np.pi / 4

    def co(j, r, z):
        a = yaw + j * np.pi / 2
        return (cx + r * np.cos(a), D + r * np.sin(a), z)

    prof = [(808, 268), (796, 268), (795, 250), (770, 222), (735, 188), (690, 160), (640, 139), (585, 123), (545, 112), (544, 124), (528, 124), (527, 60)]
    V = [co(j, w / F2 * D * .61, Z0(y)) for y, w in prof for j in range(4)]
    h.mesh("lantern", V, [(4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j) for i in range(len(prof) - 1) for j in range(4)], blk)
    L = []
    mid = lambda p, q, s: tuple(np.array(p) * (1 - s) + np.array(q) * s)  # noqa: E731
    for j in range(4):
        L += [[co(j, .24, Z0(530)), co(j, .31, Z0(450))], [co(j, .24, Z0(528)), co(j + 1, .24, Z0(528))], [co(j, .31, Z0(450)), co(j + 1, .31, Z0(450))],
              [mid(co(j, .24, Z0(530)), co(j + 1, .24, Z0(530)), .5), mid(co(j, .31, Z0(450)), co(j + 1, .31, Z0(450)), .5)],
              [co(j, .275, Z0(490)), co(j + 1, .275, Z0(490))]]
        L += [[mid(co(j, r, z), co(j + 1, r, z), s) for r, z in ((.42, Z0(440)), (.17, Z0(412)))] for s in (0, .25, .5, .75)]
    h.tube("lantern_frame", L, .015, blk)
    V = [co(j, r, z) for r, z in ((.21, Z0(530)), (.28, Z0(450)), (.42, Z0(442)), (.17, Z0(414))) for j in range(4)]
    side = [(j, (j + 1) % 4, 4 + (j + 1) % 4, 4 + j) for j in range(4)]
    h.mesh("paper", V[:8], side, h.mat("paper", (.5, .52, .5)))
    h.mesh("lantern_roof", V[8:], [(0, 1, 2, 3), (4, 5, 6, 7)] + side, blk)
    yard(h, rng, fl, wood, tile)


def yard(h, rng, fl, wood, tile):
    """Behind, to the left; most of what the turned camera sees."""
    wall = h.glow("backwall", (.50, .44, .35), .16)
    white = h.mat("storehouse", (0.7260, 0.7260, 0.6600), .9, noise=.08, scale=.8)
    slate = h.mat("slate", (.085, .10, .095), .8, noise=.3, scale=3)
    wh = h.mat("grid", (.55, .54, .48), .9)
    old = h.mat("oldwood", (0.1080, 0.0882, 0.0720), .85, noise=.4, scale=6)
    yb = 27.
    h.boxes("backwall", [(-34, yb, 0, 1, yb + .4, 2.95)], wall)
    tiles(h, "backroof", (-34, yb - .5), (-5.25, yb - .5), 1.0, 2.72, 3.25, tile)
    tiles(h, "backroof2", (-4.95, yb - 1.0), (1, yb - 1.0), 1.4, 2.82, 3.6, tile)
    lines = []
    for x0 in (-6.9, -11.4, -16., -21., -26):  # diagonal white grid on dark slate
        w, z0, z1 = 1.55, 1.25, 2.4
        h.boxes(f"slate{x0}", [(x0, yb - .05, z0, x0 + w, yb, z1)], slate)
        for s in (1, -1):
            for q in np.arange(-1.3, 3, .42):
                a, b = max(0, -q), min(z1 - z0, w - q)
                if b - a > .05:
                    lines.append([(x0 + (q + t if s > 0 else w - q - t), yb - .06, z0 + t) for t in (a, b)])
        h.boxes(f"fr{x0}", [(x0 - .1, yb - .09, z1, x0 + w + .1, yb, z1 + .12), (x0 - .1, yb - .09, z0 - .1, x0 + w + .1, yb, z0),
                            (x0 - .1, yb - .09, z0, x0, yb, z1), (x0 + w, yb - .09, z0, x0 + w + .1, yb, z1)], wh)
    h.tube("grid", lines, .028, wh)
    h.boxes("storehouse", [(-34, 34, 0, -8.5, 40, 9.5), ], white)
    h.boxes("storehouse2", [(-8.0, 36, 0, 2, 42, 7.4)], h.glow("storehouse2", (.75, .74, .65), .33))
    h.boxes("mould", [(-34, 33.85, 5.5, -8.4, 34, 5.7), (-34, 33.85, 7.2, -8.4, 34, 7.45), (-8, 35.8, 5.2, 2, 36, 5.4), (-8, 35.8, 6.0, 2, 36, 6.2)], wh)
    h.boxes("storewin", [(x, 33.9, 3.9, x + .9, 34.05, 5.0) for x in (-12, -17, -22, -27)], wood)
    tiles(h, "storeroof", (-34.5, 33.2), (-7.9, 33.2), 4, 9.3, 11.3, tile, .4)
    tiles(h, "storeroof2", (-8.4, 35.2), (2.5, 35.2), 4, 7.1, 9.0, tile, .4)
    h.boxes("fence", [(-34, 25.4, .62, -4.3, 25.6, .76), (-34, 25.45, .1, -4.3, 25.55, .6)] +
            [(x, 25.36, 0, x + .12, 25.62, .8) for x in np.arange(-34, -4.2, 1.1)], old)
    h.boxes("boards", [(-3.95, 22.6, 0, -3.6, 22.7, .95), (-3.2, 22, 0, -2.85, 22.3, 1.0)], old)
    for x, y in ((-5.75, 25.0), (-9.5, 24.8), (-10.4, 25.1), (-15, 24.9)):
        ring = np.linspace(0, 2 * np.pi, 21)
        V = [(x + r * np.cos(a), y + r * np.sin(a), z) for z, r in ((.6, .30), (.85, .37), (1.1, .39), (1.35, .37), (1.5, .33)) for a in ring]
        h.mesh("barrel", V, [tuple(f) for f in grid_faces(5, 21)] + [tuple(range(84, 104))], old)
        h.tube("hoop", [[(x + .385 * np.cos(a), y + .385 * np.sin(a), z) for a in ring] for z in (.8, 1.35)], .018, wood)
        h.boxes("stand", [(x - .4, y - .35, 0, x + .4, y + .35, .6)], old)
    wil = h.mat("willow", (0.1520, 0.2040, 0.0420), .7, noise=.4, scale=2)
    bark = h.mat("bark", (.05, .04, .03), .9, spec=.06, noise=.4, scale=8)
    for q, (x, y, ns, top) in enumerate(((-3.7, 24.5, 330, 5.6), (-11.5, 24, 330, 6.2), (-18., 25.5, 330, 6.))):
        P, Dv = [], []
        for _ in range(ns):
            a, r = rng.uniform(0, 6.28), 1.5 * np.sqrt(rng.uniform()) * (.6 if q == 0 else 1.2)
            z1 = top - r * r * .35 + rng.uniform(-.5, .3)
            t = np.arange(rng.uniform(1.9, 3.4) + (.55 if q == 0 else 0), z1, .055)
            sway = rng.normal(0, .05, 2)
            P.append(np.stack([x + r * np.cos(a) + sway[0] * (z1 - t), y + r * np.sin(a) + sway[1] * (z1 - t), t], 1))
            Dv.append(np.tile([0, 0, -1.], (len(t), 1)) + rng.normal(0, .35, (len(t), 3)))
        leaves(h, f"willow{q}", np.concatenate(P), np.concatenate(Dv), .13, wil, rng, .16)
        if q:
            h.tube(f"trunk{q}", [(x + .2, y + .3, 0), (x + .1, y + .2, 2.4), (x, y, top - .3)], .13, bark)
    # dark evergreen branch near the camera, top left
    ev = h.mat("evergreen", (0.0050, 0.0095, 0.0032), .5, spec=.06, noise=.5, scale=5)
    P, Dv = [], []
    for q in range(3000):
        px, py = (rng.uniform(-900, 200), rng.uniform(-900, 190)) if q < 2000 else (rng.uniform(-120, 215), rng.uniform(-150, 230))
        if px + .95 * py > 145 + 25 * np.sin(px / 17.) or (px + 420) ** 2 + (py + 330) ** 2 > 800 ** 2:
            continue
        dd = 12 + rng.uniform(-1.2, 1.2)
        c = np.array([(px - 960) / F2 * dd, dd, .92 + (618 - py) / F2 * dd])
        dr = unit(np.array([.7, rng.normal(0, .5), -.55 + rng.normal(0, .25)]))
        for t in np.repeat(np.linspace(0, .2, 12), 3):
            P.append(c + dr * t + rng.normal(0, .014, 3))
            Dv.append(dr + rng.normal(0, .6, 3))
    leaves(h, "evergreen", np.array(P), np.array(Dv), .09, ev, rng, .34)
    h.tube("evtrunk", [(-4.6, 12.2, 0), (-4.5, 12.1, 2.), (-4.2, 12, 4.5)], .14, bark)
    P = []  # weeds at the foot of the wall
    for _ in range(2600):
        px = rng.uniform(465, 745)
        hgt = (.5 + .5 * np.sin(px / 23.)) * (1.25 if px < 600 else .8)
        if rng.uniform() < .25 + .75 * hgt:
            P.append((*fl(px, 788 + rng.uniform(-4, 6)), rng.uniform(0, .16 * hgt + .02)))
    leaves(h, "weeds", np.array(P), np.tile([0, 0, 1.], (len(P), 1)) + rng.normal(0, .45, (len(P), 3)), .10,
           h.mat("weeds", (0.0800, 0.1240, 0.0360), .8, noise=.4, scale=9), rng, .22)


def light(h):
    w = bpy.data.worlds.new("W")
    h.sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.86, .93, 1, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.2
    for nm, rot, e, ang, c in (("key", (38, 0, -28), 2.75, 35, (1, .96, .88)), ("fill", (62, 0, 40), .6, 60, (.9, .95, 1))):
        li = bpy.data.lights.new(nm, "SUN")
        li.energy, li.angle, li.color = e, np.radians(ang), c
        ob = bpy.data.objects.new(nm, li)
        ob.rotation_euler = [np.radians(r) for r in rot]
        h.col.objects.link(ob)
    h.sc.view_settings.view_transform = "Standard"
    cd = h.cams[0].data
    cd.dof.use_dof = True
    cd.dof.focus_distance, cd.dof.aperture_fstop = 10.5, 2.8
    h.sc.eevee.use_raytracing = True


def build(h):
    light(h)
    street(h)
    people(h)
