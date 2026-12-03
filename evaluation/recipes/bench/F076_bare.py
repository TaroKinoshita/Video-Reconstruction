"""Edo street sword fight. Everything is placed from pixel positions read off the film frames (960x540),
with one still telephoto camera: focal F px, horizon row HZ, 1.0 m high."""
import bpy
import numpy as np

F, HZ, CX = 3000.0, 296.0, 480.0
FR = [10, 58, 107, 155, 204, 252]
nrm = lambda v: np.asarray(v, float) / (np.linalg.norm(v) + 1e-9)
A = lambda *v: np.array(v, float)
Z = A(0, 0, 1)


def px(u, v, D):
    return A((u - CX) * D / F, D, 1 - (v - HZ) * D / F)


# ------------------------------------------------------------------ materials
def nodes(m):
    nt = m.node_tree
    return nt, nt.nodes["Principled BSDF"]


def math(nt, op, *xs):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    for i, x in enumerate(xs):
        if isinstance(x, (int, float)):
            n.inputs[i].default_value = x
        else:
            nt.links.new(x, n.inputs[i])
    return n.outputs[0]


def mix(nt, fac, a, b):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    for k, x in ((0, fac), (6, a), (7, b)):
        if isinstance(x, (int, float)):
            n.inputs[k].default_value = x
        elif isinstance(x, tuple):
            n.inputs[k].default_value = (*x, 1)
        else:
            nt.links.new(x, n.inputs[k])
    return n.outputs[2]


def noise(nt, vec, scale, detail=4, rough=.5):
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
    n.inputs["Roughness"].default_value = rough
    nt.links.new(vec, n.inputs["Vector"])
    return n.outputs["Fac"]


def scaled(nt, vec, s):
    n = nt.nodes.new("ShaderNodeVectorMath")
    n.operation = "MULTIPLY"
    nt.links.new(vec, n.inputs[0])
    n.inputs[1].default_value = s
    return n.outputs[0]


def ramp(nt, x, lo, hi):
    n = nt.nodes.new("ShaderNodeMapRange")
    n.inputs[1].default_value, n.inputs[2].default_value = lo, hi
    nt.links.new(x, n.inputs[0])
    return n.outputs[0]


def bump(nt, b, hgt, strength, dist=.02):
    n = nt.nodes.new("ShaderNodeBump")
    n.inputs["Strength"].default_value, n.inputs["Distance"].default_value = strength, dist
    nt.links.new(hgt, n.inputs["Height"])
    nt.links.new(n.outputs[0], b.inputs["Normal"])


def cloth(h, name, rgb, kind="", rgb2=(0, 0, 0)):
    m = h.mat(name, rgb, .9, spec=.12)
    nt, b = nodes(m)
    skirt = name in ("navys", "ghak", "shak", "bhak", "khak")  # folds run down the legs
    uv = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv, sep.inputs[0])
    U, V = sep.outputs[0], sep.outputs[1]
    w = noise(nt, scaled(nt, uv, (24, 2.2, 1) if skirt else (9, 5, 1)), 1.6, 5, .6)
    col = mix(nt, ramp(nt, w, .3, .7), tuple(c * .62 for c in rgb), tuple(c * 1.3 for c in rgb))
    if kind == "stripe":
        wob = math(nt, "MULTIPLY", noise(nt, scaled(nt, uv, (70, 14, 1)), 1.0, 2), 1.1)
        s = math(nt, "SINE", math(nt, "MULTIPLY", math(nt, "ADD", math(nt, "MULTIPLY", U, 72.0), wob), 6.283))
        col = mix(nt, ramp(nt, s, -.6, .8), col, rgb2)
    if kind == "bands":
        s = math(nt, "SINE", math(nt, "MULTIPLY", V, 6.283 * 4))
        col = mix(nt, ramp(nt, s, .35, .6), col, rgb2)
    if kind == "speck":
        col = mix(nt, ramp(nt, noise(nt, scaled(nt, uv, (70, 45, 1)), 1.5, 3), .5, .62), col, rgb2)
    if kind in ("dots", "few"):
        vo = nt.nodes.new("ShaderNodeTexVoronoi")
        nt.links.new(scaled(nt, uv, (100, 66, 1)), vo.inputs["Vector"])
        vo.inputs["Scale"].default_value = 1
        rs = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(vo.outputs["Color"], rs.inputs[0])
        near = math(nt, "LESS_THAN", vo.outputs["Distance"], .30)
        if kind == "dots":  # a stream of petals from the waist to the wearer's left hem
            line = math(nt, "ADD", .25, math(nt, "MULTIPLY", V, .14))
            dd = math(nt, "ABSOLUTE", math(nt, "SUBTRACT", U, line))
            dens = math(nt, "MAXIMUM", math(nt, "SUBTRACT", .46, math(nt, "MULTIPLY", dd, 9.0)), .02)
        else:
            dens = math(nt, "ADD", .012, math(nt, "MULTIPLY", math(nt, "GREATER_THAN", V, .72), .07))
        col = mix(nt, math(nt, "MULTIPLY", near, math(nt, "LESS_THAN", rs.outputs[0], dens)), col, (.75, .78, .8))
    nt.links.new(col, b.inputs["Base Color"])
    bump(nt, b, noise(nt, scaled(nt, uv, (26, 2.4, 1) if skirt else (7, 5, 1)), 1.3, 2.2, .45), .9, .07)
    return m


def vcol(h, name, rough=.6, spec=.3):
    m = h.mat(name, (1, 1, 1), rough, spec=spec)
    nt, b = nodes(m)
    a = nt.nodes.new("ShaderNodeVertexColor")
    a.layer_name = "Col"
    nt.links.new(a.outputs[0], b.inputs["Base Color"])
    return m


# ------------------------------------------------------------------ people
def ik(a, c, l1, l2, pole):
    d = c - a
    L = np.linalg.norm(d)
    if L > .985 * (l1 + l2):
        c = a + d / L * .985 * (l1 + l2)
        d, L = c - a, .985 * (l1 + l2)
    t = d / L
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    p = nrm(pole - pole.dot(t) * t)
    return a + t * x + p * np.sqrt(max(l1 * l1 - x * x, 1e-5)), c


def bez(P, n):  # smooth path through a few points (Catmull-Rom)
    P = np.array(P)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for t in np.linspace(0, len(P) - 1 - 1e-6, n):
        i, f = int(t), t - int(t)
        a, b, c, d = Q[i:i + 4]
        out.append(.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3))
    return np.array(out)


class Body:
    """Collects lofted parts; the same calls in the same order give the same topology for every pose."""

    def __init__(self):
        self.V, self.F, self.M, self.UV, self.C, self.n = [], [], [], [], [], 0

    def grid(self, G, mat, col=(1, 1, 1), cap=True):
        G = np.array(G)
        r, s = G.shape[:2]
        k = self.n
        self.V.append(G.reshape(-1, 3))
        self.C.append(np.broadcast_to(np.array(col, float), (r, s, 3)).reshape(-1, 3))
        for i in range(r - 1):
            for j in range(s):
                q = (j + 1) % s
                self.F.append((k + i * s + j, k + i * s + q, k + (i + 1) * s + q, k + (i + 1) * s + j))
                self.M.append(mat)
                self.UV += [(j / s, i / (r - 1)), ((j + 1) / s, i / (r - 1)), ((j + 1) / s, (i + 1) / (r - 1)), (j / s, (i + 1) / (r - 1))]
        if cap:
            for rg, rev in ((0, 1), (r - 1, 0)):
                f = [k + rg * s + j for j in range(s)]
                self.F.append(tuple(f[::-1] if rev else f))
                self.M.append(mat)
                self.UV += [(.1, .5)] * s
        self.n += r * s

    def tube(self, P, rad, mat, col=(1, 1, 1), s=10, side=None, flat=1.0):
        P = np.array(P)
        T = np.gradient(P, axis=0)
        G = []
        for p, t, r in zip(P, T, np.broadcast_to(rad, len(P))):
            t = nrm(t)
            a = A(.31, .2, .93) if side is None else side
            e = nrm(np.cross(t, a))
            g = np.cross(e, t)
            th = np.arange(s) / s * 2 * np.pi
            G.append(p + r * (np.cos(th)[:, None] * e + flat * np.sin(th)[:, None] * g))
        self.grid(G, mat, col)


SKIN, HAIR = (.54, .315, .215), (.012, .009, .008)


def head(B, c, r, f, u, hero, mat):
    n, s = 46, 72
    ph = np.linspace(.02, np.pi - .02, n)[:, None]
    az = (np.arange(s) / s * 2 * np.pi - np.pi)[None]
    z = np.cos(ph) * np.ones_like(az)
    q = np.sin(ph)
    x, y = q * np.sin(az), q * np.cos(az)
    aa = np.abs(az) * np.ones_like(z)
    low = np.clip(-z, 0, 1)
    X = x * .076 * (1 - .22 * low ** 1.3)
    Y = y * (.094 - .012 * low) + .012 * low * (y > 0)
    Zz = z * .118
    g = lambda a0, z0, sa, sz: np.exp(-((aa - a0) / sa) ** 2 - ((z - z0) / sz) ** 2)
    out = .024 * g(0, -.2, .13, .13) + .012 * g(0, 0, .10, .16) - .009 * g(.38, .03, .18, .10) + .005 * g(.3, .2, .35, .07) \
        + .007 * g(0, -.52, .25, .07) + .009 * g(0, -.85, .5, .12) + .004 * g(.6, -.25, .25, .15) - .004 * g(0, -.4, .2, .04)
    Y = Y + out * np.clip(y + .2, 0, 1)
    C = np.ones((n, s, 3)) * SKIN
    C *= (1 - .18 * g(0, -.7, .9, .25))[..., None]
    C[g(0, -.52, .24, .035) > .45] = (.30, .10, .08)
    C[g(.38, .03, .17, .045) > .42] = (.03, .02, .018)
    C[g(.40, .19, .26, .035) > .42] = (.03, .02, .015)
    C *= (1 - .35 * g(.17, .0, .06, .12))[..., None]
    hair = (z > .5) | ((aa > .74) & (z > .22)) | ((aa > 1.12) & (z > -.05)) | ((aa > 1.55) & (z > -.55))
    ear = (np.abs(aa - 1.5) < .2) & (np.abs(z + .12) < .16)
    if hero:
        shaved = (np.abs(X) < .046) & (y > -.45) & (z > .3)
        C[shaved] = (.47, .30, .22)
        hair &= ~shaved
    hair &= ~ear
    C[hair] = HAIR
    k = 1 + hair * (.13 + .07 * (aa > .9) + (0 if hero else .02) * (z > .3))
    X, Y, Zz = X * k, Y * k, Zz * k
    B.grid(c + X[..., None] * r + Y[..., None] * f + Zz[..., None] * u, mat, C)
    L = lambda a, b, d: c + a * r + b * f + d * u
    for sg in (-1, 1):
        B.tube(bez([L(sg * .073, -.005, .012), L(sg * .079, -.010, -.012), L(sg * .071, 0, -.045)], 5), [.006, .012, .013, .010, .005], mat, SKIN, 8)
    top = .125 if hero else .143
    B.tube(bez([L(0, -.085, .075), L(0, -.088, top - .01), L(0, -.055, top + .022), L(0, .035, top + .008)], 10),
           [.012, .014, .015, .017, .019, .018, .017, .016, .015, .012], mat, HAIR, 10)
    B.tube([L(0, -.093, top - .022), L(0, -.083, top - .006)], .018, mat, (.5, .5, .45), 10)


def person(p, hero):
    """Materials: 0 skin/hair/feet (vertex colour), 1 top, 2 lower garment, 3 belt, 4 collar, 5 blade, 6 black lacquer."""
    B = Body()
    P, N = p["pv"].copy(), p["nk"].copy()
    for q in ("rf", "lf"):  # bend down when a standing foot would not reach the ground
        o = p[q] - P
        if p[q][2] < .12 and P[2] > .6:
            side = min(np.hypot(o[0], o[1]) - .05, .75)
            low = max(0, -o[2] - .03 - np.sqrt(.925 ** 2 - max(side, 0) ** 2))
            P[2] -= min(low, .16)
            N[2] -= min(low, .16)
    u = nrm(N - P)
    f = nrm(p["f"] - p["f"].dot(u) * u)
    r = np.cross(f, u)
    L = np.clip(np.linalg.norm(N - P), .46, .60)
    N = P + u * L
    th = np.arange(44) / 44 * 2 * np.pi

    def ring(c, w, d, e=.82, e1=r, e2=f):
        a, b = np.cos(th), np.sin(th)
        w, d = np.broadcast_to(w, 44), np.broadcast_to(d, 44)
        return c + (w * np.sign(a) * np.abs(a) ** e)[:, None] * e1 + (d * np.sign(b) * np.abs(b) ** e)[:, None] * e2
    prof = [(.12, .165, .13, 0), (.22, .185, .15, 0), (.32, .19, .155, 0), (.45, .19, .152, 0), (.6, .205, .15, 0), (.74, .215, .145, -.008),
            (.85, .208, .13, -.015), (.93, .165, .11, -.02), (.965, .115, .08, -.03), (.985, .075, .055, -.035)]
    ts = np.linspace(0, len(prof) - 1, 34)
    G = []
    for t_ in ts:
        t, w, d, o = (np.interp(t_, range(len(prof)), [q[k] for q in prof]) for k in range(4))
        wr = 1 + .035 * (t < .93) * np.sin(5 * th + 9 * t) * np.sin(13 * t + 2 * th)
        G.append(ring(P + u * t * L + f * o, w * wr, d * wr))
    B.grid(G, 1)
    T = lambda a, t, d: P + r * a + u * t * L + f * d
    # neck, head, chest opening and collar bands
    hf = p["hf"]
    hc = N + nrm(p["hd"] - N) * .155
    hu = nrm(nrm(hc - N) * .6 + u * .4)
    hf = nrm(hf - hf.dot(hu) * hu)
    hr = np.cross(hf, hu)
    B.tube([N - u * .05, N + (hc - N) * .4, hc - hu * .04], [.062, .055, .055], 0, SKIN, 14)
    vee = np.array([T(-.055, 1.0, .062), T(-.045, .9, .118), T(0, .70, .1495), T(.045, .9, .118), T(.055, 1.0, .062)])
    B.grid([vee, vee + f * .006], 0, SKIN)
    for sg, o in ((-1, .004), (1, .013)):
        path = bez([T(sg * .02, 1.07, -.085), T(sg * .075, 1.06, -.02), T(sg * .062, .97, .085), T(sg * .035, .84, .140 + o),
                    T(-sg * .04, .6, .150 + o), T(-sg * .10, .36, .145 + o)], 18)
        for q, off, mt in ((.024, 0, 4), (.017, 1, 0)):  # the collar and the white under-collar inside it
            G = []
            for i, c in enumerate(path):
                t = nrm(path[min(i + 1, 17)] - path[max(i - 1, 0)])
                ax = c - (P + u * (c - P).dot(u))
                w = nrm(np.cross(t, nrm(ax)))
                o2 = np.cross(w, t)
                o2 = o2 if o2.dot(ax) > 0 else -o2
                cc = c + (T(0, .9, 0) - c) * .10 * off
                G.append([cc + w * q, cc + o2 * .010, cc - w * q, cc - o2 * .012])
            B.grid(G, mt, (.45, .44, .42))
    # arms
    for sg, k in ((1, "rh"), (-1, "lh")):
        S = N - u * .075 + r * sg * .165
        E, H = ik(S, p[k], .29, .27, -.9 * Z + r * sg * .55 - f * .5)
        p[k + "_"] = H
        path = bez([S - r * sg * .05, S + (E - S) * .35, E, E + (H - E) * .86], 16)
        G = []
        for i, c in enumerate(path):
            v = i / 15
            t = nrm(path[min(i + 1, 15)] - path[max(i - 1, 0)])
            dn = -Z - .25 * f
            dn = nrm(dn - dn.dot(t) * t)
            vv = max(0, (v - .3) / .7)
            hh, tk = .105 + .115 * vv ** 1.2, .10 - .045 * vv
            off = .165 * vv ** 1.3 * np.sqrt(max(.1, 1 - t[2] ** 2))
            wr = .009 * np.sin(17 * v + 3 * np.sin(th + sg)) * (v > .1)
            G.append(ring(c + dn * off, hh + wr, tk + wr, 1.0, dn, np.cross(t, dn)))
        c = path[-1]
        G += [c + (G[-1] - c) * .95 - t * .004, c + (G[-1] - c) * .5 - t * .12]
        B.grid(G, 1)
        d = nrm(H - E)
        B.tube([E, E + (H - E) * .45, E + (H - E) * .88, H - d * .02, H + d * .025, H + d * .055, H + d * .07],
               [.048, .045, .031, .036, .046, .038, .015], 0, SKIN, 12, flat=.8)
        B.tube([H - d * .01, H + d * .02 + Z * .03 - r * sg * .02, H + d * .05 + Z * .035 - r * sg * .02], [.016, .014, .009], 0, SKIN, 8)
    head(B, hc, hr * 1.1, hf * 1.1, hu * 1.06, hero, 0)
    # skirt or hakama: the hull of two wide legs
    legs = []
    for k, s in (("rf", 1), ("lf", -1)):
        hp = P + r * s * .085 - u * .02
        K, An = ik(hp, p[k], .48, .47, f + r * s * (.12 if hero else .3) + Z * .1)
        legs.append((hp, K, An))
    W0 = P + u * (.19 if hero else .30) * L
    n, s = 34, 192
    a = np.arange(s) / s * 2 * np.pi
    km, am = (legs[0][1] + legs[1][1]) / 2, (legs[0][2] + legs[1][2]) / 2
    G = []
    for i in range(n):
        v = i / (n - 1)
        C = []
        for hp, K, An in legs:
            end = K + (An - K) * (.86 if hero else 1.06)
            C.append(np.array([np.interp(v, [0, .18, .58, 1], [W0[j], hp[j], K[j], end[j]]) for j in range(3)]))
        d = nrm(nrm(km - P) * (1 - v) + nrm(am - P) * v - .2 * u)
        e1 = nrm(r - r.dot(d) * d)
        e2 = np.cross(e1, d) * (1 if np.cross(e1, d).dot(np.cross(u, r)) > 0 else -1)
        if np.cross(e1, d).dot(f) < 0 and abs(np.cross(e1, d).dot(f)) > .15:
            e2 = -np.cross(e1, d)
        nn = np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2
        gap = C[0] - C[1]
        w = 1 / (1 + np.exp(-np.clip((7 if hero else 5) * nn.dot(gap) / max(np.linalg.norm(gap), .12), -30, 30)))
        rad = np.interp(v, [0, .08, .25, .6, 1], [.15, .165, .165, .135, .125] if hero else [.145, .165, .185, .175, .155])
        dep = .86 if v < .3 else 1.0
        sq = np.sin(a * 22)
        fold = (.016 * min(1, v * 4) * np.sign(sq) * np.abs(sq) ** .6 * (1 - .5 * v) + .030 * v * np.sin(5 * a + 5 * v + 1.2 * np.sin(2 * a)) + .016 * np.sin(13 * a + 9 * v) * v) * (.15 if hero else 1) \
            + (.012 if hero else .02) * v * np.sin(a * 9 + 1.5 * np.sin(3 * v))
        slit = 1 - (.1 if hero else .5) * v ** .7 * 4 * w * (1 - w) * min(1, np.linalg.norm(gap) * 2)
        R = (rad + fold) * slit * (np.abs(np.cos(a)) + dep * (1 - np.abs(np.cos(a))))
        g = C[0] * w[:, None] + C[1] * (1 - w)[:, None] + nn * R[:, None]
        # the cloth rises between the legs when they are apart
        g = g + u * (4 * w * (1 - w) * v ** 4 * (.2 if hero else .22) * np.linalg.norm(gap))[:, None]
        g = g + u * ((.02 * np.sin(3 * a + 1) + .012 * np.sin(8 * a)) * v ** 6)[:, None]
        g[:, 2] = np.maximum(g[:, 2], .025 + .01 * np.sin(a * 7))
        G.append(g)
    m = G[-1].mean(0)
    inner = [m + (G[-1] - m) * .95 + Z * .01, m + (G[-1] - m) * .7 + Z * .22]
    inner[1][:, 2] = np.maximum(inner[1][:, 2], .05)
    B.grid(G, 2, cap=False)
    B.grid([G[-1]] + inner, 2)
    edge = np.array([g[int(s * np.interp(i, [0, n - 1], [.29, .232]))] for i, g in enumerate(G)])
    B.tube(edge[2:], .011 if hero else .003, 4, s=6)
    if hero:  # pale lining showing at the hem, as the flap opens
        k0 = int(s * .232)
        B.grid([[G[i][k0 + 1] + f * .006, G[i][k0 - int(1 + 13 * ((i - 20) / 13) ** 1.5)] + f * .008] for i in range(20, n)], 0, (.13, .13, .16))
    b0, b1 = (.14, .36) if hero else (.20, .34)
    B.grid([ring(P + u * t * L, w, d, .9) for t, w, d in [(b0 + (b1 - b0) * q, .192 - .012 * abs(2 * q - 1) ** 6, .162 - .012 * abs(2 * q - 1) ** 6) for q in np.linspace(0, 1, 11)]], 3)
    if hero:  # knot at the back
        B.tube([T(-.07, .28, -.17), T(0, .28, -.185), T(.07, .28, -.17)], [.04, .05, .04], 3, s=10)
    else:     # stiff back board and the front knot
        q = np.array([T(-.10, .3, -.162), T(.10, .3, -.162), T(.07, .46, -.163), T(-.07, .46, -.163)])
        B.grid([q, q - f * .012], 3)
        B.tube([T(-.05, .27, .17), T(0, .27, .185), T(.05, .27, .17)], [.02, .03, .02], 3, s=8)
    # shins and feet
    for (hp, K, An), sg in zip(legs, (1, -1)):
        c = SKIN if hero else (.012, .012, .014)
        B.tube([K, K + (An - K) * .4, K + (An - K) * .85, An - Z * .02], [.055, .058, .040, .040], 0, c, 12)
        fd = f + r * sg * .45
        shin = nrm(An - K)
        if An[2] < .16:
            dn, fd = -Z, nrm(fd * A(1, 1, 0))
        else:
            dn, fd = shin, nrm(fd - fd.dot(shin) * shin)
        Q = [An - fd * .055 + dn * .04, An - fd * .03 + dn * .035, An + fd * .05 + dn * .035, An + fd * .12 + dn * .05, An + fd * .17 + dn * .055, An + fd * .19 + dn * .058]
        B.tube(Q, [.018, .040, .046, .046, .036, .014], 0, c, 12, side=dn, flat=.62)
        B.tube([x + dn * .028 for x in (Q[0], Q[1], Q[3], Q[4], Q[5])], [.02, .045, .052, .045, .02], 0, (.5, .45, .38) if hero else (.10, .09, .08), 12, side=dn, flat=.18)
    # sword in the hand, scabbards at the left hip
    H, d = p["rh_"], nrm(p["sw"])
    wd = nrm(np.cross(d, A(0, 1, 0)) + .001 * Z)
    wd = wd if wd[2] < 0 else -wd
    td = np.cross(d, wd)
    B.tube([H - d * .16, H - d * .05, H + d * .08], .015, 6, s=8)
    B.tube([H + d * .08, H + d * .087], .037, 6, s=14)
    G = []
    for t in np.linspace(0, 1, 14):
        c = H + d * (.085 + .72 * t) + wd * .022 * (1 - (2 * t - 1) ** 2)
        q = .0135 - .003 * t if t < .97 else .003
        G.append([c + wd * q, c + td * .004, c - wd * q, c - td * .004])
    B.grid(G, 5)
    for ln, o, go in ((.74, 0, 1), (.48, .035, hero)):
        s0 = T(-.185 - o, .24, .10)
        dr = -f * .72 - r * .42 - u * .55
        dr = nrm(A(dr[0], dr[1], min(dr[2], .03)))
        B.tube([s0 - dr * .04, s0 + dr * (ln if go else .1)], .017, 6, s=8)
    return B


def make_person(h, name, K, mats, hero=False):
    a0 = h.slots[0][0]
    raw = []
    for k in K:  # pixels -> metres
        g = [F / (k[q][1] - HZ) for q in ("rf", "lf") if len(k[q]) == 2]
        D = k.get("D") or float(np.mean(g))
        P = {}
        yaw, hy = np.radians(k["yaw"]), np.radians(k.get("hy", k["yaw"]))
        f = nrm(A(np.sin(yaw), np.cos(yaw), k.get("fz", 0)))
        for q in ("hd", "nk", "pv", "rh", "lh", "rf", "lf"):
            v = k[q]
            if q in ("rf", "lf") and len(v) == 2:
                d = F / (v[1] - HZ)
                P[q] = A((v[0] - CX) * d / F, d, .085)
            else:
                P[q] = px(v[0], v[1], D + (v[2] if len(v) > 2 else (f[1] * .27 if q in ("rh", "lh") else 0)))
        P["f"], P["hf"] = f, A(np.sin(hy), np.cos(hy), k.get("hz", -.05))
        tip = k["tip"]
        o = px(tip[0], tip[1], P["rh"][1]) - P["rh"]
        o[1] = (tip[2] if len(tip) > 2 else 1) * np.sqrt(max(.80 ** 2 - o[0] ** 2 - o[2] ** 2, 0))
        P["sw"] = nrm(o)
        raw.append(P)
    times, poses = [], []
    for i in range(len(FR) - 1):
        p0, p1 = raw[i], raw[i + 1]
        for j in range(8 + (i == len(FR) - 2)):
            t = j / 8
            e = t * t * (3 - 2 * t)
            P = {q: p0[q] * (1 - e) + p1[q] * e for q in p0}
            for q, ms in (("rf", (0, .5, .5, 1, 1)), ("lf", (0, 0, .5, .5, 1))):  # the feet take turns: two steps each
                m = np.interp(t, (0, .25, .5, .75, 1), ms)
                P[q] = p0[q] * (1 - m) + p1[q] * m
                if m * 4 % 2 > .1:
                    P[q][2] += .08 * min(1, np.linalg.norm(p1[q] - p0[q]) / .5)
            times.append(FR[i] + (FR[i + 1] - FR[i]) * t)
            poses.append(P)
    Bs = [person(dict(P), hero) for P in poses]
    B = Bs[0]
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.concatenate(B.V).tolist(), [], B.F)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", B.M)
    me.polygons.foreach_set("use_smooth", [m != 5 for m in B.M])
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", np.array(B.UV, np.float32).ravel())
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    C = np.concatenate(B.C)
    ca.data.foreach_set("color", np.c_[C, np.ones(len(C))].astype(np.float32).ravel())
    ob = bpy.data.objects.new(name, me)
    h.col.objects.link(ob)
    for i, b in enumerate(Bs):
        kb = ob.shape_key_add(name=f"p{i}", from_mix=False)
        kb.data.foreach_set("co", np.concatenate(b.V).astype(np.float32).ravel())
        kb.interpolation = "KEY_LINEAR"
    sk = me.shape_keys
    sk.use_relative = False
    for t, kb in zip(times, sk.key_blocks):
        sk.eval_time = kb.frame
        sk.keyframe_insert("eval_time", frame=a0 + t)
    for fc in sk.animation_data.action.fcurves:
        for q in fc.keyframe_points:
            q.interpolation = "LINEAR"
    return ob


# Poses read off the film: pixel positions (head, neck, pelvis, right/left hand, right/left sole), yaw 0 = away, 90 = right, 180 = to camera
HERO = [
    dict(yaw=80, hd=(428, 208), nk=(432, 234), pv=(440, 312), rh=(462, 293), lh=(464, 250), rf=(438, 441), lf=(425, 438), tip=(350, 345)),
    dict(yaw=188, hy=196, hd=(479, 182), nk=(485, 211), pv=(493, 310), rh=(449, 314), lh=(522, 288), rf=(455, 478), lf=(522, 477), tip=(370, 331, -1)),
    dict(yaw=192, hy=172, hd=(467, 178), nk=(472, 209), pv=(484, 308), rh=(401, 203), lh=(432, 222, -.35), rf=(460, 478), lf=(536, 476), tip=(287, 95)),
    dict(yaw=188, hy=183, hd=(483, 182), nk=(485, 212), pv=(491, 310), rh=(434, 203), lh=(436, 236), rf=(457, 478), lf=(550, 477), tip=(443, 140, 1)),
    dict(yaw=182, hd=(481, 181), nk=(485, 212), pv=(491, 311), rh=(466, 307), lh=(494, 307), rf=(462, 478), lf=(535, 476), tip=(395, 325, -1)),
    dict(yaw=165, hd=(468, 178), nk=(462, 208), pv=(468, 311), rh=(468, 232), lh=(470, 205), rf=(447, 476), lf=(480, 470), tip=(470, 140, 1))]
GREEN = [
    dict(yaw=-55, hd=(623, 168), nk=(637, 198), pv=(662, 298), rh=(606, 317), lh=(600, 319), rf=(690, 475), lf=(655, 462), tip=(490, 338)),
    dict(yaw=22, hy=55, hd=(158, 165), nk=(150, 194), pv=(135, 298), rh=(232, 325), lh=(62, 318, .05), rf=(225, 508), lf=(70, 514), tip=(365, 222)),
    dict(yaw=45, hy=60, hd=(154, 152), nk=(135, 182), pv=(98, 295), rh=(165, 285), lh=(160, 290), rf=(112, 506), lf=(62, 502), tip=(259, 240)),
    dict(yaw=55, hy=75, hd=(224, 176), nk=(218, 206), pv=(195, 312), rh=(281, 293), lh=(272, 300), rf=(190, 490), lf=(100, 487), tip=(340, 190)),
    dict(yaw=140, hy=140, hz=-.6, hd=(48, 192), nk=(36, 222), pv=(20, 318), rh=(-30, 330), lh=(131, 325), rf=(-25, 498), lf=(20, 502), tip=(-120, 380)),
    dict(yaw=90, fz=-40, hy=90, hz=-1.2, D=13.2, hd=(315, 462), nk=(268, 470), pv=(100, 458), rh=(285, 510, -.2), lh=(372, 473, .25), rf=(-95, 505, -.1), lf=(-100, 498, .2), tip=(345, 490, 1))]
STRIPE = [
    dict(yaw=40, hd=(-120, 160), nk=(-125, 190), pv=(-130, 298), rh=(-70, 290), lh=(-75, 292), rf=(-100, 505), lf=(-160, 515), tip=(0, 250)),
    dict(yaw=20, hy=35, hd=(290, 173), nk=(290, 203), pv=(306, 305), rh=(345, 265), lh=(255, 320), rf=(340, 525), lf=(285, 530), tip=(368, 220, 1)),
    dict(yaw=18, hy=45, hd=(195, 163), nk=(186, 194), pv=(176, 298), rh=(232, 304), lh=(222, 306), rf=(200, 530), lf=(135, 533), tip=(392, 258)),
    dict(yaw=16, hy=30, hd=(177, 170), nk=(174, 200), pv=(168, 300), rh=(230, 287), lh=(222, 290), rf=(200, 528), lf=(125, 531), tip=(262, 248, 1)),
    dict(yaw=38, hy=55, hd=(397, 187), nk=(390, 217), pv=(358, 312), rh=(437, 304), lh=(430, 307), rf=(385, 502), lf=(312, 490), tip=(537, 180)),
    dict(yaw=-15, hy=-35, hd=(650, 205), nk=(672, 228), pv=(718, 318), rh=(758, 255, .1), lh=(610, 302, .1), rf=(752, 452, -.2), lf=(682, 474), tip=(680, 330))]
BROWN = [
    dict(yaw=205, hd=(603, 207), nk=(606, 234), pv=(612, 320), rh=(568, 292), lh=(640, 300), rf=(590, 405, .5), lf=(622, 448), tip=(474, 363)),
    dict(yaw=-105, hy=-100, hz=-.2, hd=(752, 178), nk=(770, 206), pv=(785, 314), rh=(677, 314, .1), lh=(813, 318, -.25), rf=(776, 507), lf=(838, 506), tip=(619, 187)),
    dict(yaw=-18, hy=-45, hd=(765, 147), nk=(778, 178), pv=(785, 297), rh=(712, 285), lh=(706, 292), rf=(795, 525), lf=(752, 523), tip=(661, 208)),
    dict(yaw=-22, hy=-50, hd=(759, 154), nk=(770, 186), pv=(783, 300), rh=(694, 282), lh=(700, 296), rf=(800, 524), lf=(750, 522), tip=(683, 228)),
    dict(yaw=-15, hy=-40, hd=(674, 156), nk=(682, 186), pv=(692, 293), rh=(604, 250), lh=(594, 238), rf=(738, 480, -.15), lf=(640, 508), tip=(600, 170, 1)),
    dict(yaw=-50, hy=-70, hd=(540, 162), nk=(550, 192), pv=(552, 305), rh=(500, 225), lh=(470, 212), rf=(652, 490), lf=(482, 488), tip=(530, 330, 1))]
BLACK = [
    dict(yaw=55, hy=85, hd=(418, 187), nk=(403, 215), pv=(376, 308), rh=(424, 324), lh=(415, 318), rf=(412, 475), lf=(306, 425, -.1), tip=(568, 379)),
    dict(yaw=40, hd=(320, 182), nk=(318, 207), pv=(318, 305), rh=(345, 270), lh=(340, 275), rf=(345, 478), lf=(305, 480), tip=(366, 225)),
    dict(yaw=-60, hy=-75, hd=(895, 182), nk=(907, 211), pv=(925, 312), rh=(838, 285), lh=(842, 292), rf=(935, 500), lf=(868, 497), tip=(760, 235)),
    dict(yaw=-55, hy=-70, hd=(903, 197), nk=(915, 226), pv=(942, 320), rh=(872, 300), lh=(868, 305), rf=(985, 500), lf=(918, 498), tip=(800, 260)),
    dict(yaw=15, hy=60, hz=.3, hd=(268, 192), nk=(256, 216), pv=(248, 318), rh=(282, 184), lh=(215, 185), rf=(272, 482), lf=(195, 483), tip=(296, 225, 1)),
    dict(yaw=35, hy=70, hz=-.5, D=15.4, hd=(172, 362), nk=(160, 390), pv=(130, 462), rh=(205, 450), lh=(50, 412, .1), rf=(215, 478, .3), lf=(190, 480, .5), tip=(260, 480))]


# ------------------------------------------------------------------ set
def leaf_cloud(h, name, P, D, size, mat, seed=0):
    """Many narrow leaf quads at P pointing along D."""
    R = np.random.RandomState(seed)
    P, D = np.array(P), np.array(D, float)
    n = len(P)
    D = D / (np.linalg.norm(D, axis=1, keepdims=True) + 1e-9)
    S = np.cross(D, R.normal(size=(n, 3)))
    S /= np.linalg.norm(S, axis=1, keepdims=True) + 1e-9
    L = size * R.uniform(.7, 1.3, n)[:, None]
    V = np.stack([P, P + D * L * .5 + S * L * .16, P + D * L, P + D * L * .5 - S * L * .16], 1).reshape(-1, 3)
    return h.mesh(name, V, np.arange(4 * n).reshape(-1, 4), mat)


def leafmat(h, name, c0, c1):
    m = h.mat(name, c0, .55, spec=.35)
    nt, b = nodes(m)
    g = nt.nodes.new("ShaderNodeNewGeometry")
    nt.links.new(mix(nt, g.outputs["Random Per Island"], c0, c1), b.inputs["Base Color"])
    return m


def willow(h, name, c, rad, top, bot, n, mat, seed):
    R = np.random.RandomState(seed)
    P, D = [], []
    for _ in range(n):
        an, q = R.uniform(0, 6.28), rad * np.sqrt(R.uniform(.05, 1))
        x, y = c[0] + q * np.cos(an), c[1] + q * np.sin(an) * .7
        z0, z1 = top - .8 * (q / rad) ** 2 * R.uniform(.5, 1), bot + R.gamma(2, .35)
        m = int((z0 - z1) / .06)
        for k in range(max(m, 0)):
            t = k / m
            P.append((x + .25 * t * np.cos(an) + R.normal() * .03, y + R.normal() * .03, z0 - (z0 - z1) * t))
            D.append((R.normal() * .45, R.normal() * .45, -1))
    leaf_cloud(h, name, P, D, .11, mat, seed)


def tree(h, name, c, R0, n, mat, trunk, seed, size=.16):
    R = np.random.RandomState(seed)
    cl = np.array(c) + R.normal(size=(40, 3)) * R0 * .5
    P = cl[R.randint(0, 40, n)] + R.normal(size=(n, 3)) * R0 * .2
    leaf_cloud(h, name, P, R.normal(size=(n, 3)) + A(0, 0, -.6), size, mat, seed)
    h.tube(name + "_t", [[(c[0], c[1], 0), tuple(c)]] + [[(c[0], c[1], c[2] * .6), tuple(q)] for q in cl[:14]], .07, trunk)


def tiles(h, name, p0, p1, up, mat, pitch=.26, r=.055):
    """Tiled roof plane: eave line p0-p1, slope vector up; round tile rows run up the slope."""
    p0, p1, up = A(*p0), A(*p1), A(*up)
    n = max(2, int(np.linalg.norm(p1 - p0) / pitch))
    e = nrm(np.cross(p1 - p0, up))
    e = e if e[2] > 0 else -e
    s = np.linspace(0, 1, n * 6 + 1)
    V = [p0 + (p1 - p0) * q + up * t + e * r * max(0, np.sin(q * n * 2 * np.pi)) * 1.3 for t in (0, 1) for q in s]
    m = len(s)
    Fc = [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)]
    k = len(V)
    V += [p0 - Z * .08, p1 - Z * .08, p1 + up - Z * .08, p0 + up - Z * .08]
    Fc += [(k, k + 1, k + 2, k + 3), (0, m - 1, k + 1, k), (0, k, k + 3, m), (m - 1, 2 * m - 1, k + 2, k + 1)]
    h.mesh(name, V, Fc, mat)
    c = [p0 + (p1 - p0) * (i + .25) / n + e * .01 for i in range(n)]
    h.tube(name + "_e", [[tuple(q - nrm(up) * .02), tuple(q + nrm(up) * .02)] for q in c], r, mat)
    h.tube(name + "_r", [tuple(p0 + up + Z * .05), tuple(p1 + up + Z * .05)], .10, mat)


def wood(h, name, rgb, sc=(6, 6, .7)):
    if name in h.mats:
        return h.mats[name]
    m = h.mat(name, rgb, .75, spec=.2)
    nt, b = nodes(m)
    ob = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    w = noise(nt, scaled(nt, ob, sc), 3.0, 8, .65)
    w2 = noise(nt, ob, .9, 3)
    c = mix(nt, ramp(nt, w, .3, .7), tuple(x * .55 for x in rgb), tuple(x * 1.4 for x in rgb))
    c = mix(nt, math(nt, "MULTIPLY", ramp(nt, w2, .5, .75), .5), c, tuple(x * .5 for x in rgb))
    nt.links.new(c, b.inputs["Base Color"])
    bump(nt, b, w, .3, .01)
    return m


def building(h):
    s = lambda u: 93.3 * (1 + 4.7e-4 * (u - 245))
    g = lambda u: A((u - CX) / s(u), F / s(u))
    O, e = g(507), nrm(g(960) - g(245))
    n = A(e[1], -e[0])
    n = n if n[1] < 0 else -n

    def at(u, v=HZ, b=0.0):  # image point on the plane b metres in front of the facade -> (along, height)
        q = A((u - CX) / F, 1)
        D = (O.dot(n) + b) / q.dot(n)
        return (q * D - O).dot(e), 1 - (v - HZ) * D / F

    def depth(u, a):  # how far in front (b) image column u is where the distance along the facade is a
        q = A((u - CX) / F, 1)
        D = (O.dot(e) + a) / q.dot(e)
        return (q * D - O).dot(n)

    def bx(name, items, mat, bevel=0.0):  # (a0, b0, z0, a1, b1, z1)
        V, Fc = [], []
        for a0, b0, z0, a1, b1, z1 in items:
            k = len(V)
            b0, b1 = max(b0, b1), min(b0, b1)  # keeps the faces pointing outwards
            for z in (z0, z1):
                for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1)):
                    V.append((*(O + e * a + n * b), z))
            Fc += [(k, k + 3, k + 2, k + 1), (k + 4, k + 5, k + 6, k + 7)] + [(k + i, k + (i + 1) % 4, k + 4 + (i + 1) % 4, k + 4 + i) for i in range(4)]
        ob = h.mesh(name, V, Fc, mat)
        if bevel:
            m = ob.modifiers.new("b", "BEVEL")
            m.width = bevel
        return ob
    W3 = lambda a, b, z: (*(O + e * a + n * b), z)
    dark = wood(h, "beam", (.024, .016, .012))
    post = wood(h, "post", (.031, .022, .017))
    red = wood(h, "board", (.165, .095, .063), (9, 9, 1))
    brn = wood(h, "board2", (.070, .046, .034), (9, 9, 1))
    pl = h.mat("plaster", (.72, .65, .48), .95, noise=.07, scale=1.3)
    stone = h.mat("stone", (.36, .30, .215), .95, noise=.22, scale=2.2)
    tile = h.mat("tile", (.085, .088, .095), .6, noise=.4, scale=3)
    paper = h.mat("paper", (.85, .80, .72), .9, noise=.1)
    black = h.mat("inside", (.012, .009, .008), .9)
    aL, aR0 = at(243)[0], at(838)[0]
    aR1 = aR0 + 14
    zl, zb = 2.13, .48
    B2 = depth(694, 0)  # the gate recess: its left side wall ends at column 694
    bx("wall", [(aL, -6, 0, 0, 0, 5.2), (aR0, -6, 0, aR1, 0, 5.2), (0, B2 - .2, 0, aR0, B2, 5.2)], pl)
    # sloping stone base
    for i, (a0, a1) in enumerate(((aL - .28, .1), (aR0 - .3, aR1))):
        V = [W3(a0, .32, 0), W3(a1, .32, 0), W3(a1, .12, zb), W3(a0 + .2, .12, zb), W3(a0, -5, 0), W3(a1, -5, 0), W3(a1, -5, zb), W3(a0 + .2, -5, zb)]
        h.mesh(f"base{i}", V, [(0, 1, 2, 3), (3, 2, 6, 7), (4, 0, 3, 7), (1, 5, 6, 2)], stone)
        h.tube(f"joint{i}", [[W3(a, .325, 0), W3(a, .125, zb)] for a in np.arange(a0 + .5, a1, .62)], .005, dark)
    # boarded lower wall
    ps = [at(u)[0] for u in (248, 324, 415, 501)]
    pan = list(zip(ps[:-1], ps[1:], [red] * 3)) + [(aR0 + .12 + 1.05 * i, aR0 + .12 + 1.05 * (i + 1), brn) for i in range(12)]
    P_, S_ = [], []
    for k, (a0, a1, m) in enumerate(pan):
        bx(f"pan{k}", [(a0, 0, zb, a1, .05, zl)], m)
        P_.append((a0 - .045, 0, zb, a0 + .045, .11, zl))
        S_ += [(a0 + (a1 - a0) * j / 4 - .016, .05, zb + .13, a0 + (a1 - a0) * j / 4 + .016, .085, zl - .05) for j in (1, 2, 3)]
        S_ += [(a0, .05, z - .012, a1, .075, z + .012) for z in np.linspace(zb + .13, zl - .08, 6)[1:-1]]
    bx("slats", S_, post)
    bx("posts", P_, dark)
    bx("rail", [(aL - .05, -.02, zl - .03, .06, .17, zl + .05), (aR0 - .08, -.02, zl - .03, aR1, .17, zl + .05),
                (aL, 0, zl - .12, 0, .10, zl - .03), (aR0, 0, zl - .12, aR1, .10, zl - .03)], post)
    bx("sill", [(aL, 0, zb - .02, 0, .13, zb + .12), (aR0, 0, zb - .02, aR1, .13, zb + .12)], brn)
    # upper frame: corner posts and a cross beam
    za, zc = at(245, 98)[1], at(245, 74)[1]
    bx("frame", [(aL - .06, -.1, zl, aL + .10, .06, 5.2), (aL, 0, za, 0, .05, zc), (aR0, 0, za, aR1, .05, zc), (aL, 0, 4.25, 0, .06, 5.2), (aR0, 0, 4.25, aR1, .06, 5.2)], post)
    bx("corner", [(-.10, -.15, .1, .10, .14, 5.2), (aR0 - .08, -.3, .1, aR0 + .12, .10, 5.2)], dark, .01)
    # louvre windows
    for k, (u0, u1, v0, v1) in enumerate(((436, 492, 90, 172), (874, 931, 52, 144))):
        a0, a1, um = at(u0)[0], at(u1)[0], (u0 + u1) / 2
        z1, z0 = at(um, v0)[1], at(um, v1)[1]
        bx(f"lvp{k}", [(a0, 0, z0, a1, .03, z1)], h.mat("white", (.62, .60, .55), .9))
        t = np.linspace(z0 + .16, z1 - .06, 5)
        bx(f"lv{k}", [(a0 - .05, 0, z1 - .05, a1 + .05, .13, z1 + .04), (a0, 0, z0, a0 + .09, .10, z1), (a1 - .09, 0, z0, a1, .10, z1), (a0, 0, z0 + .06, a1, .09, z0 + .13)] +
           [(a0, .02, z, a1, .09, z + .075) for z in t[:-1]], post)
    # bay windows with bars and a small tiled roof
    bb = depth(373, at(414)[0])
    r0 = at(929, 0, bb)[0]
    for k, (a0, a1, ur, vb, vt) in enumerate(((at(283, 0, bb)[0], at(414)[0], 328, 166, 36), (r0, r0 + 1.9, 940, 120, -20))):
        z0, z1 = at(ur, vb, bb)[1], at(ur, vt, bb)[1]
        w = a1 - a0
        bx(f"bay{k}", [(a0 + .03, 0, z0 + .1, a1 - .03, bb - .062, z1)], paper)
        bx(f"bays{k}", [(a1 - .06, 0, z0 + .05, a1 - .01, bb - .04, z1), (a0 + .01, 0, z0 + .05, a0 + .06, bb - .04, z1), (a0, 0, z0, a1, bb - .02, z0 + .06)], dark)
        bx(f"bars{k}", [(a0 + .05 + (w - .16) * (i + .5) / 15 - .012, bb - .06, z0, a0 + .05 + (w - .16) * (i + .5) / 15 + .012, bb - .02, z1) for i in range(15)] +
           [(a0, bb - .05, z, a1, bb - .015, z + .035) for z in (z0 + .52 * (z1 - z0), z0 + .62 * (z1 - z0))], post)
        bx(f"bayf{k}", [(a0 - .02, bb - .08, z0 - .14, a0 + .06, bb + .01, z1), (a1 - .10, bb - .08, z0 - .14, a1, bb + .01, z1), (a0, bb - .06, z0 - .02, a1, bb + .005, z0 + .14),
                        (a0 - .1, 0, z1 - .04, a1 + .1, bb + .05, z1 + .06), (a0 + .5, 0, z0 - .14, a0 + .62, bb * .5, z0)], wood(h, "bayw", (.10, .062, .042)))
        tiles(h, f"broof{k}", W3(a0 - .25, bb + .28, z1 + .02), W3(a1 + .25, bb + .28, z1 + .02), (*(-n * (bb + .28)), .62), h.mat("shingle", (.055, .043, .037), .8, noise=.3), .22, .036)
    # gate recess: side wall (a = 0, faces the camera), back wall and the door
    h_at = lambda u, v: at(u, v, depth(u, 0))[1]
    zt, zm = h_at(600, 77), h_at(600, 46)
    bx("side", [(-.02, B2, 0, .02, 0, 5.2)], h.mat("plasterd", (.36, .31, .22), .95, noise=.08, scale=1.3))
    bx("sideb", [(0, B2, zb, .05, 0, zl - .03)], h.mat("bd", (.017, .012, .010), .85, noise=.3, scale=4))
    bx("sidef", [(0, B2, zl - .05, .12, 0, zl + .04), (0, B2, zt, .08, 0, zm), (0, B2, zl, .09, B2 + .12, 5.2), (0, B2, zb - .02, .08, 0, zb + .1), (0, -.35, .1, .07, 0, 5.2)] +
       [(0, B2 * q - .03, zb, .07, B2 * q + .03, zl) for q in (.33, .62, .95)] + [(0, B2, z - .012, .065, 0, z + .012) for z in (.85, 1.2, 1.55, 1.85)], dark)
    bx("sideq", [(0, B2, 0, .22, 0, zb - .02)], stone)
    d0, d1 = at(698, 0, B2)[0], at(736, 0, B2)[0]
    zs, zu = at(717, 152, B2)[1], at(717, 47, B2)[1]
    bx("gate", [(0, B2, 0, d0, B2 + .06, 5.2), (d0, B2, 0, d1, B2 + .05, zs), (d1, B2, 0, d1 + .28, B2 + .2, 5.2), (d0, B2, zu, d1, B2 + .05, 5.2), (0, B2, 4.0, aR0, B2 + .25, 5.2)], dark)
    bx("door", [(d1 + .28, B2, .1, aR0, B2 + .04, 5.2)], black)
    bx("leaf", [(d1 + .95 + .17 * i, B2 + .04, .12, d1 + 1.105 + .17 * i, B2 + .10, 3.9) for i in range(9)], h.mat("doorw", (.032, .019, .014), .8, noise=.3))
    bx("lintel", [(-.3, -.5, 4.15, aR0 + .2, 0, 4.9), (-1.0, -.1, 4.55, aR0 + .6, .75, 4.75)], dark)
    bx("brk", [(-.32, .1, 3.72, .12, .38, 3.95), (-.22, .1, 3.55, .10, .30, 3.72), (aR0 - .15, .1, 3.5, aR0 + .12, .4, 3.95)], dark, .05)
    bx("step", [(at(425)[0], -3, 0, aR0 - .15, .38, .10)], h.mat("slab", (.30, .26, .20), .9, noise=.12, scale=2))
    tiles(h, "roof", W3(aL - .9, 1.2, 4.95), W3(aR1, 1.2, 4.95), (*(-n * 4.5), 2.2), tile)
    # small side roof at the left end of the house
    D = F / s(243)
    q = [px(u, v, D) for u, v in ((243, 55), (199, 110), (203, 127), (243, 88))]
    h.mesh("gable", q + [x + A(0, 2.5, 0) for x in q], [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], wood(h, "gab", (.13, .07, .045)))
    # weeds at the base
    R = np.random.RandomState(5)
    P, Dr = [], []
    for u, w, ht in ((262, .28, .2), (285, .22, .14), (315, .3, .16), (345, .35, .08), (240, .2, .1)):
        for _ in range(700):
            q = O + e * (at(u)[0] + R.normal() * w * .6) + n * (.38 + abs(R.normal()) * .12)
            P.append((*q, R.uniform(0, 1) ** 1.5 * ht))
            Dr.append((R.normal() * .6, R.normal() * .6, 1))
    leaf_cloud(h, "weeds", P, Dr, .10, leafmat(h, "weed", (.07, .10, .03), (.16, .19, .08)), 7)


def background(h):
    pl = h.mat("bgw", (.72, .70, .60), .95, noise=.12, scale=.6)
    pl2 = h.mat("bgw2", (.34, .30, .23), .95, noise=.12, scale=.8)
    nam = h.mat("namako", (.10, .115, .105), .8, noise=.2)
    tile = h.mat("tileg", (.055, .058, .062), .6, noise=.5, scale=2.5)
    wd = wood(h, "oldw", (.115, .092, .075), (1, 6, 6))
    dk = wood(h, "oldd", (.05, .04, .035))
    line = h.mat("line", (.46, .46, .41), .9)
    Y = 37.0
    X = lambda u, y=Y: (u - CX) * y / F
    Zv = lambda v, y=Y: 1 - (v - HZ) * y / F
    # garden wall with tiled cap, runs far to the left
    h.box("gw", (-45, Y, 0, 1, Y + .4, Zv(165)), pl2)
    tiles(h, "gwt", (X(128), Y - .35, Zv(166)), (1, Y - .35, Zv(166)), (0, .6, .38), tile)
    tiles(h, "gwt2", (-45, Y - .35, Zv(168)), (X(60), Y - .35, Zv(168)), (0, .6, .45), tile)
    h.box("gwp", (X(60), Y - .1, 0, X(128), Y + .5, Zv(120)), pl2)
    tiles(h, "gwt3", (X(90), Y - .6, Zv(163)), (X(128), Y - .6, Zv(163)), (-.15, .9, .75), tile)
    h.box("gwd", (X(124), Y - .12, Zv(370), X(134), Y, Zv(165)), dk)
    h.box("gdoor", (X(199.5), Y - .02, .4, X(200.5), Y, Zv(195)), dk)
    h.boxes("hand", [(X(u), Y - .05, Zv(261), X(u + 7), Y, Zv(249)) for u in (190, 205)], dk, bevel=.02)

    def namako(nm, x0, x1, z0, z1, y):  # dark panel with white diagonal joints
        h.box(nm, (x0, y - .04, z0, x1, y, z1), nam)
        L, hh = [], z1 - z0
        for c in np.arange(-hh, x1 - x0, .46):
            a, b = max(x0 + c, x0), min(x0 + c + hh, x1)
            if b - a > .03:
                L += [[(q, y - .05, z0 + q - x0 - c) for q in (a, b)], [(q, y - .05, z1 - q + x0 + c) for q in (a, b)]]
        h.tube(nm + "l", L, .035, line)
        h.boxes(nm + "f", [(x0 - .08, y - .09, z1, x1 + .08, y, z1 + .1), (x0 - .08, y - .09, z0 - .12, x1 + .08, y, z0)], pl)
    namako("nm_a", X(25), X(122), Zv(290), Zv(197), Y - .1)
    namako("nm_b", X(-60), X(25), Zv(290), Zv(245), Y - .1)
    for i in range(5):
        namako(f"nm{i}", -9.6 - 4.2 * i, -6.9 - 4.2 * i, Zv(290), Zv(197), Y - .02)
        h.box(f"gpost{i}", (-10.4 - 4.2 * i, Y - .15, 0, -10.15 - 4.2 * i, Y, Zv(168)), dk)
    h.box("win", (X(-5), Y - .25, Zv(240), X(24), Y - .1, Zv(172)), pl)
    h.box("win2", (X(2), Y - .28, Zv(225), X(14), Y - .2, Zv(180)), nam)
    # white storehouses behind
    for i, (x0, x1, y, zt) in enumerate(((-9, 4, 45, 5.05), (-22, -11.5, 46, 4.6), (-40, -25, 44, 5.4))):
        h.box(f"st{i}", (x0, y, 0, x1, y + 8, zt), pl)
        h.boxes(f"sm{i}", [(x0 - .1, y - .12, zt - .15, x1 + .1, y, zt), (x0 - .1, y - .07, zt - .6, x1 + .1, y, zt - .5)], pl)
        tiles(h, f"sr{i}", (x0 - .5, y - .6, zt), (x1 + .5, y - .6, zt), (0, 4.5, 2.6), tile, .32, .07)
        if i:
            h.box(f"sw{i}", ((x0 + x1) / 2 - .5, y - .08, 2.9, (x0 + x1) / 2 + .5, y, 3.9), nam)
    # water trough, stones, barrels
    y = 34.5
    h.boxes("trough", [(X(-40, y), y, 0, X(82, y), y + .1, Zv(328, y)), (X(-40, y), y - .04, Zv(328, y), X(84, y), y + .9, Zv(321, y)), (X(24, y), y - .08, 0, X(30, y), y, Zv(322, y)),
                       (X(-200, y), y, 0, X(-60, y), y + .8, Zv(335, y)), (X(217, y), y - 1, 0, X(238, y), y - .7, Zv(310, y))], wd, bevel=.015)
    h.boxes("kerb", [(X(120, y), y + .6, 0, X(216, y), y + 1.2, Zv(345, y)), (-30, y + 1.2, 0, 0, y + 1.5, .25)], h.mat("kerb", (.30, .28, .24), .95, noise=.2))
    h.boxes("gstone", [(X(157, y), y, 0, X(181, y), y + .3, Zv(312, y))], h.mat("gst", (.17, .145, .13), .95, noise=.25), bevel=.05)

    def barrel(nm, cx, cy, z0, r, H):
        t = np.linspace(0, 1, 9)
        a = np.arange(24) / 24 * 2 * np.pi
        V = [(cx + r * (.9 + .12 * np.sin(np.pi * q)) * np.cos(b), cy + r * (.9 + .12 * np.sin(np.pi * q)) * np.sin(b), z0 + H * q) for q in t for b in a]
        Fc = [(i * 24 + j, i * 24 + (j + 1) % 24, (i + 1) * 24 + (j + 1) % 24, (i + 1) * 24 + j) for i in range(8) for j in range(24)] + [tuple(range(192, 216))]
        h.mesh(nm, V, Fc, wood(h, "barrel", (.13, .095, .075)))
        h.tube(nm + "h", [[(cx + r * np.cos(b), cy + r * np.sin(b), z0 + H * q) for b in np.linspace(0, 6.283, 25)] for q in (.2, .85)], .015, dk)
    barrel("bar0", X(35, 35), 35.0, Zv(321, 35), .32, .62)
    for i, (x, q) in enumerate(((-11, 35.4), (-11.8, 35.5), (-11.4, 35.5), (-16.5, 35.2), (-17.3, 35.4))):
        barrel(f"bar{i + 1}", x, q, .75 if i == 2 else 0, .38, .75)
    gm = leafmat(h, "wil", (.12, .165, .05), (.28, .34, .13))
    tm = wood(h, "trunk", (.07, .055, .042))
    willow(h, "willow", (X(180, 35.6), 35.6), .78, 5.6, 2.15, 260, gm, 1)
    h.tube("wt", [(X(196, 36), 36.0, 3), (X(190, 36), 36.0, 5.0), (X(180, 36), 36, 5.8)], .05, tm)
    willow(h, "willow2", (-15.0, 33.0), 1.7, 6.4, 1.9, 420, gm, 2)
    h.tube("wt2", [(-14.8, 33, 0), (-15.1, 33, 2.5), (-14.9, 33, 6.2)], .16, tm)
    gd = leafmat(h, "pine", (.022, .042, .018), (.075, .115, .045))
    tree(h, "t1", (-20.5, 34, 4.3), 2.4, 16000, gd, tm, 3)
    tree(h, "t2", (-27, 30, 4.0), 2.6, 12000, gd, tm, 4)
    tree(h, "t3", (-9.5, 41, 5.2), 1.6, 7000, gd, tm, 8)
    # branch hanging into the top left corner, close to the camera
    R = np.random.RandomState(11)
    P, D, Ls = [], [], []
    for _ in range(650):
        u, v = R.uniform(-60, 112), R.uniform(-40, 118)
        if v > 118 - max(u, 0) * .95 + R.normal() * 10:
            continue
        c = px(u, v, 11.5 + R.normal() * .35)
        Ls.append([tuple(c), tuple(c + A(-.10, 0, .14))])
        for _ in range(9):
            P.append(c + R.normal(size=3) * .03)
            D.append(A(.35, 0, -.75) + R.normal(size=3) * .55)
    leaf_cloud(h, "near", P, D, .10, leafmat(h, "nearl", (.007, .016, .007), (.035, .058, .024)), 12)
    h.tube("neart", Ls, .003, tm)


def lantern(h):
    m = h.mat("lan", (.013, .014, .015), .7, noise=.35, scale=6, spec=.4)
    D = F / (399 - HZ)
    c = A((116 - CX) * D / F, D)
    ca, sa = np.cos(np.radians(25)), np.sin(np.radians(25))
    k = lambda z: np.interp(z, [0, .6, 1.1], [.96, .86, .78])
    W = lambda x, y, z: (c[0] + k(z) * (ca * x - sa * y), c[1] + k(z) * (sa * x + ca * y), z)
    prof = [(.0, .52), (.02, .52), (.05, .50), (.25, .41), (.45, .345), (.65, .30), (.9, .265), (1.10, .245), (1.16, .245)]
    cs = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    V = [W(sx * r, sy * r, z) for z, r in prof for sx, sy in cs]
    Fc = [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(len(prof) - 1) for j in range(4)]
    h.mesh("lbody", V, Fc, m)
    rib = [[W(sx * r * 1.01, sy * r * 1.01, z) for z, r in prof] for sx, sy in cs]
    rib += [[W(a[0] * r * 1.005, a[1] * r * 1.005, z) for a in cs + cs[:1]] for z, r in prof[1:]]
    rib += [[W(t * r, -r * 1.005, z) for z, r in prof] for t in (-.33, .33)] + [[W(-r * 1.005, t * r, z) for z, r in prof] for t in (-.33, .33)]
    h.tube("lrib", rib, .011, m)

    def lb(nm, items, mt):
        V, Fc = [], []
        for x0, y0, z0, x1, y1, z1 in items:
            i = len(V)
            V += [W(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            Fc += [(i, i + 3, i + 2, i + 1), (i + 4, i + 5, i + 6, i + 7)] + [(i + j, i + (j + 1) % 4, i + 4 + (j + 1) % 4, i + 4 + j) for j in range(4)]
        h.mesh(nm, V, Fc, mt)
    lb("lcap", [(-.29, -.29, 1.14, .29, .29, 1.20)], m)
    lb("lpaper", [(-.185, -.185, 1.2, .185, .185, 1.60)], h.glow("lanp", (.75, .78, .76), .38))
    q = .205
    lb("lfr", [(sx * q - .025, sy * q - .025, 1.2, sx * q + .025, sy * q + .025, 1.62) for sx, sy in cs] +
       [(-q, t * q - .012, z, q, t * q + .012, z + .022) for z in (1.22, 1.39, 1.575) for t in (-1, 1)] +
       [(t * q - .012, -q, z, t * q + .012, q, z + .022) for z in (1.22, 1.39, 1.575) for t in (-1, 1)] +
       [(-.011, t * q - .012, 1.2, .011, t * q + .012, 1.6) for t in (-1, 1)] + [(t * q - .012, -.011, 1.2, t * q + .012, .011, 1.6) for t in (-1, 1)], m)
    e, t = .34, .21
    V = [W(*p) for p in ((-e, -e, 1.60), (e, -e, 1.60), (e, e, 1.60), (-e, e, 1.60), (-t, 0, 1.80), (t, 0, 1.80))]
    h.mesh("lroof", V, [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (3, 2, 1, 0)], m)
    h.tube("lroofr", [[W(-e + 2 * e * i / 5, -e, 1.62), W(-t + 2 * t * i / 5, 0, 1.82)] for i in range(6)] + [[W(-t - .04, 0, 1.82), W(t + .04, 0, 1.82)]], .022, m)


def ground(h):
    m = h.mat("ground", (.4, .35, .28), .95, spec=.1)
    nt, b = nodes(m)
    ob = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(ob, sep.inputs[0])
    n1 = noise(nt, scaled(nt, ob, (.35, 1, 1)), .55, 5)
    y = math(nt, "ADD", sep.outputs[1], math(nt, "MULTIPLY", math(nt, "SUBTRACT", n1, .5), 5.0))
    band = math(nt, "MULTIPLY", ramp(nt, y, 17.0, 19.5), math(nt, "SUBTRACT", 1.0, ramp(nt, y, 23.5, 26.5)))
    gr = noise(nt, ob, 38, 3, .7)
    gr2 = noise(nt, ob, 5, 6, .7)
    base = mix(nt, ramp(nt, gr, .38, .60), (.25, .205, .145), (.67, .585, .46))
    dirt = mix(nt, ramp(nt, gr2, .3, .7), (.34, .205, .13), (.52, .35, .235))
    c = mix(nt, math(nt, "MULTIPLY", band, .9), base, dirt)
    c = mix(nt, math(nt, "MULTIPLY", ramp(nt, gr2, .52, .72), .5), c, (.24, .19, .13))
    nt.links.new(c, b.inputs["Base Color"])
    bump(nt, b, gr, .5, .02)
    h.mesh("ground", [(-90, -30, 0), (70, -30, 0), (70, 90, 0), (-90, 90, 0)], [(0, 1, 2, 3)], m)
    R = np.random.RandomState(2)  # small stones
    V, Fc = [], []
    for _ in range(5000):
        x, yy, r = R.uniform(-9, 9), R.uniform(9, 24), R.uniform(.006, .018)
        k = len(V)
        V += [(x - r, yy - r, 0), (x + r, yy - r * .7, 0), (x + r * .8, yy + r, 0), (x - r, yy + r, 0), (x, yy, r * .9)]
        Fc += [(k, k + 1, k + 4), (k + 1, k + 2, k + 4), (k + 2, k + 3, k + 4), (k + 3, k, k + 4)]
    h.mesh("pebbles", V, Fc, h.mat("peb", (.36, .31, .24), .9, noise=.4, scale=9))


def build(h):
    sc = h.sc
    cam = h.cams[0]
    cam.animation_data_clear()
    cam.rotation_mode = "XYZ"
    cam.location, cam.rotation_euler = (0, 0, 1.0), (np.pi / 2, 0, 0)
    cd = cam.data
    cd.sensor_width, cd.lens, cd.shift_x, cd.shift_y = 36, F / 960 * 36, 0, (HZ - 270) / 960
    cd.dof.use_dof, cd.dof.focus_distance, cd.dof.aperture_fstop = True, 15.5, 3.2
    h.pivot = (.06, 16.2, 1.0)
    # soft overcast light
    w = bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.92, .95, 1.0, 1), .42
    for nm, rot, en, an in (("Sun", (38, 0, -28), 3.0, 30), ("Fill", (62, 0, 40), .3, 60)):
        l = bpy.data.lights.new(nm, "SUN")
        l.energy, l.angle, l.color = en, np.radians(an), (1, .955, .86)
        o = bpy.data.objects.new(nm, l)
        o.rotation_euler = np.radians(rot)
        h.col.objects.link(o)
    sc.view_settings.view_transform, sc.view_settings.look = "Standard", "Medium High Contrast"
    sc.view_settings.exposure = .35
    for k, v in (("use_raytracing", True), ("use_shadows", True), ("shadow_ray_count", 2), ("shadow_step_count", 6), ("use_fast_gi", True), ("fast_gi_distance", 3.0)):
        try:
            setattr(sc.eevee, k, v)
        except Exception as e:
            print(k, e)
    ground(h)
    building(h)
    background(h)
    lantern(h)
    vc = vcol(h, "skin")
    blade = h.mat("blade", (.85, .86, .88), .25, .5)
    _, b = nodes(blade)
    b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (.9, .93, 1, 1), .22
    lac = h.mat("lacquer", (.012, .012, .014), .3, spec=.5)
    C = lambda *a: cloth(h, *a)
    for m in h.mats.values():
        if m.name not in ("blade", "lacquer"):
            nodes(m)[1].inputs["Specular IOR Level"].default_value *= .35
    make_person(h, "Hero", HERO, [vc, C("navy", (.013, .019, .050), "few"), C("navys", (.011, .016, .043), "dots"), C("obi", (.015, .02, .05), "bands", (.42, .43, .46)), C("ncol", (.011, .016, .04)), blade, lac], True)
    make_person(h, "Green", GREEN, [vc, C("teal", (.022, .029, .030)), C("ghak", (.068, .078, .062)), C("gb", (.055, .062, .05)), C("tealc", (.022, .035, .042)), blade, lac])
    make_person(h, "Stripe", STRIPE, [vc, C("olive", (.062, .048, .025)), C("shak", (.034, .022, .016), "stripe", (.205, .16, .115)), C("sb", (.09, .07, .05)), C("olc", (.06, .048, .025)), blade, lac])
    make_person(h, "Brown", BROWN, [vc, C("mauve", (.075, .062, .062)), C("bhak", (.072, .050, .039)), C("bb", (.07, .05, .038)), C("mc", (.022, .026, .032)), blade, lac])
    make_person(h, "Black", BLACK, [vc, C("blk", (.013, .013, .019)), C("khak", (.075, .083, .08), "speck", (.15, .16, .155)), C("kb", (.10, .12, .14)), C("kc", (.012, .012, .016)), blade, lac])
