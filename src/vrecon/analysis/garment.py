"""Clothes for an estimated (unclothed) body, pure numpy: part labels, colours, an offset jacket and a hanging coat.

Bodies come from SAM 3D Body (fixed topology, 70 keypoints, MHR order). Everything is computed from the keypoints, so
it works for any person; what they wear is a small wardrobe dict chosen per person by whoever builds the scene:
  {"top": [r,g,b], "legs": [r,g,b], "shoes": .., "skin": .., "hair": .., "glasses": bool, "coat": null | length m}
"""
from __future__ import annotations

import numpy as np

KP = {"nose": 0, "leye": 1, "reye": 2, "lear": 3, "rear": 4, "lsho": 5, "rsho": 6, "lelb": 7, "relb": 8, "lhip": 9,
      "rhip": 10, "lkne": 11, "rkne": 12, "lank": 13, "rank": 14, "ltoe": 15, "rtoe": 18, "rwri": 41, "lwri": 62,
      "neck": 69, "rmid": 29, "lmid": 50}
BONES = {"head": ("nose", "neck"), "torso": ("neck", "pelvis"), "larm": ("lsho", "lelb"), "rarm": ("rsho", "relb"),
         "lfore": ("lelb", "lwri"), "rfore": ("relb", "rwri"), "lhand": ("lwri", "lmid"), "rhand": ("rwri", "rmid"),
         "lthigh": ("lhip", "lkne"), "rthigh": ("rhip", "rkne"), "lshin": ("lkne", "lank"), "rshin": ("rkne", "rank"),
         "lfoot": ("lank", "ltoe"), "rfoot": ("rank", "rtoe"), "hips": ("lhip", "rhip")}


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def pt(K, name):
    return (K[9] + K[10]) / 2 if name == "pelvis" else K[KP[name]]


def seg_dist(X, a, b):
    d = b - a
    t = np.clip((X - a) @ d / max(d @ d, 1e-9), 0, 1)
    return np.linalg.norm(X - a - t[:, None] * d, axis=1)


def part_labels(V, K):
    """Nearest bone per vertex (one frame; the topology is fixed, so labels hold for every frame)."""
    names = list(BONES)
    D = np.stack([seg_dist(V, pt(K, BONES[n][0]), pt(K, BONES[n][1])) - (0.06 if n in ("torso", "hips") else 0.0)
                  for n in names], 1)
    ears, up = (K[3] + K[4]) / 2, unit((K[3] + K[4]) / 2 - K[69])
    lab = np.array(names, object)[D.argmin(1)]
    low = (lab == "head") & ((V - K[69]) @ up < 0.04)
    lab[low] = "torso"
    lab[((V - K[69]) @ up > 0.35 * np.linalg.norm(ears - K[69])) & (np.linalg.norm(V - ears, axis=1) < 0.22)] = "head"
    return lab


def tidy(lab, F):
    """Every part in one piece: an island of "hand" on a shoulder would be skin there, and a hole in the jacket."""
    lab = np.array(lab).copy()
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    E = np.concatenate([E, E[:, ::-1]])
    for _ in range(4):
        piece = np.arange(len(lab))
        same = E[lab[E[:, 0]] == lab[E[:, 1]]]
        while True:  # smallest vertex number spreads over each piece
            new = piece.copy()
            np.minimum.at(new, same[:, 0], piece[same[:, 1]])
            new = new[new]
            if (new == piece).all():
                break
            piece = new
        size = np.bincount(piece, minlength=len(lab))
        biggest = {}
        for r in np.unique(piece):
            if size[r] > size[biggest.get(lab[r], r)] or lab[r] not in biggest:
                biggest[lab[r]] = r
        main = np.isin(piece, list(biggest.values()))
        if main.all():
            return lab
        old = lab.copy()
        for r in np.unique(piece[~main]):
            on = piece == r
            near = old[E[on[E[:, 0]] & ~on[E[:, 1]], 1]]
            if len(near):
                v, n = np.unique(near, return_counts=True)
                lab[on] = v[n.argmax()]
    return lab


def colours(V, K, lab, w):
    c = np.tile(np.array(w.get("top", [0.02, 0.02, 0.02]), float), (len(V), 1))
    legs = np.isin(lab, ["lthigh", "rthigh", "lshin", "rshin", "hips"])
    c[legs] = w.get("legs", [0.02, 0.02, 0.02])
    c[np.isin(lab, ["lfoot", "rfoot"])] = w.get("shoes", [0.01, 0.01, 0.01])
    if w.get("boots"):
        for kn, an in ((11, 13), (12, 14)):
            t = (V - K[kn]) @ (K[an] - K[kn]) / ((K[an] - K[kn]) @ (K[an] - K[kn]))
            c[np.isin(lab, ["lshin", "rshin"]) & (seg_dist(V, K[kn], K[an]) < 0.12) & (t > 0.45)] = w["boots"]
    if w.get("belt"):
        pel = pt(K, "pelvis")
        hh = (V - pel) @ unit(K[69] - pel)
        c[np.isin(lab, ["torso", "hips"]) & (np.abs(hh - 0.10) < 0.022)] = w["belt"]
    skin = np.isin(lab, ["head", "lhand", "rhand"])
    c[skin] = w.get("skin", [0.55, 0.33, 0.24])
    ears = (K[3] + K[4]) / 2
    fwd, up = unit(K[0] - ears), unit(ears - K[69])
    up = unit(up - (up @ fwd) * fwd)
    r = V - ears
    head = lab == "head"
    hair = (not w.get("bald")) & head & ((r @ up > 0.085) | ((r @ up > 0.055) & (r @ fwd < 0.085)) | ((r @ fwd < 0.012) & (r @ up > -0.045)))
    c[hair] = w.get("hair", [0.015, 0.01, 0.008])
    eyes, gap = (K[1] + K[2]) / 2, np.linalg.norm(K[1] - K[2])
    e, side = V - eyes, unit(K[1] - K[2])
    lips = head & (r @ fwd > 0.05) & ((e @ side / 0.025) ** 2 + ((e @ up + 1.07 * gap) / 0.009) ** 2 < 1)
    c[lips] = np.array(w.get("skin", [0.55, 0.33, 0.24])) * [0.78, 0.55, 0.55]
    if w.get("shirt"):
        c[(seg_dist(V, K[69], ears) < 0.085) & ((V - K[69]) @ up > 0.0) & ~head] = w.get("skin", [0.55, 0.33, 0.24])
    return c.astype(np.float32)


def suit_coords(V, K, lab):
    """Per vertex (distance from the chest's middle line, height 0 pelvis - 1 neck, on the front): the shader draws a
    suit's shirt and tie from these, sharper than vertex colours can."""
    pel, ears = pt(K, "pelvis"), (K[3] + K[4]) / 2
    tup, sd = unit(K[69] - pel), unit(K[5] - K[6])
    fr = np.cross(sd, tup)
    fr = fr if fr @ (K[0] - ears) > 0 else -fr
    q = V - pel
    h = q @ tup / np.linalg.norm(K[69] - pel)
    r = q - h[:, None] * ((K[5] + K[6]) / 2 - pel)
    return np.stack([np.abs(r @ sd), h, (np.isin(lab, ["torso", "head"]) & (r @ fr > 0)).astype(float)], 1).astype(np.float32)


def vertex_normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.zeros_like(V)
    for k in range(3):
        np.add.at(N, F[:, k], n)
    return unit(N)


def head_frame(K):
    """Between the ears; left, front and up of the head."""
    ears = (K[3] + K[4]) / 2
    fwd, up = unit(K[0] - ears), unit(ears - K[69])
    up = unit(up - (up @ fwd) * fwd)
    return ears, np.stack([np.cross(fwd, up) * np.sign(np.cross(fwd, up) @ (K[1] - K[2])), fwd, up])


def ride(X, v, Vs, head):
    """Points X fixed to the head of pose v, carried along by the head in every pose Vs."""
    ids = np.where(head)[0][::7]
    a = v[ids] - v[ids].mean(0)
    out = []
    for V in Vs:
        b = V[ids] - V[ids].mean(0)
        U, _, Vt = np.linalg.svd(a.T @ b)
        R = (U @ np.diag([1, 1, np.linalg.det(U @ Vt)]) @ Vt).T
        out.append((X - v[ids].mean(0)) @ R.T + V[ids].mean(0))
    return np.stack(out).astype(np.float32)


def hair(Vs, Ks, F, lab, style="back", length=0.06, n=1500, seed=0):
    """Hair as small ribbons over the skull. style "back": combed back; "down": from the crown, with a fringe.
    Returns (verts per frame, faces)."""
    i = label_pose(Ks)
    v, ears, A = Vs[i], *head_frame(Ks[i])
    r = (v - ears) @ A.T
    x, y, z = r.T
    head = lab == "head"
    scalp = head & ((z > 0.085) | ((z > 0.055) & (y < 0.07)) | ((y < 0.0) & (z > -0.045)))
    rng = np.random.default_rng(seed)
    area = np.zeros(len(v))
    np.add.at(area, F.ravel(), np.repeat(np.linalg.norm(np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]]), axis=1), 3))
    ids = np.where(scalp)[0]
    ids = rng.choice(ids, n, p=area[ids] / area[ids].sum())
    c = np.array([0, 0.005, 0.035])
    source = np.array([0.0, 0.22, 0.04]) if style == "back" else np.array([0.02, -0.045, 0.17])
    VV, FF = [], []
    for q in r[ids] + rng.normal(size=(n, 3)) * 0.003:
        o, rad = unit(q - c), np.linalg.norm(q - c)
        flow = q - source
        flow = unit(flow - (flow @ o) * o) + rng.normal(size=3) * 0.10 + [0, 0, 0.0 if style == "back" else -0.2]
        ln = length * (0.75 if style != "back" and q[1] > 0.035 else 1) * rng.uniform(0.65, 1.2)
        w, lift, base = rng.uniform(0.005, 0.010), rng.uniform(0.001, 0.005 if style == "back" else 0.008), len(VV)
        for s in range(5):
            o = unit(q - c)
            side = unit(np.cross(o, flow))
            m = c + o * (rad + 0.002 + lift * (0.3, 0.8, 1, 0.9, 0.5)[s])
            wd = w * (1, 1, 0.85, 0.55, 0.1)[s]
            VV += [m - side * wd, m + side * wd]
            flow = flow - (flow @ o) * o
            q = m + unit(flow) * ln / 4
        FF += [t for s in range(4) for t in ((base + 2 * s, base + 2 * s + 1, base + 2 * s + 3), (base + 2 * s, base + 2 * s + 3, base + 2 * s + 2))]
    return ride(np.array(VV) @ A + ears, v, Vs, head), np.array(FF)


def face(Vs, Ks, lab, w):
    """Eyes and brows as thin patches lying on the face, or sunglasses. Returns (verts per frame, faces, colours)."""
    i = label_pose(Ks)
    v, ears, A = Vs[i], *head_frame(Ks[i])
    r = (v - ears) @ A.T
    head = lab == "head"
    q = r[head & (r[:, 1] > 0.03)]
    le, re = (Ks[i][1] - ears) @ A.T, (Ks[i][2] - ears) @ A.T
    mid, half = (le + re) / 2, abs(le[0] - re[0]) / 2
    skin, dark = np.array(w.get("skin", [0.55, 0.33, 0.24])), np.array(w.get("hair", [0.015, 0.01, 0.008]))

    def depth(x, z):
        d = np.hypot(q[:, 0] - x, q[:, 2] - z)
        j = np.argsort(d)[:60]
        j = j[q[j, 1] > q[j, 1].max() - 0.02][:6]
        g = 1 / (d[j] + 1e-4)
        return (q[j, 1] * g).sum() / g.sum()

    V, F, C = [], [], []

    def patch(cx, cz, a, b, rgb, off, bend=0.0, lie=True, y0=0.0, power=2.0):
        """A rounded patch a x b around (cx, cz); bend lifts its ends."""
        k = len(V)
        for rr in (0.0, 0.5, 1.0):
            for t in np.linspace(0, 2 * np.pi, 20, endpoint=False) if rr else [0.0]:
                ct, st = np.cos(t), np.sin(t)
                x = cx + rr * a * np.sign(ct) * abs(ct) ** (2 / power)
                z = cz + rr * b * np.sign(st) * abs(st) ** (2 / power) + bend * ((x - cx) / a) ** 2
                V.append([x, (depth(x, z) if lie else y0 - 2.2 * x * x) + off, z])
                C.append(rgb)
        for t in range(20):
            u = (t + 1) % 20
            F.extend([(k, k + 1 + t, k + 1 + u), (k + 1 + t, k + 21 + t, k + 21 + u), (k + 1 + t, k + 21 + u, k + 1 + u)])

    for sx in (-1, 1):
        cx = mid[0] + sx * half
        patch(cx, mid[2] + 0.019, 0.017, 0.0028, 0.6 * dark + 0.1 * skin, 0.0012, bend=-0.003)
        if w.get("glasses"):
            continue
        patch(cx, mid[2], 0.0145, 0.0058, 0.25 * skin, 0.0008)
        patch(cx, mid[2] - 0.0006, 0.0125, 0.0042, np.array([0.45, 0.42, 0.40]), 0.0014)
        patch(cx, mid[2], 0.0048, 0.0044, np.array([0.02, 0.013, 0.009]), 0.0020)
    if w.get("lips"):
        nose = (Ks[i][0] - ears) @ A.T
        for dz, b, k in ((0.0020, 0.0036, 0.9), (-0.0036, 0.0044, 1.0)):
            patch(nose[0], nose[2] - 0.0285 + dz, 0.023, b, k * np.array(w["lips"]), 0.0010, power=1.5)
    if w.get("glasses"):
        black, y0 = np.array([0.004, 0.004, 0.004]), depth(mid[0], mid[2] + 0.004) + 0.009
        for sx in (-1, 1):
            patch(mid[0] + sx * (half + 0.001), mid[2] - 0.002, 0.026, 0.0165, black, 0.0, lie=False, y0=y0, power=2.8)
            k = len(V)  # temple, back to the ear
            x0 = mid[0] + sx * (half + 0.025)
            for x, y, z in ((x0, y0 - 2.2 * x0 * x0, mid[2] + 0.004), (sx * 0.079, 0.0, mid[2] + 0.004)):
                V.extend([[x, y, z - 0.0025], [x, y, z + 0.0025]])
                C.extend([black, black])
            F.extend([(k, k + 2, k + 3), (k, k + 3, k + 1)])
        patch(mid[0], mid[2] + 0.005, half - 0.018, 0.002, black, 0.0, lie=False, y0=y0)
    return ride(np.array(V) @ A + ears, v, Vs, head), np.array(F), np.array(C, np.float32)


def loosen(Vs, F, lab, off=0.018, rounds=14, shoes=True):
    """Cloth does not follow the body's every hollow: smooth the dressed part of the body and let it stand off a little.
    The edge to hands, head (and bare feet) stays where it is. Vs [T,N,3] -> same shape."""
    dressed = ~np.isin(lab, ["head", "lhand", "rhand"] + ([] if shoes else ["lfoot", "rfoot"]))
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    e = e[dressed[e].all(1)]
    n = np.bincount(e.ravel(), minlength=len(lab)).astype(float)
    soft = dressed.astype(float)  # fades out towards the bare parts
    for _ in range(6):
        s = np.zeros(len(lab))
        for a, b in (F[:, [0, 1]].T, F[:, [1, 2]].T, F[:, [2, 0]].T):
            np.add.at(s, a, soft[b])
        soft = np.where(dressed, np.minimum(soft, s / np.maximum(np.bincount(F.ravel(), minlength=len(lab)), 1)), 0)
    room = np.ones(len(lab))  # trousers hang wider than a shirt fits
    for part, k in (("thigh", 1.5), ("shin", 2.0), ("fore", 1.2), ("foot", 0.7)):
        room[np.isin(lab, ["l" + part, "r" + part])] = k
    out = []
    for V in Vs:
        X = V.copy()
        for _ in range(rounds):
            A = np.stack([np.bincount(e[:, 0], X[e[:, 1], k], len(lab)) + np.bincount(e[:, 1], X[e[:, 0], k], len(lab)) for k in range(3)], 1)
            X = np.where((n > 0)[:, None], A / np.maximum(n, 1)[:, None], X)
        X = X + (off * room)[:, None] * vertex_normals(X, F)
        out.append(V + soft[:, None] * (X - V))
    return np.stack(out)


def clip_mesh(F, s):
    """The part of a mesh where the per-vertex field s is above zero, cut along a clean line through the triangles.
    Returns (i, j, w, faces): new vertex = (1 - w) * V[i] + w * V[j], which holds for every pose of the body."""
    key, I, J, W, out = {}, [], [], [], []

    def vert(i, j):
        k = (i, j) if i <= j else (j, i)
        if k not in key:
            key[k] = len(I)
            I.append(k[0])
            J.append(k[1])
            W.append(0.0 if i == j else s[k[0]] / (s[k[0]] - s[k[1]]))
        return key[k]

    for f in F[(s[F] > 0).any(1)].tolist():
        poly = []
        for i, j in zip(f, f[1:] + f[:1]):
            if s[i] > 0:
                poly.append(vert(i, i))
            if (s[i] > 0) != (s[j] > 0):
                poly.append(vert(i, j))
        out += [(poly[0], poly[k], poly[k + 1]) for k in range(1, len(poly) - 1)]
    return np.array(I), np.array(J), np.array(W), np.array(out, int)


def jacket(Vs, F, lab, V0, K0, suit=None, off=0.013):
    """Torso, arms and hips as a second layer, pushed out along the normals, with clean hems. V0, K0: the pose the labels
    come from. suit: suit_coords of the body, to leave the shirt's V open at the front. Returns (verts per frame, faces)."""
    def along(a, b):
        a, b = K0[KP[a]], K0[KP[b]]
        return (V0 - a) @ (b - a) / ((b - a) @ (b - a))

    s = np.where(np.isin(lab, ["torso", "larm", "rarm", "hips"]), 0.2, -0.2)
    for sd in "lr":
        on = np.isin(lab, [sd + "fore", sd + "hand"])
        s[on] = np.clip(0.95 - along(sd + "elb", sd + "wri"), -0.2, 0.2)[on]
        on = lab == sd + "thigh"
        s[on] = np.clip(0.3 - along(sd + "hip", sd + "kne"), -0.2, 0.2)[on] if suit is not None else -0.2
    if suit is None:  # a coat's upper part ends above the belt; its lower part is the hanging cloth
        on, pel = np.isin(lab, ["torso", "hips"]), pt(K0, "pelvis")
        s[on] = np.clip(0.8 - (V0 - K0[69]) @ (pel - K0[69]) / ((pel - K0[69]) @ (pel - K0[69])), -0.2, 0.2)[on]
    if suit is not None:
        x, h = suit[:, 0], suit[:, 1]
        s = np.minimum(s, np.where(suit[:, 2] > 0.5, np.clip(x - 0.13 * (h - 0.38) - 0.006, -0.2, 0.2), 0.2))
    i, j, w, f = clip_mesh(F, s)
    w = w[:, None]
    X = [V + off * vertex_normals(V, F) for V in Vs]
    return np.stack([(1 - w) * x[i] + w * x[j] for x in X]).astype(np.float32), f


def envelope(V, at, down, front, rows, around, reach=0.6, keep=None, band=0.03):
    """How far the body reaches from an axis, [rows, around]: no hollow between the legs (cloth hangs over them)."""
    side = np.cross(front, down)
    q = V if keep is None else V[keep]
    q = q - at
    h, x, y = q @ down, q @ front, q @ side
    ang = np.linspace(0, 2 * np.pi, around, endpoint=False)
    D = np.cos(ang)[:, None] * x + np.sin(ang)[:, None] * y  # support function: the tight convex outline
    out = np.zeros((len(rows), around))
    for r, z in enumerate(rows):
        on = np.abs(h - z) < band
        if on.sum() > 8:
            s = np.minimum(D[:, on].max(1), reach)
            c = np.cos(ang[:, None] - ang[None])
            out[r] = np.where(c > 0.2, s[None] / np.maximum(c, 0.2), 9).min(1)  # back from the support function to the outline
    return out


def tube(at, down, front, rows, R):
    side, ang = np.cross(front, down), np.linspace(0, 2 * np.pi, R.shape[1], endpoint=False)
    return (at + np.asarray(rows)[:, None, None] * down + R[..., None] * (np.cos(ang)[:, None] * front + np.sin(ang)[:, None] * side)).reshape(-1, 3)


def tube_faces(rows, around):
    a = (np.arange(rows - 1)[:, None] * around + np.arange(around)).ravel()
    b = (np.arange(rows - 1)[:, None] * around + (np.arange(around) + 1) % around).ravel()
    return np.concatenate([np.stack([a, b + around, b], 1), np.stack([a, a + around, b + around], 1)])


def trunk_axes(K):
    """Pelvis, down the body, the person's front."""
    pel = pt(K, "pelvis")
    down, side = unit(pel - K[69]), K[9] - K[10]
    return pel, down, np.cross(down, unit(side - (side @ down) * down))


def coat_tail(Vs, Ks, lab, off=0.014, start=-0.15, length=0.13, around=40):
    """The part of a suit jacket that hangs below the waist, over both legs. Returns (verts per frame, faces)."""
    rows, keep = np.linspace(start, length, 8), np.isin(lab, ["torso", "hips", "lthigh", "rthigh"])
    out = []
    for V, K in zip(Vs, Ks):
        at, down, front = trunk_axes(K)
        R = envelope(V, at, down, front, rows, around, 0.45, keep)
        for r in range(1, len(rows)):
            R[r] = np.maximum(R[r], R[r - 1] - 0.004)
        out.append(R)
    R = np.stack(out)
    P = np.pad(R, ((2, 2), (0, 0), (0, 0)), mode="edge")
    R = (P[:-4] + 2 * P[1:-3] + 3 * P[2:-2] + 2 * P[3:-1] + P[4:]) / 9
    return np.stack([tube(*trunk_axes(K), rows, r + (off * np.minimum(0.1 + np.arange(8) / 4, 1.1))[:, None]) for K, r in zip(Ks, R)]).astype(np.float32), tube_faces(8, around)


def cover(S, Vs, lab, around=48, off=0.015, others=None):
    """Push a skirt (rings of `around` points) out of the body where it cuts into it; hands push it in, and so do other people
    (others: their points per sample)."""
    from vrecon.analysis.contact import lift, press
    feet = np.isin(lab, ["lshin", "rshin", "lfoot", "rfoot"])
    hands = np.isin(lab, ["lhand", "rhand", "lfore", "rfore"])
    out, keep = S.copy(), np.isin(lab, ["torso", "hips", "lthigh", "rthigh", "lshin", "rshin"])
    for t, V in enumerate(Vs):
        R = S[t].reshape(-1, around, 3)
        mid, B = R.mean(1), V[keep][::2]
        far = 0.17 + np.r_[0, np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))]  # cloth is only as long as it is: a raised leg comes out of it
        hard = np.zeros(R.shape[:2])
        for r in range(len(R)):
            down = unit(mid[min(r + 1, len(R) - 1)] - mid[max(r - 1, 0)])
            front = unit(R[r, 0] - mid[r] - ((R[r, 0] - mid[r]) @ down) * down)
            E = envelope(B, mid[r], down, front, [0.0], around, 0.7)[0] + off
            d = R[r] - mid[r]
            n = np.linalg.norm(d, axis=1)
            push = np.maximum(np.minimum(E, far[r]) - n, 0)  # a knee lifts the cloth beside it too
            hard[r] = np.minimum(E, far[r])
            push = np.max([np.roll(push, k) * np.cos(k * 0.17) ** 2 for k in range(-9, 10)], 0)
            E = np.where(push > 0, n + push, np.minimum(E, far[r]))
            tight = (0.0, 0.0, 0.4, 0.7, 0.9)[r] if r < 5 else 1.0  # closed at the waist
            out[t].reshape(-1, around, 3)[r] = mid[r] + d * ((tight * np.maximum(n, E) + (1 - tight) * E) / np.maximum(n, 1e-6))[:, None]
        R = press(out[t].reshape(-1, around, 3), hard, V[hands] if others is None else np.concatenate([V[hands], others[t]]))
        out[t] = lift(R, V[feet]).reshape(-1, 3)
    return out


def hair_cap(Vs, Ks, F, lab, style, V0, K0):
    """Hair as one closed-looking shell over the skull; style "short" (combed back) or "curls" (full, to the neck)."""
    ears, A = head_frame(K0)
    r = (V0 - ears) @ A.T
    x, y, z = r.T
    head = np.linalg.norm(r - [0, 0, 0.02], axis=1) < 0.19
    full = style == "curls"
    f = np.clip((y - 0.0) / 0.07, 0, 1)  # 0 over the ears, 1 at the forehead
    line = (1 - f) * (0.035 if not full else -0.03) + f * (0.112 if not full else 0.095)
    line = np.where(y < -0.02, -0.055 if not full else -0.10, line)
    s = np.where(head, np.clip(z - line, -0.2, 0.2), -0.2)
    i, j, w, faces = clip_mesh(F, s)
    w = w[:, None]
    q = (1 - w) * r[i] + w * r[j]
    edge = np.clip(((1 - w[:, 0]) * s[i] + w[:, 0] * s[j]) / 0.035, 0, 1) ** 0.5
    if full:
        bump = np.sin(q[:, 0] * 130) * np.sin(q[:, 1] * 120 + 1) * np.sin(q[:, 2] * 125 + 2)
        thick = 0.005 + edge * (0.016 + 0.010 * bump + 0.014 * np.clip(-q[:, 2] / 0.06 + 0.8, 0, 1))
    else:
        bump = np.sin(q[:, 0] * 260 + 8 * q[:, 1])
        thick = 0.003 + edge * (0.008 + 0.014 * np.clip(q[:, 2] / 0.1, 0, 1) * np.clip(0.5 + q[:, 1] / 0.1, 0, 1) + 0.0016 * bump)
    X = q + thick[:, None] * unit(q - [0, 0, 0.02])
    n = int(np.argmin([np.linalg.norm(K - K0) for K in Ks]))
    rest = Vs[n]
    e1, B = head_frame(Ks[n])
    return ride(X @ B + e1, rest, Vs, lab == "head"), faces


def pinned(Vs, Ns, dist, K0, Ks, e):
    """A small thing worn at one spot (where dist is least): "kind" disc (button, brooch), square (pocket square) or bow."""
    ids = np.argsort(dist)[:14]
    a, b = e["size"]
    kind = e.get("kind", "disc")
    if kind == "bow":
        flat = [[(0, .25), (1, 1), (1.1, 0), (1, -1), (0, -.25)], [(0, -.25), (-1, -1), (-1.1, 0), (-1, 1), (0, .25)], [(.05, 0), (.55, -2.6), (.25, -2.8), (-.1, 0)],
                [(.1, 0), (-.25, -2.9), (-.55, -2.7), (-.05, 0)], [(.22, .4), (.22, -.4), (-.22, -.4), (-.22, .4)]]
    elif kind == "square":
        flat = [[(-1, -1), (-.8, .5), (-.2, 1), (.1, .4), (.6, .9), (1, -.8)]]
    else:
        flat = [[(np.cos(t), np.sin(t)) for t in np.linspace(0, 2 * np.pi, 12, endpoint=False)]]
    P, F = [], []
    for n, poly in enumerate(flat):
        k, m = len(P), len(poly)
        P += [(a * u, b * v, z + 0.002 * n) for z in (0.0, 0.005) for u, v in poly]
        F += [f for i in range(1, m - 1) for f in ((k, k + i + 1, k + i), (k + m, k + m + i, k + m + i + 1))]
        F += [f for i in range(m) for f in ((k + i, k + (i + 1) % m, k + m + (i + 1) % m), (k + i, k + m + (i + 1) % m, k + m + i))]
    P, out = np.array(P), []
    for V, N, K in zip(Vs, Ns, Ks):
        n = unit(N[ids].mean(0))
        up = K[69] - pt(K, "pelvis")
        up = unit(up - (up @ n) * n)
        out.append(V[ids].mean(0) + (e.get("off", 0.008)) * n + P @ np.stack([np.cross(up, n), up, n]))
    return np.stack(out).astype(np.float32), np.array(F), np.array(e["rgb"], np.float32), np.zeros(len(P), np.float32)


def outfit(bare, Vs, F, lab, V0, K0, w, Ks):
    """Every garment and accessory as its own mesh over the bare body, so that each can be taken off or changed.
    bare, Vs: the body and its loosened shape [T,N,3]; V0, K0: the pose the labels come from; w: the wardrobe:
      top, sleeve (0 none .. 1 elbow .. 2 wrist), neck (how far down it is open, 0 .. 1) and neck_width (m), legs (null: bare), leg (0 .. 1 knee .. 2 ankle), shoes, belt, tie,
      extras [{"name", "kind", "at": [m to the person's left, height 0 pelvis .. 1 neck], "size": [m, m], "rgb"}]: things worn on the chest.
    Returns {name: (verts per frame, faces, colour, height per vertex)}."""
    def along(a, b):
        a, b = K0[KP[a]], K0[KP[b]]
        return (V0 - a) @ (b - a) / ((b - a) @ (b - a))

    q = suit_coords(V0, K0, lab)
    pel = pt(K0, "pelvis")
    x = (V0 - pel - q[:, 1:2] * ((K0[5] + K0[6]) / 2 - pel)) @ unit(K0[5] - K0[6])
    h, front = q[:, 1], q[:, 2] > 0.5
    lab = lab.copy()
    for sd in "lr":  # the side of the chest lies near the arm too
        on = lab == sd + "arm"
        lab[on & (seg_dist(V0, pt(K0, sd + "sho"), pt(K0, sd + "elb")) > 0.075) & (along(sd + "sho", sd + "elb") > 0.1)] = "torso"
    trunk = np.isin(lab, ["torso", "hips"])
    size = np.linalg.norm(K0[69] - pel)
    lim = lambda s: np.clip(s, -0.2, 0.2)
    arm, leg = np.full(len(lab), 9.0), np.full(len(lab), 9.0)
    for sd in "lr":
        for out, parts in ((arm, (("arm", "sho", "elb"), ("fore", "elb", "wri"), ("hand", "elb", "wri"))),
                           (leg, (("thigh", "hip", "kne"), ("shin", "kne", "ank"), ("foot", "kne", "ank")))):
            for k, (part, a, b) in enumerate(parts):
                on = lab == sd + part
                out[on] = (along(sd + a, sd + b) + min(k, 1))[on]
    N0 = [vertex_normals(V, F) for V in bare]
    cloth = [V + np.maximum(0, 0.009 - ((V - b) * n).sum(1))[:, None] * n for V, b, n in zip(Vs, bare, N0)]  # never inside the body
    waist = w.get("waist", 0.16)
    out = {"": np.stack(cloth)}

    def add(name, s, rgb, off, base=cloth):
        if rgb is None:
            return
        i, j, k, f = clip_mesh(F, s)
        if not len(f):
            return
        k = k[:, None]
        X = [V + off * n for V, n in zip(base, N0)]
        out[name] = (np.stack([(1 - k) * v[i] + k * v[j] for v in X]).astype(np.float32), f, np.array(rgb, np.float32),
                     (((1 - k[:, 0]) * h[i] + k[:, 0] * h[j]) * size).astype(np.float32))

    neck = np.where(front, np.maximum((1 - w.get("neck", 0.0)) - h, (np.abs(x) - w.get("neck_width", 0.0)) / size), 1.0)
    s = np.where(trunk, lim(np.minimum(h - waist + 0.06, np.minimum(1.06 - h, neck) if w.get("neck") else 1.06 - h)), -0.2)
    on = arm < 8
    s[on] = lim(w.get("sleeve", 1.95) - arm)[on]
    add("top", s, w.get("shirt") or w.get("top", [0.02] * 3), 0.0)
    s = np.where(trunk, lim(waist - h), -0.2)
    on = leg < 8
    s[on] = lim(w.get("leg", 1.93) - leg)[on]
    s = np.where(np.isin(lab, ["lfoot", "rfoot"]), -0.2, s)
    add("trousers", s, w.get("legs", [0.02] * 3),
        (0.003 + w.get("wide_legs", 0.0) * np.where(leg < 8, np.clip(leg * 1.5 - 0.2, 0, 1), 0))[:, None])
    if not w.get("barefoot"):
        s = np.where(np.isin(lab, ["lfoot", "rfoot"]), 0.2, -0.2)
        on = np.isin(lab, ["lshin", "rshin"])
        s[on] = lim(leg - (1.4 if w.get("boots") else 1.97))[on]
        if w.get("pumps"):  # open on the instep
            for a, t in ((13, 15), (14, 18)):
                d = K0[t] - K0[a]
                on = (lab == "lfoot" if a == 13 else lab == "rfoot")
                up = (V0 - K0[a]) @ np.array([0, 0, 1.0]) - ((V0 - K0[a]) @ d / (d @ d)) * d[2]
                s[on] = lim(8 * (0.005 - up) + np.where((V0 - K0[a]) @ d / (d @ d) > 0.75, 0.2, 0))[on]
        add("shoes", s, w.get("boots") or w.get("shoes", [0.01] * 3), 0.004)
    add("belt", np.where(trunk, lim(0.028 - np.abs(h - waist)), -0.2), w.get("belt"), 0.010)
    if w.get("shirt"):
        add("tie", np.where(trunk & front & (h > 0.3), lim(np.minimum(0.045 - 0.026 * h - np.abs(x), 1.0 - h)), -0.2), w.get("tie"), 0.008)
    if w.get("shirt") and w.get("jacket"):
        a = np.abs(x) - 0.13 * (h - 0.38) - 0.006  # beside the opening, widest at the chest
        wide = np.interp(h, [0.38, 0.78, 0.86, 1.05], [0.0, 0.062, 0.035, 0.03])
        add("lapels", np.where((trunk | (arm < 0.2)) & front & (h > 0.38), lim(np.minimum(np.minimum(a + 0.002, wide - a), (1.04 - h) * size)), -0.2),
            0.8 * np.array(w.get("coat_colour", [0.01] * 3)), 0.019)
    for e in w.get("extras", []):
        out[e["name"]] = pinned(cloth, N0, np.where(trunk & front, np.hypot(x - e["at"][0], (h - e["at"][1]) * size), 9), K0, Ks, e)
    return out


def label_pose(Ks):
    """The frame whose hands are farthest from head, body and each other: the safest one to label parts on."""
    return int(np.argmax([min(np.linalg.norm(K[a] - b) for a in (41, 62) for b in (K[0], pt(K, "pelvis"), K[69], K[11],
                                                                                   K[12])) for K in Ks]))


def skirt(Vs, Ks, length, around=56, rows=20, gap_deg=110, floor=0.02, top=0.40):
    """First guess of the hanging coat: a tube from `top` metres above the pelvis (the first row is what cloth_sim.py
    pins), open at the front. Returns (verts per frame [T, around * rows, 3], faces)."""
    ang = np.radians(np.linspace(gap_deg / 2, 360 - gap_deg / 2, around))
    out = []
    for V, K in zip(Vs, Ks):
        pel = pt(K, "pelvis")
        up = unit(K[69] - pel)
        side = unit(K[9] - K[10])
        side = unit(side - (side @ up) * up)
        fwd = np.cross(side, up)  # the person's front (left hip to the left)
        if fwd @ (K[15] + K[18] - K[13] - K[14]) < 0:
            fwd = -fwd
        radial = np.cos(ang)[:, None] * fwd + np.sin(ang)[:, None] * side
        P = [pel + top * up + np.cos(ang)[:, None] * fwd * 0.135 + np.sin(ang)[:, None] * side * 0.175]
        step = length / (rows - 1)
        down = np.array([0, 0, -1.0])
        d0 = unit(-0.8 * up + 0.2 * radial)
        for r in range(1, rows):
            s = min(1.0, max(0.0, (r * step - top) / 0.2))
            d = unit((1 - s) * d0 + s * (down + 0.28 * radial * np.array([1, 1, 0.2])))
            q = P[-1] + step * d
            for a, b, rad in (("lhip", "lkne", 0.13), ("rhip", "rkne", 0.13), ("lkne", "lank", 0.10), ("rkne", "rank", 0.10)):
                a_, b_ = pt(K, a), pt(K, b)
                ab = b_ - a_
                t = np.clip((q - a_) @ ab / max(ab @ ab, 1e-9), 0, 1)
                w = q - a_ - t[:, None] * ab
                dist = np.linalg.norm(w, axis=1, keepdims=True)
                q = np.where(dist < rad, a_ + t[:, None] * ab + unit(w) * rad, q)
            low = q[:, 2] < floor
            if low.any():  # the cloth that reaches the floor lies down outwards
                o = radial * [1, 1, 0]
                flat = P[-1] + step * unit(o + 1e-6)
                flat[:, 2] = floor + 0.004 * r
                q[low] = flat[low]
            P.append(q)
        G = np.stack(P)
        for _ in range(2):  # soft folds instead of steps
            G[1:, 1:-1] = 0.5 * G[1:, 1:-1] + 0.25 * (G[1:, :-2] + G[1:, 2:])
        out.append(G.reshape(-1, 3))
    i = np.arange((rows - 1) * around).reshape(rows - 1, around)[:, :-1].ravel()
    quad = np.stack([i, i + 1, i + around + 1, i + around], 1)
    return np.stack(out).astype(np.float32), np.concatenate([quad[:, [0, 1, 2]], quad[:, [0, 2, 3]]])
