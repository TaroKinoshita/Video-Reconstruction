"""Muay Thai gym: ring, yard, shelves, two sparring men. World: z = 0 is the ring canvas, (0, 0) the blue corner."""
import math
import numpy as np

F = [9, 53, 97, 142, 186, 230]
FPX = 808.2
CAM = np.array([[2.001, -5.877, 1.681, .468, -.068, .010], [2.205, -5.855, 1.699, .458, -.085, .010], [2.190, -5.935, 1.687, .590, -.113, .012],
                [2.220, -5.908, 1.683, .464, -.148, .010], [2.119, -5.934, 1.672, .440, -.143, .011], [2.213, -5.903, 1.695, .503, -.159, .009]])
FLOOR, WY, WX, WTH = -1.12, 2.40, -.41, .112


def axes(t):
    y, p, r = CAM[F.index(t)][3:]
    fw = np.array([-math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)])
    rt = np.array([math.cos(y), math.sin(y), 0.])
    up = np.cross(rt, fw)
    return math.cos(r) * rt + math.sin(r) * up, -math.sin(r) * rt + math.cos(r) * up, fw


def ray(t, x, y):
    a, b, c = axes(t)
    return CAM[F.index(t)][:3], c + a * (x - 480) / FPX - b * (y - 201) / FPX


def at(t, x, y, D=None, z=None, Y=None):
    o, d = ray(t, x, y)
    k = D if D is not None else (z - o[2]) / d[2] if z is not None else (Y - o[1]) / d[1]
    return o + d * k


# ---------------------------------------------------------------- people: skeleton
ARM = np.array([.77, .05, -.636])
ARM /= np.linalg.norm(ARM)
LU, LF, LT, LS = .31, .27, .45, .43
REST = {"pel": (0, 0, .97), "spine": (0, 0, 1.08), "head": (0, 0, 1.55)}
for s, g in (("R", 1), ("L", -1)):
    d = ARM * (g, 1, 1)
    S = np.array([.172 * g, 0, 1.452])
    REST.update({"ua" + s: S, "fa" + s: S + d * LU, "ha" + s: S + d * (LU + LF), "th" + s: (.1 * g, 0, .97), "sh" + s: (.1 * g, 0, .52), "ft" + s: (.1 * g, 0, .09)})
REST = {k: np.array(v, float) for k, v in REST.items()}
PAR = {"pel": None, "spine": "pel", "head": "spine"}
for s in "RL":
    PAR.update({"ua" + s: "spine", "fa" + s: "ua" + s, "ha" + s: "fa" + s, "th" + s: "pel", "sh" + s: "th" + s, "ft" + s: "sh" + s})


def unit(v):
    return np.asarray(v, float) / max(1e-9, np.linalg.norm(v))


def frame(up, fwd):
    up = unit(up)
    r = unit(np.cross(fwd, up))
    return np.stack([r, np.cross(up, r), up], 1)


def turn(a, b):
    a, b = unit(a), unit(b)
    v = np.cross(a, b)
    c = float(a @ b)
    if c < -.9999:
        return np.diag([1., -1., -1.])
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


def reach(t, px, S, L, far):
    o, d = ray(t, *px)
    d = unit(d)
    b = d @ (S - o)
    q = L * L - ((S - o) @ (S - o) - b * b)
    k = b + (math.sqrt(q) if far else -math.sqrt(q)) if q > 0 else b
    return S + unit(o + d * k - S) * L


def pose(t, p):
    yaw = CAM[F.index(t)][3]
    los = yaw - math.atan((p["neck"][0] - 480) / FPX)  # angles are seen along the line of sight
    di = lambda a: np.array([math.cos(math.radians(a) + los), math.sin(math.radians(a) + los), 0])  # noqa: E731
    fwd = di(p["a"])
    neck, pel = at(t, *p["neck"], D=p["D"]), at(t, *p["pel"], D=p["D"] + p.get("lean", 0))
    up = unit(neck - pel)
    pel = neck - up * .55
    R = {"pel": frame(up + np.array([0, 0, .5]), fwd)}
    w = pel + R["pel"] @ (REST["spine"] - REST["pel"])
    R["spine"] = frame(neck - w, fwd)
    h = di(p.get("h", p["a"]))
    tilt = math.radians(p.get("nod", 0))
    R["head"] = frame(np.array([0, 0, math.cos(tilt)]) + h * math.sin(tilt) + .15 * up, h)
    P = {"pel": pel, "spine": w}
    for s in "RL":
        g = 1 if s == "R" else -1
        S = w + R["spine"] @ (REST["ua" + s] - REST["spine"])
        e, wr_, gl = p[s]
        E_ = reach(t, e[:2], S, LU, e[2] == "f")
        W_ = reach(t, wr_[:2], E_, LF, wr_[2] == "f")
        G = reach(t, gl[:2], W_, .13, gl[2] == "f")
        prev = R["spine"]
        a0 = ARM * (g, 1, 1)
        for n, v in (("ua", E_ - S), ("fa", W_ - E_), ("ha", .45 * unit(W_ - E_) + unit(G - W_))):
            prev = R[n + s] = turn(prev @ a0, v) @ prev
        H = pel + R["pel"] @ (REST["th" + s] - REST["pel"])
        leg = p.get("leg" + s)
        fl = unit(fwd)
        side = np.cross(fl, (0, 0, 1)) * g
        if leg and not np.isscalar(leg[0]):
            K = reach(t, leg[0][:2], H, LT, leg[0][2] == "f")
            A = reach(t, leg[1][:2], K, LS, leg[1][2] == "f")
        else:
            if leg and leg[0] > 20:
                A = at(t, *leg, z=.09)
            else:
                a, b = leg or ((-.22, .06) if s == "R" else (.24, .04))
                A = H + fl * a + side * b
                A[2] = .09
            v = A - H
            D = min(np.linalg.norm(v), LT + LS - .004)
            v = unit(v)
            A = H + v * D
            q = (LT ** 2 - LS ** 2 + D * D) / (2 * D)
            k = fl + p.get("out", .25) * side
            k = unit(k - v * (k @ v))
            K = H + v * q + k * math.sqrt(max(0, LT ** 2 - q * q))
        R["th" + s] = turn(R["pel"] @ (0, 0, -1), K - H) @ R["pel"]
        R["sh" + s] = turn(R["th" + s] @ (0, 0, -1), A - K) @ R["th" + s]
        R["ft" + s] = frame((0, 0, 1), fl + .35 * side) if A[2] < .2 else R["sh" + s]
        P["A" + s], P["W" + s] = A, W_
    return pel, R, P


TEAL = {9: dict(D=2.65, a=-25, h=-25, neck=(393, 185), pel=(392, 350), R=((345, 300, "n"), (393, 283, "n"), (438, 258, "f")), L=((462, 248, "f"), (500, 253, "f"), (540, 262, "f"))),
        53: dict(D=2.95, a=25, h=22, neck=(408, 170), pel=(410, 318), R=((404, 262, "n"), (437, 291, "f"), (475, 310, "f")), L=((446, 250, "f"), (468, 290, "f"), (485, 300, "f")), legR=(-.02, .08), legL=(.08, .06)),
        97: dict(D=2.65, a=-20, h=-20, neck=(385, 166), pel=(376, 322), R=((440, 252, "n"), (474, 226, "f"), (493, 185, "f")), L=((470, 215, "f"), (505, 205, "f"), (530, 160, "f"))),
        142: dict(D=4.1, a=-95, h=-92, nod=8, neck=(576, 118), pel=(577, 232), R=((536, 170, "n"), (530, 142, "n"), (542, 116, "n")), L=((634, 177, "n"), (625, 153, "n"), (600, 126, "n")), legR=(528, 376), legL=(612, 393)),
        186: dict(D=3.55, a=-92, h=-95, neck=(680, 115), pel=(655, 240), R=((625, 136, "n"), (629, 88, "n"), (650, 46, "n")), L=((731, 162, "n"), (728, 128, "n"), (704, 86, "n")), legR=((640, 252, "n"), (622, 385, "f")), legL=(0., .02)),
        230: dict(D=4.1, a=0, h=-42, nod=12, neck=(696, 158), pel=(620, 246), R=((667, 216, "n"), (701, 207, "n"), (733, 184, "f")), L=((690, 222, "f"), (712, 222, "f"), (738, 214, "f")), legR=(634, 381), legL=(654, 393))}
GOLD = {9: dict(D=3.0, a=-122, h=-165, neck=(682, 184), pel=(664, 340), R=((574, 190, "n"), (592, 163, "f"), (612, 137, "f")), L=((716, 298, "f"), (655, 291, "n"), (614, 279, "n")), legR=(.12, .34), legL=(-.1, .06)),
        53: dict(D=3.65, a=-160, h=-155, nod=14, neck=(652, 180), pel=(664, 292), R=((612, 243, "n"), (600, 206, "n"), (580, 180, "n")), L=((660, 260, "n"), (626, 234, "n"), (600, 206, "n")), legR=(-.2, .03), legL=(.16, .03)),
        97: dict(D=2.8, a=172, h=175, nod=48, neck=(668, 186), pel=(684, 345), R=((606, 238, "f"), (592, 190, "f"), (588, 145, "f")), L=((590, 244, "n"), (568, 192, "f"), (568, 142, "n"))),
        142: dict(D=2.4, a=38, h=28, nod=14, neck=(393, 165), pel=(343, 338), R=((486, 260, "f"), (511, 219, "f"), (531, 170, "f")), L=((432, 238, "f"), (456, 214, "f"), (478, 190, "f"))),
        186: dict(D=2.7, a=22, h=18, nod=10, neck=(392, 182), pel=(365, 334), R=((492, 256, "n"), (505, 197, "f"), (511, 150, "f")), L=((436, 238, "f"), (450, 210, "f"), (467, 165, "f")), legL=(.42, .04), legR=(-.3, .05)),
        230: dict(D=2.35, a=88, h=86, nod=16, neck=(813, 182), pel=(822, 372), R=((892, 285, "f"), (862, 250, "f"), (850, 215, "f")), L=((742, 298, "f"), (775, 262, "f"), (790, 230, "f")), legL=(.10, .0), legR=(-.12, .0), out=.02)}


# ---------------------------------------------------------------- people: shapes (signed distances -> mesh)
def smin(a, b, k):
    q = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * q - k * q * (1 - q)


def ell(P, c, r):
    q = (P - np.array(c, float)) / np.array(r, float)
    k0 = np.linalg.norm(q, axis=-1)
    k1 = np.linalg.norm(q / np.array(r, float), axis=-1) + 1e-9
    return k0 * (k0 - 1) / k1


def cone(P, a, b, ra, rb):
    a, b = np.array(a, float), np.array(b, float)
    ab = b - a
    t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)


def sst(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def nets(fn, lo, hi, s):
    """Surface nets: the zero surface of fn on a grid of step s."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    n = np.ceil((hi - lo) / s).astype(int) + 1
    G = np.stack(np.meshgrid(*[lo[i] + s * np.arange(n[i]) for i in range(3)], indexing="ij"), -1)
    D = np.concatenate([fn(G[i:i + 16]) for i in range(0, n[0], 16)])
    for q in (D[0], D[-1], D[:, 0], D[:, -1], D[:, :, 0], D[:, :, -1]):
        np.maximum(q, s, out=q)
    m = n - 1
    acc, cnt = np.zeros((*m, 3)), np.zeros(m)
    sl = lambda c: tuple(slice(c[i], c[i] + m[i]) for i in range(3))  # noqa: E731
    for c in [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]:
        for ax in range(3):
            if c[ax] == 0:
                e = list(c)
                e[ax] = 1
                a, b = D[sl(c)], D[sl(e)]
                x = (a < 0) != (b < 0)
                t = np.where(x, a / np.where(x, a - b, 1), 0)
                for q in range(3):
                    acc[..., q] += x * (c[q] + (t if q == ax else 0))
                cnt += x
    on = cnt > 0
    ids = -np.ones(m, int)
    ids[on] = np.arange(on.sum())
    V = lo + s * (np.argwhere(on) + acc[on] / cnt[on][:, None])
    Fs, I = [], D < 0
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        s0 = [slice(1, -1)] * 3
        s0[ax] = slice(0, -1)
        s1 = list(s0)
        s1[ax] = slice(1, None)
        A, B = I[tuple(s0)], I[tuple(s1)]
        off = np.ones(3, int)
        off[ax] = 0
        eu, ev = np.eye(3, dtype=int)[u], np.eye(3, dtype=int)[v]
        for inside, flip in ((A & ~B, False), (B & ~A, True)):
            q = np.argwhere(inside) + off
            f = np.stack([ids[tuple((q + o).T)] for o in (-eu - ev, -ev, 0 * eu, -eu)], 1)
            Fs.append(f[:, ::-1] if flip else f)
    return V, np.concatenate(Fs)


def mirror(P):
    P = P.copy()
    P[..., 0] = np.abs(P[..., 0])
    return P


def body_sdf(P):
    P = mirror(P)
    d = ell(P, (0, -.005, 1.0), (.158, .105, .13))
    d = smin(d, ell(P, (0, 0, 1.14), (.13, .088, .15)), .05)
    d = smin(d, ell(P, (0, -.005, 1.31), (.155, .108, .19)), .05)
    d = smin(d, cone(P, (0, -.015, 1.465), (.14, -.01, 1.445), .06, .05), .06)
    d = smin(d, ell(P, (.072, .060, 1.375), (.082, .034, .056)), .04)
    d = smin(d, ell(P, (.088, -.055, 1.33), (.07, .045, .12)), .04)
    d = smin(d, ell(P, (.08, -.086, 1.40), (.045, .030, .065)), .02)
    d = smin(d, cone(P, (0, -.02, 1.46), (0, .012, 1.63), .064, .056), .035)
    d = smin(d, cone(P, (.02, -.028, 1.555), (.14, -.02, 1.462), .038, .04), .05)
    d = smin(d, ell(P, (.07, -.055, .96), (.085, .075, .1)), .04)
    d = -smin(-d, cone(P, (0, -.136, 1.08), (0, -.142, 1.42), .024, .026), .025)  # spine
    for z in (1.12, 1.2):
        d = smin(d, ell(P, (.035, .078, z), (.032, .018, .034)), .018)
    S = REST["uaR"]
    on = lambda t: S + ARM * t  # noqa: E731
    d = smin(d, ell(P, S + (.012, 0, -.005), (.060, .058, .066)), .05)
    d = smin(d, cone(P, on(.02), on(.31), .047, .035), .03)
    d = smin(d, ell(P, on(.17) + np.array([0, .016, 0]), (.06, .036, .055)), .025)
    d = smin(d, cone(P, on(.31), on(.40), .037, .043), .025)
    d = smin(d, cone(P, on(.40), on(.60), .042, .028), .025)
    d = smin(d, cone(P, (.095, 0, .9), (.1, .005, .55), .085, .054), .04)
    d = smin(d, cone(P, (.1, .006, .54), (.1, 0, .46), .052, .045), .03)
    d = smin(d, ell(P, (.1, -.022, .38), (.054, .052, .13)), .03)
    d = smin(d, cone(P, (.1, 0, .45), (.1, -.005, .1), .043, .032), .03)
    return smin(d, cone(P, (.1, -.03, .04), (.105, .15, .025), .035, .026), .03)


def head_sdf(P):
    P = mirror(P)
    d = ell(P, (0, -.012, 1.715), (.077, .096, .092))
    d = smin(d, ell(P, (0, .022, 1.665), (.064, .072, .078)), .03)
    d = smin(d, ell(P, (0, .058, 1.602), (.032, .03, .02)), .035)
    d = smin(d, cone(P, (.05, .0, 1.63), (.02, .06, 1.6), .014, .012), .03)
    d = smin(d, ell(P, (.042, .062, 1.675), (.026, .022, .018)), .02)
    d = -smin(-d, ell(P, (.032, .103, 1.708), (.022, .016, .012)), .012)
    d = smin(d, cone(P, (0, .09, 1.712), (0, .107, 1.672), .006, .011), .012)
    d = smin(d, ell(P, (.012, .096, 1.668), (.009, .011, .008)), .008)
    d = smin(d, ell(P, (0, .088, 1.638), (.024, .011, .0065)), .006)
    d = smin(d, ell(P, (0, .086, 1.627), (.02, .011, .007)), .005)
    d = smin(d, ell(P, (.032, .083, 1.707), (.016, .011, .009)), .004)
    d = smin(d, ell(P, (.08, -.006, 1.685), (.010, .02, .031)), .008)
    return smin(d, cone(P, (0, -.02, 1.52), (0, -.005, 1.64), .058, .055), .03)


def folds(P, k, a):
    return a * (np.sin(P[..., 2] * 34 * k + 5 * np.sin(P[..., 0] * 17) + 3 * P[..., 1] * 11) * .6
                + np.sin(P[..., 0] * 43 * k + P[..., 2] * 23 + 4 * np.sin(P[..., 1] * 21)) * .4)


def tee_sdf(Q):
    P = mirror(Q)
    S = REST["uaR"]
    d = ell(P, (0, 0, 1.31), (.188, .140, .26))
    d = smin(d, cone(P * (1, 1.38, 1), (0, 0, 1.02), (0, 0, 1.3), .172, .18), .05)
    d = smin(d, cone(P, (0, -.015, 1.472), (.155, -.005, 1.465), .066, .062), .05)
    s = np.maximum(cone(P, S - ARM * .02, S + ARM * .3, .064, .076), (P - S) @ ARM - .19)
    d = smin(d, s, .04) + folds(Q, .7, .006) * sst(1.45, 1.2, P[..., 2])
    d = np.maximum(d, -cone(P, (0, .02, 1.53), (0, .06, 1.72), .078, .12))
    return np.maximum(d, 1.075 - P[..., 2])


def shorts_sdf(Q):
    P = mirror(Q)
    d = cone(P * (1, 1.3, 1), (0, 0, .95), (0, 0, 1.1), .18, .158)
    d = smin(d, cone(P, (.09, -.005, .95), (.122, 0, .60), .115, .145), .05)
    d = smin(d, ell(P, (.07, -.05, .95), (.1, .095, .11)), .05) + folds(Q, 1., .009) * sst(1.06, .9, P[..., 2])
    d = d + .004 * np.sin(P[..., 2] * 420) * (P[..., 2] > 1.045)
    d = np.maximum(d, .645 + .03 * np.abs(np.sin(8 * P[..., 1])) - P[..., 2])
    d = np.where(P[..., 2] < .86, np.maximum(d, .02 * sst(.86, .80, P[..., 2]) - P[..., 0]), d)
    return np.maximum(d, P[..., 2] - 1.125)


GL = np.cross(ARM, (0, 1, 0))
GL /= np.linalg.norm(GL)  # back of the hand
GS = np.cross(GL, ARM)


def glove_sdf(P):
    Q = P - REST["haR"]
    L = np.stack([Q @ ARM, Q @ GL, Q @ GS], -1)
    d = ell(L, (.145, .012, 0), (.092, .064, .068))
    d = smin(d, ell(L, (.09, 0, 0), (.08, .05, .058)), .03)
    d = smin(d, ell(L, (.165, -.035, 0), (.062, .042, .062)), .015)
    d = smin(d, cone(L, (.055, -.02, .05), (.135, -.045, .052), .026, .027), .007)
    c = np.maximum(np.linalg.norm(L[..., 1:], axis=-1) - .047, np.abs(L[..., 0] + .01) - .058)
    return smin(d, c, .012)


SHAPES = {"body": (body_sdf, (-.82, -.2, -.02), (.82, .22, 1.62), .0115), "head": (head_sdf, (-.1, -.125, 1.52), (.1, .125, 1.83), .0036),
          "shorts": (shorts_sdf, (-.32, -.24, .6), (.32, .24, 1.15), .007), "tee": (tee_sdf, (-.42, -.2, .98), (.42, .2, 1.6), .0105),
          "glove": (glove_sdf, REST["haR"] - .24, REST["haR"] + .26, .0062)}


def weights(V, kind):
    x, z = V[:, 0], V[:, 2]
    W = {k: np.zeros(len(V)) for k in REST}
    if kind == "head":
        n = sst(1.53, 1.60, z)
        W["head"], W["spine"] = n, 1 - n
        return W
    left = np.ones(len(V))
    for s, g in (("R", 1), ("L", -1)):
        S, a = REST["ua" + s], ARM * (g, 1, 1)
        t = (V - S) @ a
        r = np.linalg.norm(V - S - t[:, None] * a, axis=1)
        w = 0 * t if kind == "shorts" else sst(-.08, .10, t) * sst(.06, .12, x * g) * (1 if kind == "glove" else sst(.16, .10, r))
        f, hn = sst(LU - .045, LU + .045, t), sst(LU + LF - .03, LU + LF + .03, t)
        W["ua" + s], W["fa" + s], W["ha" + s] = w * (1 - f), w * f * (1 - hn), w * f * hn
        left = left - w
    wide = kind == "shorts"
    lg = sst(1.03, .84, z) if wide else sst(1.0, .88, z)
    b = sst(-.02, .02, x) if wide else sst(-.035, .035, x)
    for s, q in (("R", b), ("L", 1 - b)):
        kn, an = 0 * z if wide else sst(.565, .475, z), sst(.11, .06, z)
        W["th" + s], W["sh" + s], W["ft" + s] = left * lg * q * (1 - kn), left * lg * q * kn * (1 - an), left * lg * q * kn * an
    sp, hd = sst(1.02, 1.17, z), sst(1.53, 1.62, z)
    W["pel"], W["spine"], W["head"] = left * (1 - lg) * (1 - sp), left * (1 - lg) * sp * (1 - hd), left * (1 - lg) * sp * hd
    return W


def build(h):
    import bpy
    from mathutils import Matrix, Quaternion, Vector
    from mathutils.bvhtree import BVHTree
    f0 = h.slots[0][0]
    rng = np.random.default_rng(4)
    sc = h.sc

    # -------------------------------------------------------------- camera
    cam = h.cams[0]
    cam.animation_data_clear()
    cam.rotation_mode = "QUATERNION"
    q0 = None
    for t, c in zip(F, CAM):
        a, b, f = axes(t)
        q = Matrix(np.stack([a, b, -f], 1).tolist()).to_quaternion()
        if q0 and q0.dot(q) < 0:
            q.negate()
        q0 = q
        cam.location, cam.rotation_quaternion = c[:3].tolist(), q
        cam.keyframe_insert("location", frame=f0 + t)
        cam.keyframe_insert("rotation_quaternion", frame=f0 + t)
    cam.data.lens = 36 * FPX / 960
    cam.data.dof.use_dof, cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = True, 3.0, 4.0
    h.pivot = tuple(at(53, 412, 230, D=2.9))

    # -------------------------------------------------------------- materials
    def vcol(name, rough=.6, sss=0., spec=.35, bump=0., size=(1, 1, 1), depth=.02):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b, c = nt.nodes["Principled BSDF"], nt.nodes.new("ShaderNodeVertexColor")
        c.layer_name = "Col"
        nt.links.new(c.outputs[0], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = rough
        b.inputs["Specular IOR Level"].default_value = spec
        if bump:  # wrinkles, fixed to the undeformed cloth
            tc, mp, no, bu = (nt.nodes.new("ShaderNode" + k) for k in ("TexCoord", "Mapping", "TexNoise", "Bump"))
            mp.inputs["Scale"].default_value = size
            no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Distortion"].default_value = 1, 1, .7
            bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = bump, depth
            nt.links.new(tc.outputs["Generated"], mp.inputs[0])
            nt.links.new(mp.outputs[0], no.inputs["Vector"])
            nt.links.new(no.outputs[0], bu.inputs["Height"])
            nt.links.new(bu.outputs[0], b.inputs["Normal"])
        if sss:
            b.inputs["Subsurface Weight"].default_value = sss
            b.inputs["Subsurface Radius"].default_value = (.02, .008, .004)
            b.inputs["Subsurface Scale"].default_value = .5
        return m

    def smooth(ob):
        ob.data.polygons.foreach_set("use_smooth", np.ones(len(ob.data.polygons), bool))
        return ob

    def colour(ob, C):
        a = ob.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.concatenate([C, np.ones((len(C), 1))], 1).astype(np.float32).ravel())

    SKIN, CLOTH, SATIN, LEATHER = vcol("skin", .5, .12, .3), vcol("tee", .75, spec=.2, bump=.5, size=(4, 3, 5), depth=.05), vcol("satin", .32, spec=.4, bump=.55, size=(11, 8, 3), depth=.035), vcol("leather", .38, spec=.45)
    HAIR = h.mat("hair", (.005, .0045, .0045), .85, spec=.04)
    cache = {}

    def shape(k):
        if k not in cache:
            cache[k] = nets(*SHAPES[k])
        return cache[k]

    MARKS = "\u0e31\u0e34\u0e35\u0e36\u0e37\u0e47\u0e48\u0e49\u0e4a\u0e4b\u0e4c"

    def text_mesh(s, size, fnt, width=None, shear=0., offset=0., height=None):
        if len(s) > 1 and any(c in MARKS for c in s):  # Blender does not place Thai marks: set each letter by hand
            V, Fc, x, right, n = [], [], 0., 0., 0
            for c in s:
                v, f = text_mesh(c, size, fnt, None, 0, offset)
                w = np.ptp(v[:, 0])
                if c in MARKS:
                    up = size * (.66 + .17 * (n > 0))
                    v = v + (right - w / 2, up, 0)
                    n += 1
                else:
                    top = {"\u0e1b": .60, "\u0e2a": .56}.get(c, .50) * size
                    v = v + (x + w / 2, top - v[:, 1].max(), 0)
                    right, x, n = x + w, x + w + .07 * size, 0
                Fc += [tuple(i + len(V) for i in q) for q in f]
                V += v.tolist()
            V = np.array(V)
            V[:, 0] += shear * V[:, 1]
            V = V - (V.max(0) + V.min(0)) / 2
            if width:
                V[:, :2] *= width / np.ptp(V[:, 0])
            return V, Fc
        cu = bpy.data.curves.new("t", "FONT")
        cu.body, cu.size, cu.align_x, cu.align_y, cu.shear, cu.offset = s, size, "CENTER", "CENTER", shear, offset
        try:
            cu.font = bpy.data.fonts.load("C:/Windows/Fonts/" + fnt, check_existing=True)
        except RuntimeError:
            pass
        ob = bpy.data.objects.new("t", cu)
        sc.collection.objects.link(ob)
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(ob)
        V = np.array([v.co for v in me.vertices]).reshape(-1, 3)
        Fc = [tuple(p.vertices) for p in me.polygons]
        if len(V):
            V = V - (V.max(0) + V.min(0)) / 2
            if width:
                V[:, :2] *= width / np.ptp(V[:, 0])
            if height:
                V[:, 1] *= height / np.ptp(V[:, 1])
        return V, Fc

    def label(name, s, size, pos, mat, fnt="LeelaUIb.ttf", width=None, yaw=0., shear=0., offset=0., R=None, height=None):
        """Text in the x-z plane, read from -y; turned by yaw (rad). R: columns = reading direction, (unused), up."""
        V, Fc = text_mesh(s, size, fnt, width, shear, offset, height)
        V = np.stack([V[:, 0], 0 * V[:, 0], V[:, 1]], 1)
        if R is None:
            R = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]])
        return h.mesh(name, V @ np.asarray(R).T + np.array(pos), Fc, mat)

    # -------------------------------------------------------------- people
    def person(name, poses, look):
        ad = bpy.data.armatures.new(name)
        ao = bpy.data.objects.new(name, ad)
        h.col.objects.link(ao)
        bpy.context.view_layer.objects.active = ao
        bpy.ops.object.mode_set(mode="EDIT")
        for k, p in REST.items():
            b = ad.edit_bones.new(k)
            b.head, b.tail, b.roll = p.tolist(), (p + (0, 0, .1)).tolist(), 0
            if PAR[k]:
                b.parent = ad.edit_bones[PAR[k]]
        bpy.ops.object.mode_set(mode="OBJECT")
        last = {}
        for t, (pel, R, _) in poses.items():
            for k in REST:
                B = np.array(ad.bones[k].matrix_local.to_3x3())
                Rp = R[PAR[k]] if PAR[k] else np.eye(3)
                q = Matrix((B.T @ Rp.T @ R[k] @ B).tolist()).to_quaternion()
                if k in last and last[k].dot(q) < 0:
                    q.negate()
                last[k] = q
                pb = ao.pose.bones[k]
                pb.rotation_quaternion = q
                pb.keyframe_insert("rotation_quaternion", frame=f0 + t)
                if not PAR[k]:
                    pb.location = (B.T @ (pel - REST[k])).tolist()
                    pb.keyframe_insert("location", frame=f0 + t)

        def part(nm, V, Fc, mat, C, kind):
            ob = h.mesh(f"{name}_{nm}", V, Fc, mat)
            if C is not None:
                colour(ob, C)
            for k, w in weights(np.asarray(V), kind).items():
                q = np.round(w * 25).astype(int)
                if q.any():
                    g = ob.vertex_groups.new(name=k)
                    for v in np.unique(q[q > 0]):
                        g.add(np.flatnonzero(q == v).tolist(), float(v) / 25, "REPLACE")
            m = ob.modifiers.new("arm", "ARMATURE")
            m.object, m.use_deform_preserve_volume = ao, True
            if nm in ("body", "tee", "shorts"):
                m = ob.modifiers.new("relax", "CORRECTIVE_SMOOTH")
                m.use_only_smooth, m.iterations, m.factor = True, {"body": 4, "tee": 6, "shorts": 2}[nm], .5
            return smooth(ob)

        sk = np.array(look["skin"])
        V, Fc = shape("body")
        C = np.tile(sk, (len(V), 1))
        n = sst(.016, .009, np.hypot(np.abs(V[:, 0]) - .085, V[:, 2] - 1.362)) * (V[:, 1] > .05)
        C = C * (1 - n[:, None] * .55)
        x, y, z = V.T  # painted hollows: spine, shoulder blades, breast and belly lines, elbows and knees
        hol = .20 * sst(.04, .0, np.abs(x)) * (y < 0) * sst(1.02, 1.12, z) * sst(1.50, 1.40, z) + .09 * sst(.035, 0, np.abs(np.hypot((np.abs(x) - .05) / .8, z - 1.40) - .085)) * (y < -.04) * (z < 1.41)
        hol += (.17 * sst(.026, 0, np.abs(z - 1.318 - .25 * np.abs(np.abs(x) - .075))) * (np.abs(x) < .15) + .11 * sst(.022, 0, np.abs(x)) * (z < 1.42) * (z > 1.05) + .10 * sst(.012, 0, np.abs(np.mod(z - 1.08, .08) - .04)) * (np.abs(x) < .07) * (z < 1.28)) * (y > .04)
        C = C * (1 - np.clip(hol, 0, .5)[:, None] * (.75, 1, 1.1))
        if look.get("legs"):
            C[(V[:, 2] < 1.0) & (V[:, 2] > .2) & (np.abs(V[:, 0]) < .3)] = (.012, .012, .014)
            ta = (np.abs(V[:, 0]) - .172) * ARM[0] + (V[:, 2] - 1.452) * ARM[2]
            C[(V[:, 2] > .95) & (V[:, 2] < 1.475 + .25 * np.abs(V[:, 0])) & ((ta < .16) | (np.abs(V[:, 0]) < .2))] = look["tee"]
        if look.get("tee"):  # no body under the shirt
            Fc = Fc[~((V[:, 2] > 1.13) & (V[:, 2] < 1.465 + .2 * np.abs(V[:, 0])) & (ta < .12) & (np.abs(V[:, 0]) < .35))[Fc].all(1)]
        part("body", V, Fc, SKIN, C, "body")
        V, Fc = shape("head")
        C = np.tile(sk, (len(V), 1))
        X, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]

        def spot(cx, cz, rx, rz, rgb, a=1.):
            e = (sst(1.25, .85, np.hypot((X - cx) / rx, (z - cz) / rz)) * (y > .05) * a)[:, None]
            C[:] = C * (1 - e) + np.array(rgb) * e
        spot(0, 1.632, .025, .011, sk * (.95, .55, .55), .8)
        spot(0, 1.6325, .022, .002, (.08, .02, .02), .8)
        spot(.045, 1.67, .022, .018, sk * (1.05, .8, .78), .4)
        spot(.032, 1.707, .019, .009, sk * .45, .7)
        spot(.032, 1.706, .0135, .0042, (.30, .26, .24))
        spot(.031, 1.706, .006, .006, (.01, .008, .008))
        spot(.032, 1.712, .017, .0022, (.01, .008, .008))
        spot(.034, 1.728, .021, .0042, (.02, .015, .013), .9)
        c0, k1 = np.array([0, 0, 1.58]), look.get("head", 1.08)
        grow = lambda V: V + sst(1.53, 1.60, V[:, 2:]) * ((V - c0) * (k1 - 1) + (0, .012, -.028))  # noqa: E731
        part("head", grow(V), Fc, SKIN, C, "head")
        # hair: a cap and locks combed from the crown (azimuth 0 = face, 180 = nape)
        Hv, Hf = [], []
        cen, rad = np.array([0, -.012, 1.722]), np.array([.084, .104, .097])
        lim = lambda a: math.radians(np.interp(abs(a), [0, 35, 60, 80, 100, 130, 180], [60, 64, 73, 88, 102, 116, 120]))  # noqa: E731

        def skull(az, th, r=1.):
            a = math.radians(az)
            return cen + rad * r * np.array([math.sin(a) * math.sin(th), math.cos(a) * math.sin(th), math.cos(th)])
        for i in range(49):
            for j in range(13):
                az = -180 + i * 7.5
                Hv.append(skull(az, lim(az) * j / 12))
                if i < 48 and j < 12:
                    k = i * 13 + j
                    Hf.append((k, k + 1, k + 14, k + 13))
        for _ in range(look.get("locks", 1300)):
            az = rng.uniform(-180, 180)
            e = lim(az) * rng.uniform(.62, 1.16)
            s0, sw, r0, w0, flick, b = rng.uniform(0, .55) * e, rng.normal(14, 26), rng.uniform(1.03, 1.15), rng.uniform(.0035, .0075), rng.uniform(-.06, .07), len(Hv)
            pts = [skull(az + sw * u, s0 + (e - s0) * u, r0 + flick * u ** 3 + .03 * math.sin(u * 3)) for u in np.linspace(0, 1, 8)]
            for i, p in enumerate(pts):
                T, N = unit(pts[min(i + 1, 7)] - pts[max(i - 1, 0)]), unit(p - cen)
                B, w = np.cross(T, N), w0 * (.35 + 1.1 * math.sin(math.pi * min(.97, .18 + .82 * i / 7)))
                for a in range(4):
                    Hv.append(p + w * (math.cos(a * math.pi / 2) * B * 1.3 + .55 * math.sin(a * math.pi / 2) * N))
                    if i < 7:
                        k = b + i * 4
                        Hf.append((k + a, k + (a + 1) % 4, k + 4 + (a + 1) % 4, k + 4 + a))
        part("hair", grow(np.array(Hv)), Hf, HAIR, None, "head")
        # shorts
        V, Fc = shape("shorts")
        x, y, z = V.T
        C, out = np.zeros((len(V), 3)), np.abs(x)
        if look["shorts"] == "red":
            C[:] = (.50, .008, .014)
            C[(out > .13) & (np.abs(y) < .055 + .02 * (1 - z))] = (.005, .045, .16)
            C[z > 1.0] = (.005, .052, .18)
            C[(z > 1.0) & (out < .05) & (y > 0)] = (.6, .6, .62)
        elif look["shorts"] == "silver":
            C[:] = (.66, .62, .55)
            C[(x < -.085) & (y > -.02)] = (.42, .23, .03)
            C[z > 1.03] = (.02, .02, .02)
            C[(z > 1.058) & (z < 1.085)] = (.6, .58, .52)
            C[(z > 1.03) & (x < -.02) & (x > -.13) & (y > 0)] = (.4, .22, .03)
            C[z < .745] = (.03, .025, .02)
            C[(out > .18) & (np.abs(y) < .015)] = (.4, .22, .03)
        else:
            C[:] = look["shorts"]
        hem = look.get("hem", .70) + .035 * np.abs(np.sin(8 * y))
        part("shorts", V, Fc[(z > hem)[Fc].all(1)], SATIN, C, "shorts")
        tree = BVHTree.FromPolygons([tuple(v) for v in V.tolist()], Fc.tolist())

        def decal(nm, s, c, mat, width, off, fat=0.):
            T, Tf = text_mesh(s, .1, "LeelaUIb.ttf", width, 0, fat)
            P = []
            for q in T:
                o = Vector((c[0] - q[0], 1, c[1] + q[1]))
                hit = tree.ray_cast(o, Vector((0, -1, 0)))[0]
                P.append((o.x, (hit.y if hit else 0) + off, o.z))
            part(nm, np.array(P), Tf, mat, None, "shorts")
        if look["shorts"] == "red":
            for w, x in (("มวย", .105), ("ไทย", -.105)):
                decal("txt0", w, (x - .003, .877), h.mat("shorts_dark", (.02, .03, .12)), .165, .007)
                decal("txt", w, (x, .88), h.mat("shorts_gold", (.75, .50, .08)), .16, .012)
        elif look["shorts"] == "silver":
            decal("txt0", "มวย", (-.108, .872), h.mat("black", (.01, .01, .01), .6), .15, .008)
            decal("txt", "มวย", (-.105, .875), h.mat("pale", (.6, .55, .45)), .142, .013)
        if look.get("glove"):
            V, Fc = shape("glove")
            Q = V - REST["haR"]
            l, b, q = Q @ ARM, Q @ GL, Q @ GS
            C = np.tile(np.array(look["glove"]), (len(V), 1))
            cf = l < .045
            C[cf] = look["cuff"]
            C[(l < -.052) | ((l > .03) & cf)] = look["trim"]
            if look.get("palm"):
                C[(b < -.03) & (l < .15) & (l > .05) & (q < .03)] = look["palm"]
            C[((l - .12) ** 2 + q ** 2 < .022 ** 2) & (b > 0)] = (.62, .6, .58)
            Vg = V + (V - REST["haR"] - ARM * .02) * .13 * sst(0, .06, l)[:, None]
            for g in (1, -1):
                part("glove%d" % g, Vg * (g, 1, 1), Fc if g > 0 else Fc[:, ::-1], LEATHER, C, "glove")
        if look.get("tee"):
            V, Fc = shape("tee")
            part("tee", V, Fc, CLOTH, np.tile(np.array(look["tee"]), (len(V), 1)), "body")

    person("Teal", {t: pose(t, p) for t, p in TEAL.items()}, dict(skin=(.50, .30, .21), tee=(.009, .010, .012), legs=1, shorts="silver", glove=(.09, .56, .58), cuff=(.14, .58, .6), trim=(.01, .05, .06), palm=(.012, .02, .022), head=1.16))
    person("Gold", {t: pose(t, p) for t, p in GOLD.items()}, dict(skin=(.66, .45, .355), shorts="red", hem=.74, glove=(.82, .46, .035), cuff=(.72, .38, .02), trim=(.10, .06, .01), head=1.13))

    # boys training in the yard
    def boy(name, keys, deg, first, last, sit=False):
        P = {}
        y = math.radians(deg)
        fwd, zz = np.array([math.cos(y), math.sin(y), 0]), np.array([0, 0, 1.])
        for t, foot in keys.items():
            R = {"pel": frame(zz, fwd), "spine": frame(zz + .2 * fwd, fwd), "head": frame(zz, fwd)}
            for s, g in (("R", 1), ("L", -1)):
                side, pv = np.cross(fwd, zz) * g, R["spine"]
                for n, v in (("ua", fwd * .4 + side * .25 - .9 * zz), ("fa", fwd * .7 + .6 * zz - side * .2), ("ha", fwd * .5 + .6 * zz)):
                    pv = R[n + s] = turn(pv @ (ARM * (g, 1, 1)), v) @ pv
                R["th" + s] = turn((0, 0, -1), fwd + side * .2 - .25 * zz if sit else fwd * (.25 * g) + side * .12 - zz) @ R["pel"]
                R["sh" + s] = turn(R["th" + s] @ (0, 0, -1), fwd * (.15 if sit else -.2 + .1 * g) - zz) @ R["th" + s]
                R["ft" + s] = frame(zz, fwd)
            P[t] = (np.array(foot) + zz * (.55 if sit else .93), R, None)
        person(name, P, dict(locks=250, skin=(.40, .24, .17), shorts=(.12, .02, .04) if sit else (.03, .02, .03)))
        for o in list(h.col.objects):
            if o.name.startswith(name) and o.type == "MESH":
                h.during(o, 0, first, last)

    boy("BoySit", {9: at(9, 224, 310, z=FLOOR)}, -60, 0, 110, sit=True)
    boy("BoyA", {142: at(142, 213, 252, z=FLOOR), 186: at(186, 187, 262, z=FLOOR), 230: at(230, 242, 248, z=FLOOR)}, 60, 111, 240)
    boy("BoyB", {142: at(142, 285, 268, z=FLOOR), 186: at(186, 250, 272, z=FLOOR), 230: at(230, 347, 270, z=FLOOR)}, 170, 111, 240)

    # -------------------------------------------------------------- ring
    canvas = h.mat("canvas", (.088, .076, .065), .9, noise=.36, scale=7, spec=.12)
    seam, white, black = h.mat("seam", (.035, .032, .03), .9), h.mat("white", (.80, .82, .85), .6), h.mat("black", (.01, .01, .01), .6)
    navy, red = h.mat("navy", (.012, .035, .085), .5, spec=.4), h.mat("red", (.36, .012, .02), .42, spec=.45)
    rope_n, tape = h.mat("rope_navy", (.016, .045, .085), .45), h.mat("tape", (.46, .45, .46), .6)
    h.box("canvas", (-.55, -6.7, -.06, 6.6, .65, 0), canvas)
    h.boxes("seams", [(x - .006, -6.7, 0, x + .006, .65, .003) for x in (.65, 1.84, 3.03, 4.2)] + [(-.55, -2.6, 0, 6.6, -2.588, .003)], seam)
    h.box("apron", (-.50, -6.65, FLOOR, 6.5, .60, -.06), h.mat("apron", (.10, .11, .13), .8))
    h.boxes("edging", [(-.62, -6.75, -.10, -.55, .72, .012), (-.62, .65, -.10, 6.6, .72, .012)], h.mat("edging", (.42, .40, .37), .8, noise=.2))
    RZ, L = [1.35, 1.086, .746, .449], 6.03
    for k, z in enumerate(RZ):
        sag = lambda u: z - .02 * math.sin(math.pi * u / L)  # noqa: E731
        ln = lambda a, b, f: [f(u) for u in np.linspace(a, b, 14)]  # noqa: E731
        left, right, east = lambda u: (0, -u, sag(u)), lambda u: (u, 0, sag(u)), lambda u: (L, -u, sag(u))  # noqa: E731
        h.tube(f"ropeB{k}", ln(0, 3.02, left), .0225, rope_n)
        h.tube(f"ropeR{k}", ln(3.02, L, left), .0235, red)
        h.tube(f"ropeS{k}", ln(0, L, right), .0225, red)
        h.tube(f"ropeE{k}", ln(0, L, east), .0225, red)
        h.tube(f"tapes{k}", [ln(u, u + .085, left) for u in (.35, 1.2, 2.35, 3.35, 4.75)] + [ln(u, u + .10, right) for u in (1.5, 2.2, 3.4, 4.8)], .0245, tape)
        for u in (.35, 1.2, 2.35, 3.35, 4.75):
            label("tl", "ASAWINDOW", .03, (.0258, -u - .043, sag(u)), navy, "arialbd.ttf", .075, yaw=math.pi / 2)
    for nm, x, y, m in (("tieB", 0, -2.0, rope_n), ("tieR", 0, -4.02, red), ("tieS", 2.61, 0, red), ("tieS", 4.4, 0, red)):
        V, Fc = [], []
        al, ac = (np.array([0, 1., 0]), np.array([1., 0, 0])) if y else (np.array([1., 0, 0]), np.array([0, 1., 0]))
        for i, z in enumerate(np.linspace(1.385, .30, 22)):
            w, q = .032 + .016 * max(0, 1 - abs(z - 1.36) / .10) + .004 * math.sin(i), .030 if min(abs(z - r) for r in RZ) < .05 else .016
            c = np.array([x, y + (-.045 + .12 * (1.36 - z) if y else 0), z])
            V += [c + al * w * math.cos(a) + ac * q * math.sin(a) for a in np.arange(8) * math.pi / 4]
            if i:
                k = 8 * i
                Fc += [(k - 8 + a, k - 8 + (a + 1) % 8, k + (a + 1) % 8, k + a) for a in range(8)]
        smooth(h.mesh(nm, V, Fc, m))
        for z in (1.16, .86):  # letters run down the strap
            if y:
                B, p = np.stack([np.array([0, .12, -1.]), np.array([1., 0, 0]), np.array([0, 1., .12])], 1), (.036, y - .045 + .12 * (1.36 - z), z)
            else:
                B, p = np.stack([np.array([0, 0, -1.]), np.array([0, 1., 0]), np.array([1., 0, 0])], 1), (x, -.036, z)
            label("tieText", "ปิ่นสินชัย", .07, p, tape, width=.20, R=B)

    def pad(cx, cy, ang, m, txt):
        M = Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(ang, 4, "Z")
        for b, v in (((-.175, -.07, .38, .175, .06, 1.37), .035), ((-.165, -.085, 1.30, .165, .09, 1.43), .05)):
            ob = h.boxes("pad", [b], m, bevel=v)
            ob.matrix_local = M
        h.tube("post", [(cx, cy, FLOOR), (cx, cy, 1.36)], .035, h.mats["white"])
        if txt:
            P = lambda x, z: tuple(M @ Vector((x, -.0745, z)))  # noqa: E731
            label("padText", "ASAWINDOW", .06, P(0, .80), white, "arialbd.ttf", .27, yaw=ang)
            label("padText2", "MUAYTHAI GYM", .03, P(0, .755), white, "arial.ttf", .16, yaw=ang)
            for q in ([(-.10, .90), (-.085, .97), (-.04, 1.0), (.04, .985), (.085, 1.0), (.10, .95), (.06, .93), (0, .935), (-.05, .92), (-.08, .86)], [(.03, .96), (.07, .93), (.10, .87), (.085, .86), (.05, .91)],
                      [(-.05, .95), (-.03, .95), (0, .87), (-.02, .86)], [(-.03, .99), (.02, .99), (.035, 1.06), (0, 1.10), (-.03, 1.06)], [(-.015, 1.09), (.015, 1.09), (.02, 1.125), (-.01, 1.13)],
                      [(-.09, 1.06), (-.08, 1.06), (.05, 1.03), (.05, 1.02)], [(-.08, .95), (-.12, 1.01), (-.10, 1.05), (-.05, .99)], [(.08, .99), (.13, 1.01), (.14, .99), (.09, .96)]):
                h.mesh("horse", [P(*a) for a in q], [tuple(range(len(q)))], white)
    pad(.02, -.02, math.radians(38), navy, True)
    pad(L, 0, math.radians(-45), red, False)
    pad(0, -L - .35, math.radians(135), red, False)
    pad(L, -L, math.radians(-135), navy, False)

    # -------------------------------------------------------------- hall
    brown, dark = h.mat("steel", (.085, .038, .032), .5, spec=.4), h.mat("dark_steel", (.022, .020, .022), .6)
    wall = h.mat("wall", (.74, .77, .82), .7, noise=.04, scale=.8)
    h.box("ground", (-40, -30, FLOOR - .2, 30, 40, FLOOR), h.mat("floor", (.34, .35, .37), .6, noise=.14, scale=.6, spec=.4))

    def beams(name, segs, w, m):
        V, Fc = [], []
        for a, b in segs:
            a, b = np.array(a, float), np.array(b, float)
            T = unit(b - a)
            N = unit(np.cross(T, (0, 0, 1)) if abs(T[2]) < .95 else np.array([1., 0, 0]))
            B, k = np.cross(T, N), len(V)
            V += [p + w * (i * N + j * B) for p in (a, b) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            Fc += [(k, k + 1, k + 2, k + 3), (k + 7, k + 6, k + 5, k + 4)] + [(k + i, k + 4 + i, k + 4 + (i + 1) % 4, k + (i + 1) % 4) for i in range(4)]
        return h.mesh(name, V, Fc, m)

    def truss(name, a, b, z0, z1, n, w, m, z1b=None):
        a, b = np.array(a, float), np.array(b, float)
        z1b = z1 if z1b is None else z1b
        p = lambda u, top: np.append(a + (b - a) * u, (z1 + (z1b - z1) * u) if top else z0)  # noqa: E731
        S = [(p(0, 0), p(1, 0)), (p(0, 1), p(1, 1))]
        for i in range(n):
            S += [(p(i / n, 0), p(i / n, 1)), (p(i / n, i % 2), p((i + 1) / n, 1 - i % 2))]
        beams(name, S, w, m)

    def corrugated(name, a, b, z0, z1, m, pitch):
        a, b = np.array(a, float), np.array(b, float)
        D = np.linalg.norm(b - a)
        T = (b - a) / D
        N, V = np.array([-T[1], T[0]]), []
        for i in range(int(D / pitch)):
            for u, o in ((0, 0), (.62, 0), (.72, 1), (.9, 1)):
                q = a + T * (i + u) * pitch + N * o * .03
                V += [(*q, z0), (*q, z1)]
        h.mesh(name, V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(V) // 2 - 1)], m)

    xs = [WX, -4.45, -8.56, -12.68, -16.8]
    tin = h.mat("tin", (.20, .27, .30), .5, noise=.12, scale=1.5)
    h.box("fascia", (-17, WY, 1.53, WX, WY + .06, 2.26), wall)
    h.boxes("fascia_beams", [(-17, WY - .04, 1.46, WX, WY + .08, 1.535), (-17, WY - .03, 2.255, WX, WY + .08, 2.30)], brown)
    beams("columns", [((x, WY - .03, 1.46), (x, WY - .03, 5.2)) for x in xs], .05, brown)
    truss("trussF", (-17, WY + .02), (WX, WY + .02), 2.36, 2.74, 14, .022, h.mat("steel2", (.15, .068, .05), .5))
    corrugated("tin", (-17, WY + .25), (WX, WY + .25), 2.2, 5.5, tin, .24)
    beams("tinposts", [((x, WY + .2, 2.3), (x, WY + .2, 5.4)) for x in np.arange(-16, 0, 1.37)], .02, dark)
    h.tube("cable", [(x, WY - .06, 2.33 + .02 * math.sin(x * 3)) for x in np.linspace(-13, WX, 40)], .008, white)
    for x in xs:
        h.tube("pillar", [(x - .06, WY + .12, FLOOR), (x - .06, WY + .12, 1.5)], .14, h.glow("pillarw", (.74, .77, .81), .22))
    p = at(230, 559, 200, Y=3.3)
    h.tube("pillar3", [(p[0], 3.3, FLOOR), (p[0], 3.3, 1.5)], .085, white)
    lamp = h.glow("lamp", (1, 1, 1), 5)
    for x0, x1, y in ((18, 65, 36), (193, 255, 31), (435, 523, 27)):
        a, b = at(230, x0, y, Y=WY - .1), at(230, x1, y, Y=WY - .1)
        h.tube("tube", [(a[0], WY - .1, 2.2), (b[0], WY - .1, 2.2)], .03, lamp)
    sign = h.mat("sign", (.60, .63, .68), .6)
    ink, rink = h.mat("ink", (.05, .055, .07), .7), h.mat("redink", (.42, .05, .07), .7)
    a, b = at(230, 412, 30, Y=WY)[0], at(230, 548, 82, Y=WY)[0]
    h.box("signT", (a, WY - .03, 1.57, b, WY - .003, 2.12), h.mat("signw", (.68, .71, .76), .6))
    h.tube("signT_edge", [(x, WY - .035, z) for x, z in ((a, 1.57), (b, 1.57), (b, 2.12), (a, 2.12), (a, 1.57))], .008, sign)
    label("signT_text", "ค่ายมวยปิ่นสินชัย", .3, ((a + b) / 2, WY - .04, 1.86), ink, "LeelaUIb.ttf", (b - a) * .87, shear=.2)
    a, b = at(230, 185, 37, Y=WY)[0], at(230, 268, 75, Y=WY)[0]
    h.box("signJ", (a, WY - .02, 1.60, b, WY - .003, 2.12), h.mat("signj", (.66, .69, .76), .6))
    label("signJ_text", "ムエタイ", .3, ((a + b) / 2, WY - .03, 1.86), rink, "meiryob.ttc", (b - a) * .47)
    # fan on the second column
    c, bm = at(230, 328, 72, Y=WY - .45), h.mat("fan", (.03, .032, .035), .5)
    rings = [[c + np.array([r * math.cos(a), -.06 * (1 - r / .28), r * math.sin(a)]) for a in np.linspace(0, 2 * math.pi, 25)] for r in (.28, .2, .12)]
    rings += [[c + np.array([0, -.06, 0]), c + .28 * np.array([math.cos(a), 0, math.sin(a)])] for a in np.linspace(0, 2 * math.pi, 28)[:-1]]
    h.tube("fan", [[tuple(p) for p in q] for q in rings], .005, bm)
    for a in (.4, 2.5, 4.6):
        d, e = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), .3, math.cos(a)])
        h.mesh("blade", [c + .03 * d, c + .22 * d - .08 * e, c + .24 * d + .05 * e, c + .08 * d + .06 * e], [(0, 1, 2, 3)], bm)
    h.tube("fanarm", [tuple(c + np.array([0, .03, 0])), tuple(c + np.array([.1, .2, -.1])), (-4.45, WY, c[2] - .1), (-4.45, WY, c[2] + .5)], .03, bm)

    # right wall (turned 6 degrees): wp(along, out of the wall, up)
    cr, sr = math.cos(WTH), math.sin(WTH)
    wp = lambda u, o, z: (WX + u * cr + o * sr, WY + u * sr - o * cr, z)  # noqa: E731
    WM = Matrix.Translation((WX, WY, 0)) @ Matrix.Rotation(WTH, 4, "Z")

    def wbox(name, u0, u1, o0, o1, z0, z1, m):
        ob = h.boxes(name, [(u0, -o1, z0, u1, -o0, z1)], m)
        ob.matrix_local = WM
        return ob
    wbox("rwall", 0, 11, -.1, 0, FLOOR, 2.32, wall)
    wbox("ledge", 0, 11, 0, .012, 1.515, 1.53, sign)
    wbox("window", .45, 3.05, 0, .006, -.6, .88, h.glow("window", (.90, .92, .95), .62))
    wbox("windowtop", 1.15, 3.1, 0, .03, .88, .91, sign)
    wbox("window2", 4.1, 6.5, 0, .006, -.35, .88, h.mats["window"])
    wbox("wbeam", 0, 11, 0, .10, 2.30, 2.40, dark)
    truss("trussR", wp(0, .05, 0)[:2], wp(11, .05, 0)[:2], 2.40, 2.80, 12, .022, dark)
    corrugated("beige", wp(0, -.15, 0)[:2], wp(11, -.15, 0)[:2], 2.3, 3.4, h.mat("beige", (.36, .29, .21), .7), .16)
    wlab = lambda n, s, u, z, w, m, f, o=.03, **k: label(n, s, .3, wp(u, o, z), m, f, w, yaw=WTH, **k)  # noqa: E731
    wbox("signR", 1.255, 2.885, 0, .015, 1.63, 2.128, sign)
    wlab("signR_text", "มวยไทย", 2.05, 1.88, .74, rink, "LeelaUIb.ttf", shear=.12)
    for u, g in ((1.27, 1), (2.87, -1)):
        for z, k in ((1.645, 1), (2.113, -1)):
            h.mesh("orn", [wp(u, .02, z), wp(u + g * .22, .02, z), wp(u + g * .10, .02, z + k * .04), wp(u + g * .04, .02, z + k * .08), wp(u, .02, z + k * .16)], [(0, 1, 2, 3, 4)], h.mat("orn", (.50, .24, .27), .7))
    wbox("banner", 1.203, 2.823, 0, .015, .933, 1.427, h.mat("banner", (.012, .045, .12), .5))
    for s, z, w in (("MUAY", 1.285, .56), ("THAI", 1.085, .50)):
        wlab("ban", s, 1.93, z, w, h.mat("bsil", (.56, .53, .47)), "impact.ttf", height=.175)
    poster, fig = h.mat("poster", (.03, .025, .025), .5), h.mat("figure", (.45, .26, .16), .7)
    for u0, u1, z0, z1, m in ((.60, .95, .95, 1.43, poster), (2.98, 3.5, .93, 1.43, h.mat("poster2", (.20, .045, .03), .5)), (.35, .62, .52, .74, poster)):
        wbox("poster", u0, u1, 0, .012, z0, z1, m)
        c, k = (u0 + u1) / 2, z1 - z0
        for pts in ([(-.05, .1), (.02, .1), (.06, .5), (.03, .75), (-.06, .7)], [(-.02, .76), (.04, .76), (.04, .9), (-.02, .9)], [(.02, .6), (.2, .72), (.2, .78), (.02, .7)], [(-.04, .3), (-.2, .12), (-.14, .08), (.03, .25)]):
            h.mesh("fig", [wp(c + x * k, .015, z0 + z * k) for x, z in pts], [tuple(range(len(pts)))], fig)
    disc = lambda r, o: [(WX - .06 + r * math.cos(a), WY - .22 - o, 1.20 + r * math.sin(a)) for a in np.arange(24) * math.pi / 12]  # noqa: E731
    for r, o, m in ((.12, .03, black), (.095, .035, sign), (.08, .038, h.mat("clockf", (.08, .09, .1)))):
        h.mesh("clock", disc(r, o), [tuple(range(24))], m)
    # shelves with gloves, pads and head guards
    so, U0, U1, Z1, Z2 = .42, .35, 6.5, .40, -.02
    metal = h.mat("shelf", (.28, .30, .33), .45, metal=.3)
    for z in (Z1, Z2, -.5):
        wbox("shelf", U0, U1, so - .36, so, z - .045, z, metal)
    for u in np.arange(U0, U1 + .1, .88):
        for o in (so - .35, so - .02):
            wbox("rack", u, u + .035, o, o + .03, FLOOR, Z1 + .05, metal)
    GV, GF = shape("glove")
    low = {}
    for k, c in dict(blue=(.02, .07, .28), red=(.45, .02, .03), black=(.015, .015, .018), white=(.55, .55, .56), grey=(.22, .22, .23)).items():
        o = smooth(h.mesh("gear_" + k, GV - REST["haR"] - ARM * .08, GF, h.mat("gear_" + k, c, .4, spec=.45)))
        o.modifiers.new("d", "DECIMATE").ratio = .12
        bpy.context.view_layer.update()
        low[k] = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(o)
    for z in (Z1, Z2):
        for u in np.arange(U0 + .1, U1, .145):
            for row in range(2):
                if z == Z1 and row == 0 and min(abs(u - q) for q in (1.5, 1.95, 2.22, 2.55, 2.9, 3.4, 4.1)) < .15:
                    continue
                kinds = "blue blue black black" if u < 1.35 else "red black black grey white black" if z == Z1 else "blue black white black blue red black" if u < 2.3 else "red red red black"
                ob = bpy.data.objects.new("gear", low[rng.choice(kinds.split())])
                h.col.objects.link(ob)
                s = rng.uniform(.85, 1.15)
                ob.matrix_world = Matrix.Translation(wp(u + rng.normal() * .02, so - .10 - .16 * row, z + .065 * s + .04 * row)) @ Quaternion(Vector(rng.normal(size=3)).normalized(), rng.uniform(0, 6)).to_matrix().to_4x4() @ Matrix.Scale(s, 4)
    for u, k, s in ((1.50, "red", .15), (1.95, "white", .18), (2.22, "grey", .12), (2.55, "red", .16), (2.9, "black", .18), (3.4, "white", .17), (4.1, "red", .17)):
        V = np.array([(-.8, -.5, 0), (.8, -.5, 0), (.65, .5, 0), (-.65, .5, 0), (-1, -.4, .95), (.55, -.4, 1.25), (.5, .3, 1.2), (-.8, .3, .95)]) * s
        ob = h.mesh("focuspad", V, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], h.mats["gear_" + k])
        b = ob.modifiers.new("b", "BEVEL")
        b.width, b.segments = .3 * s, 4
        smooth(ob)
        ob.matrix_local = Matrix.Translation(wp(u, so - .06, Z1)) @ Matrix.Rotation(rng.uniform(-.4, .4), 4, "Z")

    # roof: low and dark over the right half, a truss from the corner column towards us
    beams("corner", [((WX, WY - .05, 1.4), (WX, WY - .05, 3.0))], .07, brown)
    truss("trussBig", (WX, WY - .05), (WX - 1.28, -9), 2.36, 2.80, 18, .035, brown, 4.2)
    rz = lambda y: 2.84 + (WY - y) * .14  # noqa: E731
    h.mesh("roof", [(WX, WY + .4, rz(WY + .4)), (12, WY + 1.6, rz(WY + .4)), (12, -12, rz(-12)), (WX, -12, rz(-12))], [(0, 1, 2, 3)], h.mat("roof", (.035, .038, .042), .6))
    beams("purlins", [((WX, y, rz(y) - .05), (12, y, rz(y) - .05)) for y in np.arange(-11, WY, .95)] + [((x, WY, rz(WY) - .09), (x, -12, rz(-12) - .09)) for x in np.arange(WX + 2, 12, 2)], .025, h.mat("purlin", (.07, .065, .07), .5))
    h.mesh("roofL", [(WX, 3, 5.3), (-22, 3, 5.3), (-22, -16, 6.4), (WX, -16, 6.4)], [(0, 1, 2, 3)], h.mat("roofL", (.16, .19, .21), .6))
    beams("roofLb", [((x, 3, 5.2), (x, -14, 6.3)) for x in np.arange(-19, 0, 2.05)], .05, brown)

    # -------------------------------------------------------------- floor mats
    c, s = math.cos(.025), math.sin(.025)
    tile = {"l": [], "d": [], "s": []}
    for i in range(-5, 3):
        for j in range(-8, 1):
            o = (i + j) % 2
            k = ("d" if o else "l") if i < 1 else ("l" if o else "s")
            tile[k] += [(-5.62 + a * c - b * s, -.76 + a * s + b * c, FLOOR + .012) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
    for k, m in (("l", h.mat("matl", (.52, .52, .56), .6)), ("d", h.mat("matd", (.14, .145, .155), .65)), ("s", h.mat("mats", (.085, .10, .115), .65))):
        h.mesh("mats_" + k, tile[k], np.arange(len(tile[k])).reshape(-1, 4), m)
    fl = lambda q, z=.01: [at(230, x, y, z=FLOOR + z) for x, y in q]  # noqa: E731
    h.mesh("matblue", fl([(347, 303), (432, 319), (575, 268), (470, 258)]), [(0, 1, 2, 3)], h.mat("matblue", (.05, .26, .38), .6))
    h.mesh("matgrey", fl([(195, 268), (335, 288), (420, 262), (270, 246)], .008), [(0, 1, 2, 3)], h.mat("matgrey", (.30, .31, .31), .8))

    # -------------------------------------------------------------- yard: bags, benches, trees, fence
    def bag(t, x, y0, y1, r, m, floor_y, txt=None):
        b = at(t, x, floor_y, z=FLOOR)
        D = (b - CAM[F.index(t)][:3]) @ axes(t)[2]
        top, bot = at(t, x, y0, D=D), at(t, x, y1, D=D)
        V, Fc = [], []
        for i, (u, q) in enumerate([(0, 0), (0, .85), (.03, 1), (.85, 1), (.95, .92), (1, .8), (1, 0)]):
            V += [(bot[0] + r * q * math.cos(a), bot[1] + r * q * math.sin(a), bot[2] + (top[2] - bot[2]) * u) for a in np.arange(20) * math.pi / 10]
            if i:
                k = 20 * i
                Fc += [(k - 20 + a, k - 20 + (a + 1) % 20, k + (a + 1) % 20, k + a) for a in range(20)]
        smooth(h.mesh("bag", V, Fc, m))
        ht = top[2] + .30
        h.tube("chains", [[(top[0] + r * .8 * math.cos(a), top[1] + r * .8 * math.sin(a), top[2]), (top[0], top[1], ht)] for a in np.arange(4) * math.pi / 2] + [[(top[0], top[1], ht), (top[0], top[1], 1.5)]], .012, black)
        if txt:  # letters run down the bag
            d = unit((CAM[0][:3] - bot) * (1, 1, 0))
            d = unit(d + .6 * np.array([-d[1], d[0], 0]))
            side = np.array([-d[1], d[0], 0])
            label("bagtext", txt, .2, np.array([bot[0], bot[1], top[2] * .42 + bot[2] * .58]) + d * (r + .012), white, "arialbd.ttf", (top[2] - bot[2]) * .5, R=np.stack([np.array([0, 0, -1.]), d, side], 1))
    blue = h.mat("bagblue", (.012, .13, .36), .4, spec=.4)
    bag(230, 187, 133, 218, .17, h.mat("bagwhite", (.62, .64, .67), .5), 238)
    bag(230, 277, 145, 237, .17, blue, 249)
    bag(230, 415, 145, 290, .17, blue, 292, "STYLE")
    bag(230, 541, 178, 258, .10, h.mat("bagred", (.50, .03, .06), .45), 262)
    wood = h.mat("bench", (.17, .13, .115), .7)

    def bench(t, p0, p1):
        a, b, z = at(t, *p0, z=FLOOR), at(t, *p1, z=FLOOR), np.array([0, 0, .45])
        d = unit(b - a)
        n = np.array([-d[1], d[0], 0]) * .35
        top = [a + z, b + z, b + n + z, a + n + z]
        h.mesh("bench", top + [q - (0, 0, .04) for q in top], [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], wood)
        beams("legs", [(q, q + z) for u in (.05, .5, .95) for q in (a + (b - a) * u, a + (b - a) * u + n)] + [(a + .25 * z, b + .25 * z)], .018, brown)
    for q in ((230, (35, 235), (128, 252)), (230, (212, 233), (262, 226)), (97, (2, 270), (70, 268)), (53, (0, 300), (78, 303))):
        bench(*q)
    p = at(230, 129, 252, z=FLOOR)
    h.boxes("backpack", [(p[0] - .17, p[1], FLOOR, p[0] + .17, p[1] + .2, FLOOR + .42)], h.mat("pack", (.02, .024, .028), .7), bevel=.07)
    q = at(230, 80, 252, z=FLOOR)
    h.boxes("shoes", [(q[0] + k * .16, q[1], FLOOR, q[0] + k * .16 + .1, q[1] + .25, FLOOR + .07) for k in range(3)], white, bevel=.03)
    # back wall with shields, dumb-bells
    ex = at(230, 120, 200, Y=7.5)[0]
    h.box("backwall", (-26, 7.5, FLOOR, ex, 7.6, 4), h.glow("backwall", (.60, .63, .66), .45))
    for x, y in ((60, 115), (98, 115), (62, 145), (100, 145)):
        q, big = at(230, x, y, Y=7.45), y < 130
        h.mesh("shield", [(q[0] + (.3 if big else .42) * math.cos(a), 7.45, q[2] + (.46 if big else .12) * math.sin(a)) for a in np.arange(20) * math.pi / 10], [tuple(range(20))], h.mat("shield%d" % big, (.40, .46, .42) if big else (.78, .78, .8), .7))
    for k in range(2):
        h.tube("bells", [[(u, 6.6 + .3 * k, -.35 + .28 * k), (u + .12, 6.6 + .3 * k, -.35 + .28 * k)] for u in np.arange(-19, ex - .2, .22)], .11, black)
    h.boxes("rackb", [(-19, 6.5, -.5, ex, 6.8, -.45), (-19, 6.8, -.22, ex, 7.1, -.17)], dark)
    # bright yard behind
    h.box("outside", (-40, 22, -3, 25, 22.1, 14), h.glow("outside", (.90, .97, .95), 1.0))
    h.box("lowwall", (ex, 12.5, FLOOR, 12, 12.6, FLOOR + .75), h.glow("lowwall", (.66, .69, .70), .35))
    h.boxes("fence", [(x, 12.5, FLOOR + .75, x + .05, 12.55, FLOOR + 1.9) for x in np.arange(ex, 10, .19)] + [(ex, 12.5, FLOOR + 1.8, 10, 12.55, FLOOR + 1.88)], h.glow("fence", (.62, .66, .67), .3))
    px = [at(230, x, 150, Y=6.0)[0] for x in (150, 291, 475)]
    beams("poles", [((x, 6.0, FLOOR), (x, 6.0, 3)) for x in px] + [((-14, 6.0, z), (3, 6.0, z)) for z in (1.25, 1.75)], .05, brown)
    bark = h.mat("bark", (.20, .145, .10), .9, noise=.4, scale=9)
    for x0, y0, x1, y1, r, Y in ((540, 185, 492, 60, .20, 9), (548, 190, 525, 60, .13, 9), (247, 225, 250, 60, .15, 9.5), (225, 200, 215, 60, .06, 9), (372, 215, 368, 80, .13, 10), (165, 220, 168, 60, .12, 10)):
        a, b = at(230, x0, y0, Y=Y), at(230, x1, y1, Y=Y)
        a = a + (a - b) * .6
        h.tube("trunk", [tuple(a), tuple((a + b) / 2 + (.08, 0, 0)), tuple(b)], r, bark)
    for k, g in enumerate(((.07, .14, .045), (.17, .25, .09), (.03, .06, .03))):
        V = []
        for x, y, s in ((170, 105, 1.0), (215, 100, .9), (270, 110, 1.), (320, 115, .9), (375, 125, 1.1), (370, 100, 1.), (430, 100, .9), (480, 95, .7), (580, 95, .8), (200, 150, .6), (310, 165, .6), (700, 90, 1.)):
            c = at(230, x, y, Y=10 + k * .8)
            for _ in range(170):
                q, d = c + rng.normal(size=3) * (s * .75, .6, s * .55), unit(rng.normal(size=3) * (1, .6, 1) - (0, 0, .5)) * rng.uniform(.14, .42)
                e = unit(np.cross(d, rng.normal(size=3))) * rng.uniform(.018, .05)
                V += [q, q + d * .5 + e, q + d, q + d * .5 - e]
        m = h.mat("leaf%d" % k, g, .6)
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*g, 1), .8
        h.mesh("leaves", V, np.arange(len(V)).reshape(-1, 4), m)
    # the far end on the left, seen only when the camera turns
    h.box("endcorner", (-17.3, WY - .05, 1.4, -16.9, WY + .40, 6.5), brown)
    h.box("endfascia", (-17.06, -16, 1.53, -17, WY, 2.26), wall)
    h.boxes("endbeams", [(-17.1, -16, 1.46, -16.96, WY, 1.535), (-17.1, -16, 2.255, -16.97, WY, 2.30)], brown)
    corrugated("endtin", (-17.2, -16), (-17.2, WY + 1.2), 2.3, 6.5, tin, .24)
    truss("trussE", (-16.95, -16), (-16.95, WY), 2.36, 2.72, 26, .016, brown)
    beams("endcols", [((-16.95, y, 1.46), (-16.95, y, 6)) for y in np.arange(WY - 4.05, -16, -4.05)], .05, brown)
    for y in np.arange(WY - 4.05, -16, -4.05):
        h.tube("pillar", [(-17, y, FLOOR), (-17, y, 1.5)], .14, white)
        h.tube("lampE", [(-16.9, y + 1.3, 2.2), (-16.9, y + 2.5, 2.2)], .03, lamp)
    h.box("outsideE", (-30, -30, -3, -29.9, 22, 14), h.mats["outside"])
    h.box("lowwallE", (-22.1, -20, FLOOR, -22, 7.5, FLOOR + .75), h.mats["lowwall"])
    h.boxes("fenceE", [(-22.1, y, FLOOR + .75, -22.05, y + .05, FLOOR + 1.9) for y in np.arange(-20, 7.5, .19)], h.mats["fence"])
    for k in range(3):
        V = []
        for y in np.arange(-15, 7, 1.7):
            for _ in range(130):
                q, d = np.array([-20.5 - k * .5, y + k * .5, .9]) + rng.normal(size=3) * (.6, .9, .6), unit(rng.normal(size=3) * (.6, 1, 1) - (0, 0, .5)) * rng.uniform(.14, .42)
                e = unit(np.cross(d, rng.normal(size=3))) * rng.uniform(.018, .05)
                V += [q, q + d * .5 + e, q + d, q + d * .5 - e]
        h.mesh("leavesE", V, np.arange(len(V)).reshape(-1, 4), h.mats["leaf%d" % k])
    h.tube("trunkE", [[(-20.5, y, FLOOR), (-20.4, y + .2, 3)] for y in (-12, -8.5, -6, -2.2, 1)], .14, bark)
    for x, y, m in ((-12.5, -2.4, blue), (-12.5, -4.6, h.mats["bagred"]), (-12.5, -6.8, blue), (-12.5, -9, black)):  # more bags
        h.tube("bagE", [(x, y, -.75), (x, y, .45)], .17, m)
        h.tube("chainE", [(x, y, .45), (x, y, 5.5)], .012, black)
    for y in (-1, -4, -7):
        h.boxes("benchE", [(-16.2, y, FLOOR + .41, -15.85, y + 2, FLOOR + .45)] + [(-16.2 + i * .31, y + j, FLOOR, -16.16 + i * .31, y + j + .04, FLOOR + .41) for i in (0, 1) for j in (.05, 1.9)], wood)

    # -------------------------------------------------------------- light
    w = bpy.data.worlds.new("w")
    sc.world, w.use_nodes = w, True
    b = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
    b.inputs[0].default_value, b.inputs[1].default_value = (.80, .90, 1, 1), .31

    def area(name, loc, to, size, power, rgb):
        li = bpy.data.lights.new(name, "AREA")
        li.shape, li.size, li.size_y, li.energy, li.color = "RECTANGLE", *size, power, rgb
        ob = bpy.data.objects.new(name, li)
        ob.location, ob.rotation_euler = loc, (Vector(to) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        h.col.objects.link(ob)
    area("top", (2.4, -2.2, 2.75), (2.0, -2.2, 0), (4, 5), 95, (1, .98, .95))
    area("yardlight", (-3.5, -1.5, 2.6), (1.5, -3, .8), (4, 2), 330, (.88, .95, 1))
    area("front", (4.2, -6.4, 2.5), (1.2, -2.5, 1.0), (3, 2), 38, (1, .97, .93))
    area("hall", (-7, -2, 4.8), (-7, -1, 0), (12, 8), 580, (.95, .98, 1))
    area("yard", (-5, 7, 4.5), (-5, 7, 0), (16, 6), 1000, (1, 1, .97))
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "Standard", "None", 0
    for look in ("Medium High Contrast", "High Contrast"):
        try:
            sc.view_settings.look = look
            break
        except TypeError:
            pass
    sc.eevee.use_raytracing = True
    for k, v in (("shadow_ray_count", 3), ("shadow_step_count", 8), ("fast_gi_ray_count", 4)):
        if hasattr(sc.eevee, k):
            setattr(sc.eevee, k, v)
    sc.eevee.ray_tracing_options.trace_max_roughness = .2
