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
    hair = head & ((r @ up > 0.085) | ((r @ up > 0.055) & (r @ fwd < 0.085)) | ((r @ fwd < 0.012) & (r @ up > -0.045)))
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


def jacket(Vs, F, lab, V0, K0, suit=None, off=0.025):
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
        s = np.minimum(s, np.where(suit[:, 2] > 0.5, np.clip(x - 0.15 * (h - 0.32) - 0.01, -0.2, 0.2), 0.2))
    i, j, w, f = clip_mesh(F, s)
    w = w[:, None]
    X = [V + off * vertex_normals(V, F) for V in Vs]
    return np.stack([(1 - w) * x[i] + w * x[j] for x in X]).astype(np.float32), f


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
