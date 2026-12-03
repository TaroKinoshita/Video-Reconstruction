import bpy
import numpy as np
from mathutils import Quaternion, Vector

CAM = [(9, (-0.3577, -10.1767, -1.9919), (0.45567, 0.89014, -0.00317, 0.00243)),
       (55, (-0.3842, -9.8967, -2.0098), (0.5396, 0.84191, -0.00287, 0.00253)),
       (101, (-0.3886, -9.1995, -1.9738), (0.56953, 0.82195, -0.0057, 0.00034)),
       (146, (-0.3999, -8.4009, -1.9398), (0.57638, 0.81707, -0.013, -0.00433)),
       (192, (-0.4166, -7.5816, -1.909), (0.56587, 0.82407, -0.0246, -0.01003)),
       (238, (-0.4295, -6.8253, -1.8853), (0.55401, 0.83155, -0.03582, -0.01738))]


def lin(r, g, b):
    return tuple(((c / 255 + .055) / 1.055) ** 2.4 if c > 10 else c / 3294 for c in (r, g, b))


def hermite(ts, V, t):
    """Smooth curve through keys, straight beyond the ends."""
    ts, V = np.asarray(ts, float), np.asarray(V, float)
    d = np.diff(V, axis=0) / np.diff(ts)[:, None]
    m = np.concatenate([d[:1], (d[1:] + d[:-1]) / 2, d[-1:]])
    if t <= ts[0]:
        return V[0] + m[0] * (t - ts[0])
    if t >= ts[-1]:
        return V[-1] + m[-1] * (t - ts[-1])
    i = int(np.searchsorted(ts, t, side="right")) - 1
    w = ts[i + 1] - ts[i]
    s = (t - ts[i]) / w
    return ((2 * s**3 - 3 * s**2 + 1) * V[i] + (s**3 - 2 * s**2 + s) * w * m[i] + (3 * s**2 - 2 * s**3) * V[i + 1]
            + (s**3 - s**2) * w * m[i + 1])


# ---------------------------------------------------------------- materials
def stone(h, name, cols, scale=48, dark=.5, stain=.35, bump=.6, streak=True):
    """Pebbledash: every pebble its own colour, dark mortar, stains running down."""
    m = h.mat(name, cols[1], .9)
    nt = m.node_tree
    N, L, b = nt.nodes.new, nt.links.new, nt.nodes["Principled BSDF"]
    tc = N("ShaderNodeTexCoord")
    v, e = N("ShaderNodeTexVoronoi"), N("ShaderNodeTexVoronoi")
    e.feature = "DISTANCE_TO_EDGE"
    for q in (v, e):
        q.inputs["Scale"].default_value = scale
        L(tc.outputs["Object"], q.inputs["Vector"])
    sp = N("ShaderNodeSeparateColor")
    L(v.outputs["Color"], sp.inputs[0])
    r = N("ShaderNodeValToRGB")
    r.color_ramp.interpolation = "CONSTANT"
    for i, (p, c) in enumerate(zip((0, .25, .55, .8, .93), cols)):
        el = r.color_ramp.elements[i] if i < 2 else r.color_ramp.elements.new(p)
        el.position, el.color = p, (*c, 1)
    L(sp.outputs[0], r.inputs["Fac"])
    mr = N("ShaderNodeMapRange")
    mr.inputs["From Max"].default_value = .12
    mr.inputs["To Min"].default_value = dark
    L(e.outputs["Distance"], mr.inputs["Value"])
    mp = N("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (.8, .8, .3 if streak else 1.6)
    no = N("ShaderNodeTexNoise")
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 1.5, 6
    L(tc.outputs["Object"], mp.inputs["Vector"])
    L(mp.outputs["Vector"], no.inputs["Vector"])
    sr = N("ShaderNodeMapRange")
    sr.inputs["From Min"].default_value, sr.inputs["From Max"].default_value = .35, .6
    sr.inputs["To Min"].default_value, sr.inputs["To Max"].default_value = 1 - stain, 1.08
    L(no.outputs["Fac"], sr.inputs["Value"])
    mu = N("ShaderNodeMath")
    mu.operation = "MULTIPLY"
    L(mr.outputs["Result"], mu.inputs[0])
    L(sr.outputs["Result"], mu.inputs[1])
    sc = N("ShaderNodeVectorMath")
    sc.operation = "SCALE"
    L(r.outputs["Color"], sc.inputs[0])
    L(mu.outputs[0], sc.inputs["Scale"])
    L(sc.outputs["Vector"], b.inputs["Base Color"])
    if bump:
        bp = N("ShaderNodeBump")
        bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump, .006
        L(mr.outputs["Result"], bp.inputs["Height"])
        L(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def worn(h, name, a, c, scale=5, rough=.85, lo=.4, hi=.62, bump=.4, stretch=(1, 1, 1)):
    """Two colours mixed by blotchy noise, with bump."""
    m = h.mat(name, a, rough)
    nt = m.node_tree
    N, L, b = nt.nodes.new, nt.links.new, nt.nodes["Principled BSDF"]
    tc, mp, no, r = N("ShaderNodeTexCoord"), N("ShaderNodeMapping"), N("ShaderNodeTexNoise"), N("ShaderNodeValToRGB")
    mp.inputs["Scale"].default_value = stretch
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = scale, 10
    no.inputs["Roughness"].default_value = .65
    r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = lo, (*a, 1)
    r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = hi, (*c, 1)
    L(tc.outputs["Object"], mp.inputs["Vector"])
    L(mp.outputs["Vector"], no.inputs["Vector"])
    L(no.outputs["Fac"], r.inputs["Fac"])
    L(r.outputs["Color"], b.inputs["Base Color"])
    if bump:
        bp = N("ShaderNodeBump")
        bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump, .01
        L(no.outputs["Fac"], bp.inputs["Height"])
        L(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def vcol(h, name, rough=.55):
    m = h.mat(name, (1, 1, 1), rough)
    a = m.node_tree.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "col"
    m.node_tree.links.new(a.outputs["Color"], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    return m


# ---------------------------------------------------------------- geometry
def prism(prof, x0, x1):
    """Solid from a (y, z) outline, between x0 and x1."""
    n = len(prof)
    V = [(x, y, z) for x in (x0, x1) for y, z in prof]
    F = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    F += [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    return V, F


def slab(line, t, x0, x1):
    """A coping: top line of (y, z) points, t thick downwards."""
    return prism(list(line) + [(y, z - t) for y, z in reversed(line)], x0, x1)


def pyramid(x0, y0, x1, y1, z0, z1, ridge=.03):
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    V = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (cx - ridge, cy, z1), (cx + ridge, cy, z1),
         (x0, y0, z0 - .06), (x1, y0, z0 - .06), (x1, y1, z0 - .06), (x0, y1, z0 - .06)]
    return V, [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4), (6, 7, 1, 0), (7, 8, 2, 1), (8, 9, 3, 2), (9, 6, 0, 3),
               (9, 8, 7, 6)]


def merge(parts):
    V, F = [], []
    for v, f in parts:
        k = len(V)
        V += [tuple(map(float, p)) for p in v]
        F += [tuple(int(i) + k for i in q) for q in f]
    return V, F


def spline(P, n):
    P = np.asarray(P, float)
    return np.array([hermite(range(len(P)), P, t) for t in np.linspace(0, len(P) - 1, n)])


def pts(P):
    return [tuple(map(float, q)) for q in P]


def tube(P, r, n=14, rows=None, ref=(1, 0, 0), flat=False):
    """Closed tube along P; r = one (a, b) per point: half width along ref and across it. flat: rings stay level."""
    R = np.array([q if np.ndim(q) else (q, q) for q in r], float)
    rows = rows or 5 * len(P)
    S = spline(np.c_[np.array([np.asarray(p, float) for p in P]), R], rows)
    P, R = S[:, :3], np.maximum(S[:, 3:], .002)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    if flat:
        T[:] = (0, 0, 1)
    ref = np.asarray(ref, float)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = []
    for p, t, (a, b) in zip(P, T, R):
        u = ref - t * (ref @ t)
        u /= np.linalg.norm(u)
        w = np.cross(t, u)
        V += list(p + np.outer(np.cos(th) * a, u) + np.outer(np.sin(th) * b, w))
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(rows - 1) for j in range(n)]
    k = len(V)
    V += [P[0], P[-1]]
    F += [(k, (j + 1) % n, j) for j in range(n)] + [(k + 1, (rows - 1) * n + j, (rows - 1) * n + (j + 1) % n) for j in range(n)]
    return [tuple(v) for v in V], F


def ball(c, r, n=16):
    c, r = np.asarray(c, float), np.broadcast_to(r, 3)
    z = np.sin(np.linspace(-.98, .98, n) * np.pi / 2)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = [tuple(c + r * (np.sqrt(1 - a * a) * np.cos(t), np.sqrt(1 - a * a) * np.sin(t), a)) for a in z for t in th]
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(n - 1) for j in range(n)]
    return V, F + [tuple(range(n))[::-1], tuple((n - 1) * n + j for j in range(n))]


def smooth(ob, remesh=0, fold=0, fsize=.12):
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    if remesh:
        m = ob.modifiers.new("remesh", "REMESH")
        m.mode, m.voxel_size, m.use_smooth_shade = "VOXEL", remesh, True
        s = ob.modifiers.new("smooth", "SMOOTH")
        s.factor, s.iterations = .5, 4
    if fold:
        t = bpy.data.textures.new(ob.name + "_folds", "CLOUDS")
        t.noise_scale, t.noise_depth = fsize, 2
        d = ob.modifiers.new("folds", "DISPLACE")
        d.texture, d.strength, d.mid_level, d.texture_coords = t, fold, .5, "LOCAL"
    return ob


def ik(a, c, l1, l2, pole):
    a, c = np.asarray(a, float), np.asarray(c, float)
    d = c - a
    D = np.linalg.norm(d)
    u = d / D
    D = min(D, (l1 + l2) * .999)
    x = (l1 * l1 - l2 * l2 + D * D) / (2 * D)
    p = np.asarray(pole, float)
    p = p - u * (p @ u)
    p /= np.linalg.norm(p)
    return a + u * x + p * np.sqrt(max(l1 * l1 - x * x, 0)), a + u * D


def head(h, name, mat, female=True):
    """A head about (0,0,0) looking along -y; colours painted on the mesh."""
    n, k = 120, 90
    ph = np.linspace(.03, np.pi - .03, k)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    PH, TH = np.meshgrid(ph, th, indexing="ij")
    X, Y, Z = np.sin(PH) * np.sin(TH), -np.sin(PH) * np.cos(TH), np.cos(PH)
    g = lambda x, z, sx, sz: np.exp(-((X - x) / sx) ** 2 - ((Z - z) / sz) ** 2) * (Y < 0)  # noqa: E731
    jaw = 1 - .34 * np.clip(-Z - .1, 0, 1) ** 1.3
    x, y, z = X * (.067 if female else .071) * jaw, Y * .088, Z * .112
    y = y - .020 * g(0, -.22, .11, .13) - .010 * g(0, -.02, .09, .2) + .010 * (g(.36, .04, .18, .13) + g(-.36, .04, .18, .13))
    y = y - .006 * g(0, -.52, .22, .09) - .007 * g(0, -.82, .25, .12) - .005 * (g(.45, -.2, .2, .2) + g(-.45, -.2, .2, .2))
    C = np.ones((k, n, 3)) * np.array(lin(212, 140, 106) if female else lin(222, 160, 132))
    mixc = lambda w, c: C * (1 - np.clip(w, 0, 1)[..., None]) + np.array(c) * np.clip(w, 0, 1)[..., None]  # noqa: E731
    C = mixc(.5 * (g(.42, -.25, .2, .16) + g(-.42, -.25, .2, .16)), lin(214, 112, 88))
    C = mixc(1.8 * g(0, -.54, .27, .085) - .25, lin(168, 56, 50))
    C = mixc(1.2 * g(0, -.54, .24, .014) - .2, lin(70, 22, 22))
    for s in (1, -1):
        C = mixc(.45 * g(s * .37, .10, .24, .12), lin(120, 66, 48))
        C = mixc(2.2 * g(s * .37, .0, .20, .045) - .3, lin(34, 18, 16))
        C = mixc(1.3 * g(s * .38, .23, .24, .04) - .2, lin(62, 38, 28))
        C = mixc(.7 * g(s * .11, -.32, .05, .04), lin(90, 45, 35))
    V = np.stack([x, y, z], -1).reshape(-1, 3)
    F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(k - 1) for j in range(n)]
    F += [tuple(range(n)), tuple((k - 1) * n + j for j in range(n))[::-1]]
    ob = h.mesh(name, V, F, mat)
    a = ob.data.color_attributes.new("col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.c_[C.reshape(-1, 3), np.ones(n * k)].astype(np.float32).ravel())
    return smooth(ob)


def hair_long(h, name, mat):
    rng = np.random.default_rng(3)
    L = []
    for s in (-1, 1):
        for i in range(330):
            u = rng.random()                       # 0 = front of the parting, 1 = back
            y0 = -.070 + .150 * u
            sc = .112 * np.sqrt(max(1 - (y0 / .1) ** 2, .12))
            w = .066 + .020 * rng.random() + .012 * min(u, .5)
            front = u < .62
            yb = (-.160 - .035 * rng.random()) if front else .10 + .05 * rng.random()
            xb = s * (.038 + .066 * rng.random()) if front else s * .14 * rng.random()
            P = [(s * .002, y0, sc + .010), (s * w * .55, y0 + .002, sc * .86 + .01), (s * w, y0 + .006, .030),
                 (s * (w + .010), y0 + .010, -.05), (s * (w + .010), y0 * .9 - .02 * front, -.13),
                 (xb, yb * .93, -.23), (xb * 1.05 + s * .012, yb, -.33), (xb * .85 + s * .03, yb + .01, -.36 - .22 * rng.random())]
            L.append(pts(spline(P, 20)))
    ob = h.tube(name, L, .0062, mat)
    ob.data.bevel_resolution = 1
    return ob


def cap(h, name, mat, female=True):
    """Hair on the skull: an ellipsoid with the face left open."""
    V, F = ball((0, .006, .012), (.080, .096, .112) if female else (.084, .100, .118), 90)
    A = np.array(V)
    keep = []
    for f in F:
        c = A[list(f)].mean(0)
        line = .078 - abs(c[0]) * .9 if female else .040 - abs(c[0]) * .3
        if len(f) > 4 and c[2] < 0 or c[1] < 0 and c[2] < line or c[1] < .02 and c[2] < -.02 and not female or c[2] < -.075:
            continue
        keep.append(f)
    ob = h.mesh(name, V, keep, mat)
    ob.modifiers.new("thick", "SOLIDIFY").thickness = .008
    return smooth(ob)


# ---------------------------------------------------------------- the estate
def round_corners(P):
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        a, b, c = map(np.array, (a, b, c))
        p, q = b + (a - b) / np.linalg.norm(a - b) * .05, b + (c - b) / np.linalg.norm(c - b) * .05
        out += [p, (p + q) / 4 + b / 2, q]
    return pts(out + [P[-1]])


def estate(h):
    cs = lambda *C: [lin(*c) for c in C]  # noqa: E731
    peb = stone(h, "pebble", cs((120, 84, 58), (166, 130, 94), (190, 152, 112), (138, 100, 70), (226, 208, 184)), 80, .5, .25)
    pebd = stone(h, "pebble_dark", cs((98, 70, 46), (144, 108, 74), (166, 130, 94), (112, 92, 78), (214, 200, 180)), 85, .4, .62)
    near = stone(h, "pebble_near", cs((112, 88, 76), (142, 116, 100), (168, 140, 120), (112, 80, 66), (214, 192, 172)), 95, .6, .25)
    cop = worn(h, "coping", lin(92, 80, 70), lin(134, 117, 101), 24, lo=.2, hi=.8, bump=.1)
    capm = worn(h, "capstone", lin(128, 112, 92), lin(160, 142, 118), 9)
    copd = worn(h, "coping_edge", lin(38, 32, 28), lin(74, 62, 54), 12, lo=.3, hi=.7, bump=.1)
    step = worn(h, "steps", lin(84, 64, 52), lin(170, 142, 118), 11, lo=.33, hi=.56, bump=.5)
    dark = h.mat("dark_gap", lin(44, 34, 28))
    rng = np.random.default_rng(1)

    def flight(name, y0, z0, n, x0, x1, tr=.27, ri=.1825):     # steps with chipped front edges
        V, F, m, under = [], [], 90, []
        xs = np.linspace(x0, x1, m)
        for i in range(n):
            y, z = y0 - tr * i, z0 - ri * i
            wob = np.convolve(rng.normal(0, 1, m + 8), np.ones(9) / 9, "valid")
            chip = np.clip(np.convolve(rng.normal(0, 1, m + 12), np.ones(13) / 13, "valid") - .28, 0, .4) * .16
            k = len(V)
            rows = [(y + tr + .02, z, 0), (y + .03, z, 0), (y - .012, z - .006, 1), (y - .016, z - .02, 1), (y - .010, z - .05, .6),
                    (y + .022, z - .056, .2), (y + .022, z - ri - .01, 0)]
            for yy, zz, w in rows:
                V += [(x, yy + w * (.006 * a + c), zz - w * (.004 * a + c * .5)) for x, a, c in zip(xs, wob, chip)]
            for r in range(len(rows) - 1):
                F += [(k + r * m + j, k + (r + 1) * m + j, k + (r + 1) * m + j + 1, k + r * m + j + 1) for j in range(m - 1)]
            under.append((x0, y + .012, z - .068, x1, y + .05, z - .052))
        h.mesh(name, V, F, step)
        h.boxes(name + "_lips", under, h.mat("lip", lin(104, 84, 70)))
    flight("stairs_up", 0, 0, 8, -.83, .92)
    flight("stairs_low", -3.55, -1.46, 8, -.83, .92)
    h.boxes("landing", [(-.83, -3.5, -1.66, .92, -1.7, -1.462), (-1.2, -14, -3.1, .92, -5.6, -2.92)], step)
    h.boxes("ground", [(-60, -30, -3.3, 60, 90, -2.95)], worn(h, "ground", lin(92, 86, 76), lin(126, 118, 104), 2))
    h.boxes("walkway", [(-16, .05, -.16, 16, 2.75, -.004)], step)

    # side walls of the stairs: outline below the coping, then the coping
    Rt = [(.22, 1.12), (-2.05, -.17), (-5.82, -.29)]
    Lt = [(.02, 1.06), (-2.06, -.18), (-3.62, -.27), (-5.68, -1.64)]
    low = lambda T, d: [(y, z - d) for y, z in T]  # noqa: E731
    wr = h.mesh("wall_R", *prism(low(Rt, .05) + [(-5.82, -3), (.22, -3)], .90, 1.24), pebd)
    h.mesh("wall_L", *prism(low(Lt, .05) + [(-5.68, -3), (.02, -3)], -1.05, -.81), pebd)
    for n, v in (("cop_R", slab(Rt[:2], .09, .885, 1.27)), 
                 ("cop_L", slab(Lt[:2], .09, -1.08, -.79)), ("cop_L2", slab(Lt[1:3], .07, -1.08, -.775)),
                 ("cop_L3", slab(Lt[2:], .08, -1.08, -.80))):
        h.mesh(n, *v, copd if n == "cop_L2" else cop)
    h.mesh("caps", *merge([pyramid(-1.07, -3.72, -.785, -3.42, -.27, .0),
                           pyramid(-1.1, 2.1, -.70, 2.62, 1.22, 1.46), pyramid(.62, 2.1, 1.1, 2.62, 1.22, 1.46)]), capm)
    joint = h.boxes("edge_joint", [(.893, -5.828, -3, .925, -5.80, -.3)], cop)
    capr = h.mesh("cap_R", *pyramid(.895, -5.86, 1.23, -5.52, -.28, -.04), capm)
    cr = h.mesh("cop_R2", *slab(Rt[1:], .07, .86, 1.27), copd)
    # once the camera has passed the end pier only the faces it sees stay: from behind, the wall lets you look in
    one = pebd.copy()
    one.use_backface_culling = True
    one2 = copd.copy()
    one2.use_backface_culling = True
    P = low(Rt, .05) + [(-5.82, -3), (.22, -3)]
    skin_w = h.mesh("wall_R_face", [(.90, y, z) for y, z in P], [tuple(range(len(P)))], one)
    P = Rt[1:] + [(y, z - .07) for y, z in reversed(Rt[1:])]
    skin_c = h.mesh("cop_R_face", [(.86, y, z) for y, z in P] + [(.90, *P[2]), (.90, *P[3])], [(0, 1, 2, 3), (3, 2, 4, 5)], one2)
    for ob in (skin_w, skin_c):
        ob.data.update()
        for f in ob.data.polygons:
            if f.normal.x > 0 or f.normal.z > .5:
                f.flip()
        ob.data.update()
        h.during(ob, 0, 166, h.slots[0][1] - 1)
    for ob in (wr, cr, joint, capr):
        h.during(ob, 0, 0, 165)
    pier = h.boxes("pier_front", [(.926, -5.836, -3, 1.238, -5.82, -.34)], stone(h, "pebble_pier", cs((112, 84, 62), (152, 120, 90), (176, 144, 110), (128, 94, 68), (214, 200, 178)), 78, .4, .35))
    h.during(pier, 0, 0, 165)
    h.boxes("under_walk", [(-16, .75, -3, 16, 2.7, -.17), (.84, .05, -3, 1.2, .8, -.17)], peb)
    h.boxes("stringer", [(.84, -.27 * (i + 1), -3, .9, -.27 * i, -.2 - .1825 * i) for i in range(8)] + [(.84, -3.55, -3, .9, -2.1, -1.47)] + [(.84, -3.55 - .27 * (i + 1), -3, .9, -3.55 - .27 * i, -1.66 - .1825 * i) for i in range(8)], cop)
    h.boxes("walls_back", [(-15, .15, -.2, -1.06, .42, 1.13), (1.25, .15, -2.9, 15, .42, 1.13), (-15, 2.7, 0, 15, 2.95, 1.12),
                           (-1.08, 2.15, 0, -.74, 2.7, 1.2), (.66, 2.15, 0, 1.06, 2.7, 1.2)], peb)
    h.boxes("coursing", [(x + .004, .12 + .006 * rng.random(), 1.135, min(x + .656, b), .45, 1.295 + .008 * rng.random())
                         for a, b in ((-15, -1.06), (1.25, 15)) for x in np.arange(a, b, .66)], peb, bevel=.006)
    h.boxes("cop_back", [(-15, 2.62, 1.12, 15, 3.0, 1.25)], capm, bevel=.01)
    h.boxes("under_L", [(-15, .5, -3, -1.06, .7, -.15), (-15, .0, -.26, -1.06, .5, -.2)], dark)
    # the low wall right beside the camera
    h.mesh("near_wall", *prism([(-5.95, -1.74), (-5.95, -3), (-16, -3), (-16, -1.74)], -1.2, -.835),
           worn(h, "near_face", lin(62, 58, 54), lin(138, 116, 98), 5, lo=.38, hi=.62))
    h.boxes("near_soffit", [(-.86, -16, -1.81, -.755, -5.89, -1.784)], h.mat("near_dark", lin(34, 29, 27)))
    h.boxes("near_cop", [(-1.26, -16, -1.785, -.74, -5.87, -1.66)], near, bevel=.012)
    rail = h.mat("rail", lin(46, 62, 70), .4, metal=.3, noise=.2, scale=20)
    h.tube("handrail", round_corners([(.83, .3, 1.03), (.83, -2.34, -.56), (.82, -3.6, -.565), (.82, -5.7, -2.02)]), .027, rail)
    h.tube("brackets", [[(.83, y, z), (.83, y, z - .07), (.91, y, z - .08)] for y, z in
                        ((-.4, .6), (-1.6, -.12), (-2.95, -.565), (-3.9, -.78), (-4.75, -1.37), (-5.5, -1.89))], .009, rail)
    blk = h.mat("railing", lin(22, 28, 30), .4)                # railings beyond the end pier
    ys = np.arange(-6.0, -12, -.185)
    fen = h.tube("railings", [pts([(1.12, y, -2.95), (1.12, y, -.93 - .02 * (i % 2))]) for i, y in enumerate(ys)], .0105, blk)
    fen2 = h.tube("railings_bar", [[(1.12, -5.7, -1.08), (1.12, -12, -1.08)], [(1.12, -5.7, -2.7), (1.12, -12, -2.7)]], .018, blk)
    for ob in (fen, fen2):
        h.during(ob, 0, 0, 165)
    h.tube("mesh_fence", [pts([(x, -1.2, -2.9), (x, -1.2, -.15)]) for x in np.arange(1.3, 7, .09)] +
           [pts([(1.3, -1.2, z), (7, -1.2, z)]) for z in np.arange(-2.8, 0, .4)], .006, blk)


def leaves(h, name, C, size, mat, seed=0, droop=0.):
    rng = np.random.default_rng(seed)
    n = len(C)
    a = rng.normal(size=(n, 3))
    a[:, 2] = a[:, 2] * .5 - droop
    a /= np.linalg.norm(a, axis=1)[:, None]
    b = np.cross(a, rng.normal(size=(n, 3)))
    b /= np.linalg.norm(b, axis=1)[:, None]
    s = size * (.6 + .8 * rng.random((n, 1)))
    V = np.stack([C - a * s, C + b * s * .35, C + a * s, C - b * s * .35], 1).reshape(-1, 3)
    return h.mesh(name, V, np.arange(4 * n).reshape(-1, 4), mat)


def green(h):
    rng = np.random.default_rng(5)
    leaf = h.mat("leaf", lin(84, 128, 52), .5, noise=.45, scale=2.5)
    con = h.mat("conifer", lin(40, 72, 48), .9, noise=.6, scale=1.3)
    n = 16000
    stem = np.c_[rng.uniform(1.4, 4.5, 90), rng.uniform(-5.4, -1.4, 90), rng.uniform(-2.0, -1.05, 90)]
    stem[:30] = np.c_[rng.uniform(1.36, 2.1, 30), rng.uniform(-5.5, -3.8, 30), rng.uniform(-1.15, -.62, 30)]
    i = rng.integers(0, 90, n)
    C = np.c_[stem[i, :2] + rng.normal(0, .13, (n, 2)), -2.9 + (stem[i, 2] + 2.9) * rng.random(n) ** .6]
    wd = leaves(h, "weeds", C, .042, leaf, 1, .3)
    h.during(wd, 0, 0, 165)
    for k, (x, y, top, r) in enumerate(((14.0, 15, 14.0, 6.6), (18.5, 17, 12, 4.5), (21, 13, 12.5, 4.5))):  # drooping boughs
        P = []
        for _ in range(620):
            t = rng.random() ** .75
            z, a = top - t * (top + 2), rng.uniform(0, 2 * np.pi)
            R = r * (.04 + .96 * t ** .85) * rng.uniform(.75, 1.1)
            s = np.linspace(.25, 1, 70)
            q = np.c_[x + np.cos(a) * R * s, y + np.sin(a) * R * s, z + .5 * s - .25 * s * s * R / 2]
            P.append(q + rng.normal(0, .16, q.shape) * (1.5 - s[:, None] * .7))
        leaves(h, f"conifer{k}", np.concatenate(P), .17, con, k, .2)
        h.mesh(f"conifer_core{k}", *tube([(x, y, -3), (x, y, top - 4), (x, y, top - 1)], [r * .25, r * .15, .05], 10),
               h.mat("conifer_dark", lin(14, 26, 18)))


def tower(h):
    rng = np.random.default_rng(7)
    conc = worn(h, "tower_conc", lin(140, 118, 98), lin(172, 148, 124), .6, stretch=(1, 1, .3), lo=.3, hi=.7, bump=0)
    core = worn(h, "core_conc", lin(174, 148, 120), lin(192, 166, 136), .25, stretch=(1, 1, .15), lo=.3, hi=.7, bump=0)
    M = dict(conc=conc, core=core, soff=h.mat("soffit", lin(128, 122, 112)), brown=h.mat("tower_brown", lin(94, 68, 56), noise=.2, scale=1),
             brid=h.mat("bridge", lin(128, 104, 86), noise=.1, scale=.6), white=h.mat("frame_white", lin(200, 204, 202), .5),
             slit=h.mat("slit", lin(66, 70, 64), .3), rail=h.mat("tower_rail", lin(38, 46, 50), .5))
    for i, c in enumerate(((168, 196, 206), (214, 226, 228), (96, 124, 134), (52, 62, 68))):
        M[f"g{i}"] = h.glow(f"tglass{i}", lin(*c), .22)
    for i, c in enumerate(((172, 66, 66), (206, 148, 98), (40, 108, 116), (222, 220, 214), (60, 100, 160), (226, 188, 160), (52, 74, 48))):
        M[f"j{i}"] = h.mat(f"junk{i}", lin(*c))
    B = {k: [] for k in M}
    Y, Yb = 52.6, 53.75
    cols = [2.5, 9.35, 16.3, 23.3, 30.2, 37.0]
    g = lambda: f"g{rng.choice(4, p=(.36, .20, .24, .20))}"  # noqa: E731

    def window(x0, x1, z0, z1, n, y=Yb):
        B["white"].append((x0, y - .08, z0, x1, y, z1))
        w = (x1 - x0) / n
        for i in range(n):
            c = g()
            B[c].append((x0 + i * w + .07, y - .11, z0 + .5, x0 + (i + 1) * w - .07, y, z1 - .08))
            B[c].append((x0 + i * w + .07, y - .11, z0 + .07, x0 + (i + 1) * w - .07, y, z0 + .42))

    for k in range(-8, 27):
        z = 21.7 + 2.72 * k                                  # centre of the floor edge
        part = k % 3 == 1
        for i in range(5):
            x0, x1 = cols[i] + .2, cols[i + 1] - .2
            if part:                                         # half-width balcony, window and timber panel beside it
                L = i in (0, 2, 4)
                a, b = (x0, x0 + 3.3) if L else (x1 - 3.3, x1)
                B["conc"] += [(a, Y + .1, z - .28, b, Yb, z + .22), (x0, Yb - .25, z - .85, x1, Yb, z - .45)]
                B["rail"] += [(a, Y + .12, z + .95, b, Y + .2, z + 1.07), (a, Y + .14, z + .25, b, Y + .16, z + .34)]
                window(*((b + .15, b + 1.75) if L else (a - 1.95, a - .25)), z - .2, z + 1.75, 2)
                B["brown"].append((x0, Yb - .04, z - .5, x1, Yb + .1, z + 2.4))
                window(a + .05, b - .05, z + .25, z + 2.1, 3)
                B["soff"].append((a, Y + .12, z - .30, b, Yb, z - .281))
            else:
                B["conc"].append((x0, Y, z - .28, x1, Yb, z + .2))
                B["soff"].append((x0, Y + .02, z - .30, x1, Yb, z - .281))
                B["rail"] += [(x0, Y + .05, z + .98, x1, Y + .13, z + 1.12), (x0, Y + .07, z + .25, x1, Y + .1, z + .33)]
                B["rail"] += [(x, Y + .06, z + .2, x + .06, Y + .12, z + 1.0) for x in np.linspace(x0, x1 - .06, 5)]
                s = rng.random() < .5
                m = x0 + (3.1 if s else 3.4)
                window(x0 + .02, m - .03, z + .25, z + 2.4, 4 if s else 3)
                window(m + .03, x1 - (1.1 if s else .02), z + .25, z + 2.4, 3 if s else 4)
                B["brown"].append((x0, Yb - .04, z + .2, x1, Yb + .1, z + 2.4))
                for _ in range(rng.integers(1, 7)):          # washing, boxes, plants, screens on the balconies
                    w, t = rng.uniform(.3, 1.6), rng.uniform(.3, .95)
                    a = rng.uniform(x0, x1 - w)
                    B[f"j{rng.choice(7, p=(.06, .05, .13, .28, .08, .1, .3))}"].append((a, Y + .16, z + .2, a + w, Y + .3, z + .25 + t))
        # right-hand end: windows, then dark slots between parapets
        B["white"].append((38.0, Y - .02, z + .95, 40.0, Y + .1, z + 2.25))
        for i in range(3):
            B[g()].append((38.06 + i * .64, Y - .05, z + 1.02, 38.62 + i * .64, Y + .1, z + 2.18))
        B["slit"].append((40.7, Y - .03, z + 1.0, 45.1, Y + .05, z + 2.25))
        B["rail"].append((37.1, Y - .02, z + .33, 45.4, Y + .05, z + .37))
    # things the eye finds: orange screens, red cloth, teal panels
    for j, x0, x1, k, a, b in ((1, 33.8, 36.6, 11, .2, 1.9), (1, 30.5, 34, 9, .9, 2.1), (0, 13, 16, 8, .2, 1.0), (0, 23.8, 25.9, 6, .2, .95),
                               (2, 23.8, 26.6, 5, .2, 1.1), (5, 2.8, 9, 3, .25, 1.0), (1, 8.4, 8.9, 5, .2, 2), (3, 10.2, 13.2, 3, .3, 1.1),
                               (2, 12, 16, -1, .2, 1.2)):
        z = 21.7 + 2.72 * k
        B[f"j{j}"].append((x0, Y - .02, z + a, x1, Y + .04, z + b))
    B["conc"] += [(x - .17, Y - .12, -3, x + .17, Yb, 98) for x in cols[1:]]
    B["conc"] += [(37.0, Y, -3, 45.4, Y + 14, 98), (2.5, Yb + .1, -3, 37, Yb + 12, 98)]
    B["core"] += [(1.6, Y - .1, -3, 2.55, Y + 14, 98)]
    # lift tower and its slits
    s, Yc = 1.105, 59.2
    tx, tz = lambda x: -.24 + (x + .24) * s, lambda z: -2.3 + (z + 2.3) * s
    B["core"].append((tx(-11.65), Yc, -3, tx(-4.85), Yc + 8, 112))
    for x, z0, p in ((-10.15, 28.2, 7.37), (-8.15, 28.2, 2.42), (-7.25, 28.8, 2.42), (-6.35, 29.35, 2.42)):
        for k in range(-12, 30):
            z = tz(z0 + p * k)
            if 0 < z < 100:
                B["slit"].append((tx(x) - .16, Yc - .03, z - .88, tx(x) + .16, Yc + .05, z + .88))
    B["brid"] += [(tx(-11.65), Yc - .012, tz(22.2 + 3.68 * k), tx(-4.85), Yc + .05, tz(22.2 + 3.68 * k) + .05) for k in range(-5, 20)]
    B["brid"] += [(-15.6, Yc - .5, 77.5, tx(-11.65), Yc + 9, 110), (-15.6, Yc - 1.5, 84.5, -9.8, Yc, 110)]
    B["slit"] += [(tx(-4.85), Yc + .5, tz(z), tx(-4.1), Yc + 1.2, tz(z + .6)) for z in (44.3, 30.6)]
    for k in range(-4, 9):                                    # bridges with sky between them
        z = 35.7 + 8.16 * k
        B["brid"] += [(tx(-4.85), 64, z - 2.75, 1.9, 66.4, z), (-2.65, 63.88, z - 1.5, -.95, 64.1, z - 1.3)]
        B["slit"] += [(-5.5, 63.97, z - .6, -2.9, 64.1, z - .22), (-.7, 63.97, z - .6, 1.7, 64.1, z - .22)]
        B["white"].append((-2.6, 63.92, z - 2.0, -1.0, 64.1, z - .12))
        B["g1"].append((-2.5, 63.9, z - 1.2, -1.1, 64.1, z - .22))
    for k, v in B.items():
        h.boxes("tower_" + k, v, M[k])
    flag(h, 10.4, Y - .1, 27.3, 1.7, 1.2)
    flag(h, 10.4, Y - .1, 30.3, 1.5, 1.1)
    h.mesh("tdishes", *merge([ball((x, Y - .4, z), (.36, .08, .5), 12) for x, z in ((4.5, 37.3), (10.1, 45.3), (16.8, 42.8), (13.1, 26), (17.2, 23.6))]),
           h.mat("dish", lin(222, 222, 216), .5))


def flag(h, x, y, z, w, t):
    h.boxes("flag_b", [(x, y, z, x + w, y + .02, z + t)], h.mat("fl_blue", lin(52, 62, 120)))
    cx, cz = x + w / 2, z + t / 2
    for n, r, o, c in (("w", .42, .01, (232, 228, 226)), ("r", .18, .02, (196, 44, 56))):
        m = h.mat("fl_" + n, lin(*c))
        X = [[(x, y - o, z), (x + r, y - o, z), (x + w, y - o, z + t), (x + w - r, y - o, z + t)],
             [(x + w - r, y - o, z), (x + w, y - o, z), (x + r, y - o, z + t), (x, y - o, z + t)]]
        h.mesh("flag_x" + n, *merge([(q, [(0, 1, 2, 3)]) for q in X]), m)
        s = .2 if n == "w" else .11
        h.boxes("flag_c" + n, [(cx - s, y - o - .02, z, cx + s, y, z + t), (x, y - o - .02, cz - s, x + w, y, cz + s)], m)


def block(h):
    """The long block on the left, parallel to the stairs."""
    X, E = -13.5, 50.2
    M = dict(brick=stone(h, "block_agg", [lin(*c) for c in ((142, 110, 84), (158, 124, 96), (168, 136, 106), (138, 104, 80), (180, 150, 122))], 14, .85, .2, 0),
             band=worn(h, "block_band", lin(118, 92, 78), lin(140, 112, 94), .6, stretch=(1, .3, 1), bump=0),
             roof=worn(h, "block_roof", lin(160, 130, 100), lin(182, 150, 118), .5, stretch=(1, .3, 1), bump=0),
             dk=h.mat("block_dark", lin(70, 54, 44)), white=h.mat("block_white", lin(232, 234, 234), .5), panel=h.mat("block_panel", lin(188, 188, 192), .6),
             g0=h.mat("bglass0", lin(96, 116, 124), .15, spec=.6), g1=h.mat("bglass1", lin(150, 168, 172), .15, spec=.6),
             g2=h.mat("bglass2", lin(48, 60, 66), .12, spec=.6))
    rng = np.random.default_rng(2)
    B = {k: [] for k in M}
    B["band"].append((X - 11, -13.8, -3, X - .3, E, 21.0))
    y0s = [14.45 + 7.08 * k for k in range(-4, 6)]

    def row(z0, z1):
        H = z1 - z0
        for c in y0s:
            B["dk"].append((X - .3, c - .3, z0 - .1, X + .12, c + .3, z1 + .1))
            B["panel"].append((X - .3, c + .4, z0, X - .04, min(c + 6.68, E), z1))
            for o in (.55, 3.75):
                y = c + o
                if y + 2.2 > E:
                    continue
                B["white"].append((X - .1, y, z0 + .05, X + .02, y + 2.2, z1 - .02))
                for p in (y + .12, y + 1.28):
                    g = f"g{rng.choice(3, p=(.45, .35, .2))}"
                    B[g] += [(X - .1, p, z0 + u * H, X + .035, p + .8, z0 + v * H) for u, v in ((.06, .17), (.24, .76), (.84, .97))]

    for base in (0, -8.95):                                   # the pattern repeats every three storeys
        if base == 0:
            row(18.65, 20.25)
            B["band"].append((X - .3, -13.8, 17.6, X + .1, E, 18.6))
        row(12.75 + base, 14.5 + base)
        row(10.05 + base, 11.9 + base)
        B["brick"].append((X - .3, -13.8, 12.0 + base, X + .06, E, 12.62 + base))
        B["band"].append((X - .3, -13.8, 9.25 + base, X + .1, E, 9.98 + base))
        z = 14.58 + base                                      # the access gallery sticks out, its underside shows
        B["brick"].append((X - .3, -13.8, z + .4, X + .85, E - .3, z + 1.82))
        B["band"] += [(X - .3, -13.8, z, X + .95, E - .3, z + .42), (X - .3, -13.8, z + 2.1, X + .88, E - .3, z + 2.24)]
        B["dk"] += [(X - .3, -13.8, z - .02, X + .93, E - .3, z)] + [(X - .3, c + 1.1, z - .3, X + 1.08, c + 1.5, z + .55) for c in y0s]
        B["g2"].append((X - .3, -13.8, z + 1.82, X + .8, E - .3, z + 2.1))
        for y in np.arange(13.1 - 14.9 * 2, E - 6, 14.9):
            for o in (0, 3.55):
                B["band"].append((X, y + o - .15, z + .42, X + .9, y + o + 1.75, z + 2.2))
                B["white"].append((X, y + o, z + .6, X + .93, y + o + 1.6, z + 2.1))
                B["g2"] += [(X, y + o + .1, z + 1.0, X + .95, y + o + 1.45, z + 2.0), (X, y + o + .1, z + .64, X + .95, y + o + 1.5, z + .9)]
    B["roof"] += [(X - 11, -13.8, 20.25, X + .38, E, 21.6), (X - 11, E, -3, X + .3, E + .25, 21.7), (X - 11, E + .2, -3, X + 6, E + 14, 14.5)]
    B["band"].append((X - 11, -13.8, 21.6, X + 1.0, E + .1, 21.75))
    B["band"] += [(X + .3, c + o, 21.3, X + .95, c + o + .22, 21.62) for o in (.6, 1.6) for c in y0s]
    for k, v in B.items():
        h.boxes("block_" + k, v, M[k])
    h.mesh("bdish", *merge([ball((X + 1.1, y, z), (.16, .62, .5), 14) for y, z in ((19.9, 10.5), (20.3, 11.3))]), h.mat("dish_d", lin(74, 86, 96), .5))
    h.mesh("bdish2", *merge([ball((X + .9, y, z), (.16, .6, .5), 14) for y, z in ((26.2, 18.3), (38, 13.8), (10, 18.2))]), h.mat("dish", lin(222, 222, 216), .5))


# ---------------------------------------------------------------- people
def ground(y):
    if y > 0:
        return 0.
    if y > -3.55:
        return -.1825 * min(np.floor(-y / .27) + 1, 8)
    return -1.46 - .1825 * min(np.floor((-y - 3.55) / .27) + 1, 8)


def ramp(y):
    return float(np.interp(-y, [-.1, 2.0, 3.45, 5.6], [0, -1.46, -1.46, -2.92]))


def morph(ob, frames, ts, a):
    for i, (V, _) in enumerate(frames):
        k = ob.shape_key_add(name=f"t{ts[i]}", from_mix=False)
        k.data.foreach_set("co", np.asarray(V, np.float32).ravel())
        k.interpolation = "KEY_LINEAR"
    sk = ob.data.shape_keys
    sk.use_relative = False
    for i in range(len(ts)):
        sk.eval_time = sk.key_blocks[i].frame
        sk.keyframe_insert("eval_time", frame=a + ts[i])


def empty(h, name, parent=None):
    ob = bpy.data.objects.new(name, None)
    h.col.objects.link(ob)
    ob.parent = parent
    return ob


def woman(h, a, n):
    T = [0, 25, 55, 78, 101, 146, 192, 218, 248]
    XY = [(-4.2, .75), (-2.4, .7), (-.70, .18), (.12, .0), (.46, -.74), (.45, -3.36), (.605, -4.40), (.6, -6.0), (.6, -8.2)]
    YAW = [80, 80, 68, 25, 0, 4, -3, 0, 0]
    S = .915                                                   # 1.52 m tall
    pos = lambda t: hermite(T, XY, t)  # noqa: E731
    yaw = lambda t: np.radians(np.interp(t, T, YAW))  # noqa: E731
    rz = lambda t: float(np.mean([ramp(pos(t + d)[1]) for d in (-5, 0, 5)]))  # noqa: E731
    root = empty(h, "Woman")
    root.scale = (S,) * 3
    for t in range(0, n, 2):
        p = pos(t)
        root.location = (p[0], p[1], rz(t) + .012 * np.sin(t / 14 * 2 * np.pi))
        root.rotation_euler = (np.radians(2), 0, yaw(t))
        for q in ("location", "rotation_euler"):
            root.keyframe_insert(q, frame=a + t)
    den = worn(h, "denim", lin(20, 78, 116), lin(112, 182, 208), 17, lo=.28, hi=.74, bump=1, stretch=(1.5, 1.5, .55))
    blue = h.mat("top_blue", lin(28, 118, 206), .5, noise=.15, scale=12)
    black = h.mat("w_black", lin(16, 16, 20), .7)
    skin = vcol(h, "skin")
    hairm = h.mat("hair_dark", lin(40, 25, 20), .5, noise=.3, scale=30, spec=.22)

    def add(ob):
        ob.parent = root
        return ob
    add(smooth(h.mesh("w_top", *tube([(0, 0, .90), (0, 0, 1.05), (0, -.005, 1.2), (0, 0, 1.32), (0, .012, 1.41), (0, .008, 1.455)],
                                     [(.155, .105), (.135, .095), (.155, .115), (.15, .095), (.066, .062), (.056, .058)], 28, flat=True), blue), fold=.012, fsize=.07))
    add(h.tube("w_zip", [(0, -.112, .91), (0, -.106, 1.05), (0, -.130, 1.2), (0, -.105, 1.32), (0, -.06, 1.42)], .006, h.mat("zip", lin(220, 225, 235), .4)))
    add(smooth(h.mesh("w_shorts", *tube([(0, 0, .745), (0, 0, .80), (0, 0, .9), (0, 0, .97)], [(.172, .112), (.178, .118), (.165, .114), (.145, .1)], 28, flat=True), black)))
    add(smooth(h.mesh("w_neck", *tube([(0, .01, 1.38), (0, .002, 1.5)], [.05, .048], 14), h.mat("neck", lin(190, 116, 88), .6))))
    # denim jacket: open shell + sleeves with the hands in the pockets
    rows, m = 26, 60
    prof = spline([(.735, .232, .168), (.80, .250, .176), (.95, .244, .172), (1.10, .228, .160), (1.22, .216, .148), (1.31, .180, .122),
                   (1.37, .135, .10), (1.415, .085, .085)], 60)
    at = lambda z, c: float(np.interp(z, prof[:, 0], prof[:, c]))  # noqa: E731
    V = []
    for off in (0, .016):
        for z in np.linspace(.735, 1.415, rows):
            o = np.radians(np.interp(z, [.735, 1.0, 1.25, 1.415], [27, 24, 23, 30]))
            for th in np.linspace(o, 2 * np.pi - o, m):
                f = 1 + (.018 * np.sin(5 * th + 9 * z) + .014 * np.sin(11 * th - 14 * z)) * (z < 1.3)
                V.append((np.sin(th) * (at(z, 1) - off) * f, -np.cos(th) * (at(z, 2) - off) * f, z))
    K = rows * m
    F = []
    for i in range(rows - 1):
        for j in range(m - 1):
            q = (i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j)
            F += [q, tuple(K + x for x in reversed(q))]
        for j, fl in ((0, 1), (m - 1, 0)):
            q = (i * m + j, (i + 1) * m + j, K + (i + 1) * m + j, K + i * m + j)
            F.append(q if fl else q[::-1])
    for i, fl in ((0, 0), (rows - 1, 1)):
        for j in range(m - 1):
            q = (i * m + j, i * m + j + 1, K + i * m + j + 1, K + i * m + j)
            F.append(q if fl else q[::-1])
    sl = []
    for s in (-1, 1):
        sl.append(tube([(s * .11, 0, 1.335), (s * .180, .005, 1.275), (s * .248, .03, 1.17), (s * (.315 if s < 0 else .275), .045, 1.07), (s * (.285 if s < 0 else .265), -.04, .98),
                        (s * .225, -.10, .93)], [.055, .070, .074, .074, .066, .052], 22, 34, ref=(0, 1, 0)))
        sl.append(tube([(s * .04, .06, 1.40), (s * .085, .02, 1.425), (s * .085, -.05, 1.395), (s * .07, -.105, 1.32)],
                       [(.012, .03), (.013, .036), (.013, .038), (.01, .02)], 12))
    add(smooth(h.mesh("w_jacket", *merge([(V, F)] + sl), den), remesh=.0075, fold=.034, fsize=.055))
    add(h.tube("w_hem", pts([(np.sin(t) * .243, -np.cos(t) * .177, .785) for t in np.linspace(.55, 5.73, 40)]), .006, h.mat("denim_seam", lin(54, 106, 136), .8)))
    ed = lambda z, q: np.radians(np.interp(z, [.735, 1.0, 1.25, 1.415], [27, 24, 23, 30])) + q  # noqa: E731
    srf = lambda th, z, o=.012: (np.sin(th) * (at(z, 1) + o), -np.cos(th) * (at(z, 2) + o), z)  # noqa: E731
    zz = np.linspace(.76, 1.28, 14)
    add(h.tube("w_seams", [pts([srf(s * ed(z, q), z) for z in zz]) for s in (-1, 1) for q in (.17, .52)] +
               [pts([srf(s * th, 1.19 + .03 * abs(th - .75)) for th in np.linspace(.48, 1.05, 8)]) for s in (-1, 1)], .0035, h.mat("denim_seam", lin(54, 106, 136), .8)))
    for nme, d, c, w in (("w_trim", 0, (236, 146, 40), .009), ("w_trim2", .008, (150, 50, 110), .005)):  # printed lining on one edge
        add(h.tube(nme, pts([(at(z, 1) * .42 - d, -at(z, 2) * .93 - .003, z) for z in np.linspace(.76, 1.18, 12)]), w, h.mat(nme, lin(*c))))
    add(smooth(h.mesh("w_cuff", *merge([ball((s * .222, -.112, .925), (.024, .028, .032)) for s in (-1, 1)]), h.mat("cuff", lin(150, 170, 196)))))
    # rucksack low on the back, strap over her right shoulder
    add(smooth(h.mesh("w_bag", *merge([ball((-.15, .23, 1.0), (.19, .13, .25), 20), ball((-.17, .25, .90), (.18, .13, .17), 20)]), h.mat("bag_navy", lin(24, 36, 54), .6)), fold=.02))
    add(h.tube("w_strap", pts(spline([(-.13, .17, 1.28), (-.135, .05, 1.385), (-.14, -.06, 1.365), (-.155, -.145, 1.25), (-.175, -.15, 1.1), (-.24, -.04, 1.0)], 20)), .017, black))
    hd = empty(h, "W_head", root)
    hd.location = (0, -.016, 1.555)
    hd.rotation_euler = (np.radians(15), 0, np.radians(-5))
    hd.scale = (1.08,) * 3
    for ob in (head(h, "w_face", skin), cap(h, "w_cap", hairm)):
        ob.parent = hd
    hl = add(hair_long(h, "w_hair", hairm))
    hl.location, hl.scale = hd.location, hd.scale
    # legs: feet planted step by step, knees solved
    P = 15.

    def foot(t, side):                                          # side 0/1: her right / left
        u = (t - 142 + side * P) / (2 * P)
        k = np.floor(u)

        def plant(j):
            tt = (j * 2 + .5 - side) * P + 142
            p, w = pos(tt), yaw(tt)
            s = (-1 if side == 0 else 1) * .062
            q = (p[0] + s * np.cos(w), p[1] + s * np.sin(w))
            return np.array([*q, ground(q[1] - .06) if abs(w) < .6 else 0.])
        A, N = plant(k), plant(k + 1)
        s = np.clip((u - k - .5) / .5, 0, 1)
        s = s * s * (3 - 2 * s)
        q = A + (N - A) * s
        q[2] = A[2] + (N[2] - A[2]) * s ** 2 + .10 * np.sin(np.pi * s)
        return q, s
    G, Bt = [], []
    ts = list(range(0, n, 3))
    for t in ts:
        p, w = pos(t), yaw(t)
        fw, sd = np.array([np.sin(w), -np.cos(w), 0]), np.array([np.cos(w), np.sin(w), 0])
        hip = np.array([*p, rz(t) + .80 * S + .02])
        leg, boot = [], []
        for side in (0, 1):
            q, s = foot(t, side)
            hp = hip + sd * (-1 if side == 0 else 1) * .072
            kn, an = ik(hp, q + [0, 0, .085], .375, .375, fw)
            leg.append(tube([hp + [0, 0, .06], (hp + kn) / 2, kn, kn * .6 + an * .4 - fw * .012, an], [.080, .068, .047, .047, .030], 16, 22, ref=sd))
            toe = -.5 * np.sin(np.pi * s)
            d = fw * np.cos(toe) + np.array([0, 0, np.sin(toe)])
            c = an + [0, 0, -.045]
            boot.append(tube([c - d * .055, c - d * .03, c + d * .05, c + d * .115, c + d * .145],
                             [(.026, .03), (.034, .042), (.038, .036), (.036, .026), (.016, .014)], 14, 14, ref=sd))
            boot.append(tube([an - [0, 0, .04], an, an + (kn - an) * .22], [.038, .037, .040], 14, 8, ref=sd))
        G.append(merge(leg))
        Bt.append(merge(boot))
    for nme, fr, mat in (("w_legs", G, h.mat("tights", lin(46, 25, 29), .65, noise=.35, scale=3.0)), ("w_boots", Bt, h.mat("boots", lin(26, 25, 28), .5))):
        morph(smooth(h.mesh(nme, *fr[0], mat)), fr, ts, a)
    return lambda t: (float(pos(t)[0]), float(pos(t)[1]), rz(t) + .85)


def boy(h, a, n):
    yel = h.mat("bike_yellow", lin(232, 172, 30), .35)
    blk = h.mat("bike_black", lin(24, 22, 24), .5)
    navy = h.mat("b_navy", lin(38, 62, 84), .6, noise=.2, scale=10)
    pale = h.mat("b_pale", lin(206, 208, 222), .7)
    pants = h.mat("b_pants", lin(24, 24, 30), .8)
    bag = h.mat("b_bag", lin(30, 66, 122), .6, noise=.3, scale=9)
    flesh = h.mat("b_skin", lin(214, 152, 126), .6)
    skin, hairm = h.mats["skin"], h.mat("b_hair", lin(84, 52, 38), .6, noise=.3, scale=40)
    root = empty(h, "Bike")
    for t, x in ((0, -9), (101, -7), (125, -2.9), (146, -.80), (165, .7), (185, 1.62), (197, 1.62), (228, .22), (248, .2)):
        root.location = (x, .65, 0)
        root.keyframe_insert("location", frame=a + t)

    def add(ob):
        ob.parent = root
        return ob
    W = [(-.435, 0, .255), (.435, 0, .255)]
    ring = lambda c, r: pts([(c[0] + r * np.cos(t), 0, c[2] + r * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 41)])  # noqa: E731
    add(h.tube("b_tyres", [ring(c, .228) for c in W], .024, h.mat("tyre", lin(92, 74, 58), .8)))
    add(h.tube("b_rims", [ring(c, .200) for c in W] + [pts([c, (c[0] + .2 * np.cos(q), 0, c[2] + .2 * np.sin(q))]) for c in W for q in np.arange(5) * 1.2566 + .3], .011, blk))
    hdT, bb, seat = (.265, 0, .60), (-.06, 0, .27), (-.17, 0, .56)
    add(h.tube("b_frame", [[hdT, (.275, 0, .52), bb], [bb, W[0]], [W[0], seat], [seat, bb], [(.25, 0, .66), (.30, 0, .50), W[1]], [(.262, .0, .62), (.25, 0, .84)]], .017, yel))
    add(h.tube("b_pads", [[(-.14, 0, .53), (.25, 0, .585)], [(.255, 0, .62), (.25, 0, .68)]], .026, blk))
    add(h.tube("b_bars", [[(.25, 0, .84), (.25, s * .2, .93), (.22, s * .32, .94)] for s in (-1, 1)] + [[(.25, 0, .66), (.25, s * .12, .88)] for s in (-1, 1)], .011, blk))
    add(smooth(h.mesh("b_saddle", *ball((-.2, 0, .60), (.12, .055, .03)), blk)))
    add(h.tube("b_crank", [[(-.06, -.07, .27), (-.14, -.07, .17), (-.14, -.15, .17)], [(-.06, .07, .27), (.02, .07, .37), (.02, .15, .37)]], .012, blk))
    for st, first, last in ((1, 0, 190), (0, 191, n - 1)):     # standing on the pedals, then sitting
        g = empty(h, f"Boy{st}", root)
        J = ((-.10, 0, .88), (.03, 0, 1.16), (.10, 0, 1.36), (.18, 0, 1.53)) if st else ((-.23, 0, .68), (-.19, 0, .90), (-.11, 0, 1.12), (-.05, 0, 1.245))
        hip, chest, neck, hc = (np.array(q, float) for q in J)
        up = [tube([chest * .75 + hip * .25, chest, chest * .4 + neck * .6, neck], [(.165, .12), (.17, .125), (.15, .10), (.055, .055)], 20, ref=(0, 1, 0))]
        lowr = tube([hip - (0, 0, .02), hip * .7 + chest * .3, chest * .8 + hip * .2], [(.165, .13), (.175, .135), (.168, .122)], 20, ref=(0, 1, 0))
        hands, leg = [], []
        for s in (-1, 1):
            sh = chest * .25 + neck * .75 + (0, s * .16, -.03)
            el, hn = ik(sh, (.21, s * .30, .955), .25, .25, (-.2, s * .7, -.6))
            up.append(tube([sh + (0, -s * .05, .02), sh, el, hn - (hn - el) * .12], [.06, .065, .052, .038], 14, ref=(.1, .3, 1) if not st else (.3, 1, .1)))
            hands.append(ball(hn, (.045, .035, .035), 10))
            ft = ((-.14, -.13, .24) if s < 0 else (.02, .13, .44)) if st else (-.09 + s * .04, s * .13, .09)
            hp = hip + (0, s * .08, -.02)
            kn, ft = ik(hp, ft, .39, .39, (1, s * .15, .1))
            leg.append(tube([hp + (-.02, 0, .05), (hp + kn) / 2, kn, (kn + ft) / 2, ft], [.095, .085, .066, .06, .052], 16, ref=(0, 1, 0)))
            leg.append(ball(ft + (.05, 0, -.035), (.12, .04, .04), 12))
        ub = (neck - hip) / np.linalg.norm(neck - hip)
        bk = np.array([-ub[2], 0, ub[0]])
        c = hip * .45 + neck * .55 + bk * .17
        obs = [smooth(h.mesh(f"b_up{st}", *merge(up), navy), remesh=.011, fold=.015, fsize=.07),
               smooth(h.mesh(f"b_low{st}", *lowr, pale), fold=.02, fsize=.1),
               smooth(h.mesh(f"b_leg{st}", *merge(leg), pants), remesh=.012, fold=.015),
               smooth(h.mesh(f"b_hand{st}", *merge(hands), flesh)),
               smooth(h.mesh(f"b_bag{st}", *tube([c - ub * .21, c - ub * .17, c, c + ub * .15, c + ub * .2],
                                                 [(.10, .05), (.14, .08), (.145, .10), (.12, .075), (.06, .04)], 18, ref=(0, 1, 0)), bag), fold=.015),
               smooth(h.mesh(f"b_neck{st}", *tube([neck - (0, 0, .03), hc], [.05, .045], 12, ref=(0, 1, 0)), flesh))]
        for ob in obs:
            ob.parent = g
        hd = empty(h, f"Bhead{st}", g)
        hd.location = hc
        hd.rotation_euler = (0, 0, np.radians(90 if st else 28))
        hd.scale = (1.12,) * 3
        f, k = head(h, f"b_face{st}", skin, False), cap(h, f"b_cap{st}", hairm, False)
        f.parent = k.parent = hd
        for ob in obs + [f, k]:
            h.during(ob, 0, first, last)


# ---------------------------------------------------------------- light
def sky(h):
    w = bpy.data.worlds.new("Sky")
    h.sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    N, L = nt.nodes.new, nt.links.new
    bg = nt.nodes.get("Background") or N("ShaderNodeBackground")
    out = nt.nodes.get("World Output") or N("ShaderNodeOutputWorld")
    L(bg.outputs[0], out.inputs[0])
    tc, sp = N("ShaderNodeTexCoord"), N("ShaderNodeSeparateXYZ")
    L(tc.outputs["Generated"], sp.inputs[0])
    mp, no = N("ShaderNodeMapping"), N("ShaderNodeTexNoise")
    mp.inputs["Scale"].default_value = (1, 1, 1.7)
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 3.4, 8
    L(tc.outputs["Generated"], mp.inputs[0])
    L(mp.outputs[0], no.inputs["Vector"])

    def math(op, a, b):
        m = N("ShaderNodeMath")
        m.operation = op
        for i, q in enumerate((a, b)):
            if isinstance(q, (int, float)):
                m.inputs[i].default_value = q
            else:
                L(q, m.inputs[i])
        return m.outputs[0]
    # blue high up and to the left, broken by cloud; white elsewhere
    v = math("ADD", math("MULTIPLY", sp.outputs["Z"], 1.25), math("MULTIPLY", sp.outputs["X"], -1.15))
    v = math("SUBTRACT", v, math("MULTIPLY", no.outputs["Fac"], .85))
    r = N("ShaderNodeValToRGB")
    E = r.color_ramp.elements
    E[0].position, E[0].color = .30, (*lin(240, 246, 244), 1)
    E[1].position, E[1].color = .98, (*lin(112, 168, 210), 1)
    E.new(.55).color = (*lin(196, 218, 236), 1)
    L(v, r.inputs["Fac"])
    lp, mx = N("ShaderNodeLightPath"), N("ShaderNodeMix")
    mx.data_type = "RGBA"
    L(lp.outputs["Is Camera Ray"], mx.inputs["Factor"])
    mx.inputs[6].default_value = (.62, .64, .66, 1)
    L(r.outputs["Color"], mx.inputs[7])
    L(mx.outputs[2], bg.inputs["Color"])
    s = bpy.data.lights.new("Sun", "SUN")
    s.energy, s.angle, s.color = 2.0, np.radians(35), (1, .95, .88)
    o = bpy.data.objects.new("Sun", s)
    o.rotation_euler = Vector((.30, .72, -.62)).to_track_quat("-Z", "Y").to_euler()
    h.col.objects.link(o)
    h.sc.view_settings.view_transform = "Standard"
    h.sc.use_nodes = True                                     # a little film contrast and colour
    ct = h.sc.node_tree
    ct.nodes.clear()
    rl, gm, hs, ex, co = (ct.nodes.new("CompositorNode" + q) for q in ("RLayers", "Gamma", "HueSat", "Exposure", "Composite"))
    gm.inputs["Gamma"].default_value = 1.14
    hs.inputs["Saturation"].default_value = 1.04
    ex.inputs["Exposure"].default_value = .12
    for p, q in ((rl, gm), (gm, hs), (hs, ex), (ex, co)):
        ct.links.new(p.outputs["Image"], q.inputs["Image"])
    for k, v in (("use_raytracing", True), ("ray_tracing_method", "SCREEN"), ("use_fast_gi", True), ("fast_gi_method", "AMBIENT_OCCLUSION_ONLY"),
                 ("fast_gi_distance", 3.0), ("use_shadows", True)):
        try:
            setattr(h.sc.eevee, k, v)
        except (AttributeError, TypeError):
            print("no", k)


def build(h):
    h.sc.render.engine = "BLENDER_EEVEE_NEXT"
    a, n = h.slots[0]
    c = h.cams[0]
    c.animation_data_clear()
    c.data.lens = 894.2 / 960 * 36
    ts = [k[0] for k in CAM]
    for t in range(n):
        c.location = hermite(ts, [k[1] for k in CAM], t)
        c.rotation_quaternion = Quaternion(hermite(ts, [k[2] for k in CAM], t).tolist()).normalized()
        c.keyframe_insert("location", frame=a + t)
        c.keyframe_insert("rotation_quaternion", frame=a + t)
    c.data.dof.use_dof = True
    c.data.dof.focus_distance, c.data.dof.aperture_fstop = 7, 5.6
    sky(h)
    estate(h)
    tower(h)
    block(h)
    green(h)
    mid = woman(h, a, n)
    boy(h, a, n)
    h.pivot = mid(55)

    def follow(sc, *_):                                          # the turned view orbits about the woman where she is now
        h.pivot = mid(min(max(sc.frame_current - a, 0), n - 1))
    bpy.app.handlers.frame_change_post.append(follow)
