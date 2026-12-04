"""Bodies and clothes do not go through each other.

Measured arms are right in the picture but not in depth, so hands sink into the body. `part` takes the arms out again: hand and elbow move
(along the line of sight where that helps, so the picture stays), the bones keep their length. `press` lets loose cloth give way to hands.
Pure numpy; labels and keypoints as in garment.py.
"""
from __future__ import annotations

import numpy as np

from vrecon.analysis.garment import KP, unit, vertex_normals
from vrecon.analysis.tailor import turn

HANDS = {"l": slice(42, 63), "r": slice(21, 42)}  # keypoints


def depth(P, Q, N, thick):
    """How deep the points P are in the surface (points Q, normals N, thickness of what is worn there), and the way out."""
    d2 = (P**2).sum(1)[:, None] + (Q**2).sum(1)[None] - 2 * P @ Q.T
    j = np.argmin(d2, 1)
    v = P - Q[j]
    out = (v * N[j]).sum(1)
    far = np.sqrt(np.maximum(d2[np.arange(len(P)), j], 0))
    return thick[j] - np.where(out < 0, -far, far), np.where((far > 0.004)[:, None], unit(v) * np.sign(out)[:, None], N[j])


def thickness(V, F, garments, reach=0.07):
    """Metres of clothes on every point of the body (on the pose they were made on)."""
    N, t = vertex_normals(V, F), np.zeros(len(V))
    for P in garments:
        for a in range(0, len(V), 2000):
            v, n = V[a:a + 2000], N[a:a + 2000]
            d2 = (v**2).sum(1)[:, None] + (P**2).sum(1)[None] - 2 * v @ P.T
            j = np.argmin(d2, 1)
            o = ((P[j] - v) * n).sum(1)
            ok = d2[np.arange(len(v)), j] < reach**2
            t[a:a + 2000] = np.maximum(t[a:a + 2000], np.where(ok, np.clip(o, 0, 0.05), 0))
    return t


def weights(F, lab, n, rounds=10):
    """How much every point goes with upper arm, forearm and hand, soft at the joints."""
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    c = np.maximum(np.bincount(E.ravel(), minlength=n), 1)
    out = {}
    for s in "lr":
        for p in ("arm", "fore", "hand"):
            w = (lab == s + p).astype(float)
            for _ in range(rounds if p != "hand" else 5):
                w = 0.5 * w + 0.5 * (np.bincount(E[:, 0], w[E[:, 1]], n) + np.bincount(E[:, 1], w[E[:, 0]], n)) / c
            out[s + p] = w
    return out


def bend(S, E, W, e, w):
    """New elbow and wrist near the wished places e, w with the bones' own lengths."""
    a, b = np.linalg.norm(E - S), np.linalg.norm(W - E)
    L = np.linalg.norm(w - S)
    D = (w - S) / max(L, 1e-6)
    L = np.clip(L, abs(a - b) + 0.02, 0.998 * (a + b))
    x = (a * a - b * b + L * L) / (2 * L)
    side = e - S - ((e - S) @ D) * D
    return S + x * D + np.sqrt(max(a * a - x * x, 0)) * unit(side), S + L * D


def natural(K, s):
    """Where an elbow points when nothing else says so: back, outwards and down."""
    up = unit(K[KP["neck"]] - (K[KP["lhip"]] + K[KP["rhip"]]) / 2)
    side = unit(K[KP["lsho"]] - K[KP["rsho"]]) * (1 if s == "l" else -1)
    back = np.cross(unit(K[KP["lsho"]] - K[KP["rsho"]]), up)
    nose = K[KP["nose"]] - K[KP["neck"]]
    back = -back if back @ nose > 0 else back
    return unit(back + 0.8 * side - 0.5 * up)


def between(a, b, c, d, n=9):
    """Nearest points of the lines a-b and c-d: the way from the second to the first, shares along both."""
    s = np.linspace(0, 1, n)
    P, Q = a + s[:, None] * (b - a), c + s[:, None] * (d - c)
    D = P[:, None] - Q[None]
    i, j = np.unravel_index(np.argmin((D**2).sum(2)), (n, n))
    return D[i, j], s[i]


def arms(K, s, first, ray, thick):
    """How far this arm has to go to be clear of the other one: pushes [(metres, along the arm 0 elbow to 1 hand)].
    first: +1 when this arm is the one nearer to the camera."""
    o, out = "r" if s == "l" else "l", []
    bones = lambda q: ((K[KP[q + "elb"]], K[KP[q + "wri"]], 0.034 + 0.5 * thick, 0.0, 0.7), (K[KP[q + "wri"]], K[KP[q + "mid"]], 0.024, 0.7, 0.3))
    for a, b, r, t0, t1 in bones(s):
        for c, d, q, _, _ in bones(o):
            u, at = between(a, b, c, d)
            m = u @ ray * first
            if np.linalg.norm(u) < r + q and m < 0.7 * (r + q):
                side = u - (u @ ray) * ray
                out.append((first * (np.sqrt(max((r + q) ** 2 - side @ side, 0)) - m) * ray, t0 + t1 * at))
    return out


def moved(V, K, w, s, e1, w1):
    """The person with this arm's elbow and wrist there. The hand keeps its direction."""
    S, E, W = (K[KP[s + q]] for q in ("sho", "elb", "wri"))
    R1, R2 = turn(E - S, e1 - S), turn(W - E, w1 - e1)
    on = np.flatnonzero(w[s + "arm"] + w[s + "fore"] + w[s + "hand"] > 1e-4)
    v = V[on]
    k = np.stack([w[s + q][on] for q in ("arm", "fore", "hand")], 1)
    step = np.stack([(v - S) @ R1.T + S - v, (v - E) @ R2.T + e1 - v, np.broadcast_to(w1 - W, v.shape)], 1)
    V, K = V.copy(), K.copy()
    V[on] += (k[..., None] * step).sum(1)
    K[KP[s + "elb"]] = e1
    K[HANDS[s]] += w1 - W
    return V, K


def around(o, n=2):
    """What the samples before and after say (without the sample itself): the middle one of them, per axis."""
    p = np.pad(o, ((n, n), (0, 0)), mode="edge")
    return np.median([p[k:k + len(o)] for k in range(2 * n + 1) if k != n], 0)


def through(V, F, lab, thick, s):
    """How deep the hand is in the own body half way between one sample and the next."""
    body = np.flatnonzero(~np.isin(lab, ["lfoot", "rfoot"] + [a + b for a in "lr" for b in ("arm", "fore", "hand")]))[::3]
    hand = np.flatnonzero(lab == s + "hand")[::6]
    M = (V[:-1] + V[1:]) / 2
    deep, way = np.zeros(len(M)), np.zeros((len(M), 3))
    for t, v in enumerate(M):
        d, w = depth(v[hand], v[body], vertex_normals(v, F)[body], thick[body])
        deep[t], way[t] = d.max(), w[np.argmax(d)]
    return deep, way


def part(people, F, lab, rounds=14, slack=0.003):
    """people: [(V [T,n,3], K [T,70,3], eye [T,3], times, thickness [n])], all in one place. Returns the same with arms out of everything,
    and for every person how deep (metres) hands and forearms were before and are now, per sample."""
    n = len(lab)
    W = weights(F, lab, n)
    rep = []
    P0 = [(np.asarray(V, float), np.asarray(K, float), e, np.asarray(ts), th) for V, K, e, ts, th in people]
    state = [(p[0].copy(), p[1].copy()) for p in P0]
    solid = np.flatnonzero(~np.isin(lab, ["lfoot", "rfoot"]))[::3]
    arm = {s: np.flatnonzero(np.isin(lab, [s + "fore", s + "hand"])) for s in "lr"}
    own = {s: np.isin(lab[solid], [s + "arm", s + "fore", s + "hand"]) for s in "lr"}
    others = {s: np.isin(lab[solid], [o + p for o in "lr" if o != s for p in ("arm", "fore", "hand")]) for s in "lr"}
    for i, (V0, K0, eye, ts, th) in enumerate(P0):
        T = len(V0)
        off = {s: np.zeros((2, T, 3)) for s in "lr"}  # wish for elbow, wrist
        log = np.zeros((2, T))
        ray = unit(eye - (K0[:, 9] + K0[:, 10]) / 2)
        cross = np.array([(between(K0[t][KP["lelb"]], K0[t][KP["lmid"]], K0[t][KP["relb"]], K0[t][KP["rmid"]])[0]) @ ray[t] for t in range(T)])
        cross = np.convolve(np.pad(cross, 3, mode="edge"), np.ones(7) / 7, "valid")  # which arm is in front does not change from sample to sample
        first = np.where(cross >= 0, 1.0, -1.0)
        sleeve = float(np.median(th[np.isin(lab, ["lfore", "rfore"])]))
        todo, worst = np.ones(T, bool), np.zeros(T)
        g = np.exp(-0.5 * (np.arange(-4, 5) / 1.5) ** 2)

        def place(t):
            v, k = V0[t], K0[t]
            for s in "lr":
                e, w = off[s][:, t]
                if np.abs(off[s][:, t]).sum() > 1e-4:
                    S, E, Wr = (K0[t][KP[s + q]] for q in ("sho", "elb", "wri"))
                    v, k = moved(v, k, W, s, *bend(S, E, Wr, E + e * min(1, 0.10 / max(np.linalg.norm(e), 1e-9)) + 0.06 * natural(K0[t], s), Wr + w))
            state[i][0][t], state[i][1][t] = v, k

        way_out, kept = {}, {}  # samples whose hand came out on the wrong side, and how they were
        it, end = -1, rounds
        while it < end:
            it += 1
            V, K = state[i]
            push = {s: np.zeros((2, T, 3)) for s in "lr"}
            for t in np.flatnonzero(todo):
                worst[t] = 0
                N = vertex_normals(V[t], F)[solid]
                Q, H = V[t][solid], th[solid]
                near = []
                for j, (_, _, _, tj, hj) in enumerate(P0):
                    if j != i:
                        u = int(np.argmin(np.abs(tj - ts[t])))
                        q = state[j][0][u]
                        if abs(tj[u] - ts[t]) < 4 and np.linalg.norm(q.mean(0) - V[t].mean(0)) < 1.6:
                            near.append((q[solid], vertex_normals(q, F)[solid], hj[solid]))
                for s in "lr":
                    S, E, Wr = (K[t][KP[s + q]] for q in ("sho", "elb", "wri"))
                    ids = arm[s][::9]
                    p = V[t][ids]
                    along = np.clip((p - E) @ (Wr - E) / ((Wr - E) @ (Wr - E)), 0, 1)
                    p_, ids_, al = p[along > 0.2], ids[along > 0.2], along[along > 0.2]
                    use = ~own[s] & (np.linalg.norm(Q - S, axis=1) > 0.15)
                    body = use & ~others[s]
                    got = [(depth(p_, Q[body], N[body], H[body]), 1.0)]
                    for v, a in arms(K[t], s, first[t] * (1 if s == "l" else -1), ray[t], sleeve):
                        worst[t] = max(worst[t], np.linalg.norm(v))
                        push[s][1, t] += 0.5 * v * (0.4 + 0.6 * a)
                        push[s][0, t] += 0.3 * v * (1 - a)
                    got += [(depth(p_, *q), 0.6) for q in near]
                    for (d, way), share in got:
                        d = d + 0.5 * th[ids_] + slack
                        k = int(np.argmax(d))
                        if d[k] <= 0.0005:
                            continue
                        worst[t] = max(worst[t], d[k] - slack)
                        w = way[k]
                        lead = way_out.get((s, t))
                        if lead is not None and w @ lead < 0.2:  # out on the side where the hand is just before and after
                            w = lead
                        to = unit(eye[t] - p_[k])
                        c = to @ w
                        v = d[k] * w
                        if c > 0.4:  # out towards the camera: the picture does not change
                            v = 0.3 * v + 0.7 * d[k] / c * to
                        v = share * min(1.0, 0.12 / max(np.linalg.norm(v), 1e-9)) * v
                        a = al[k]
                        push[s][1, t] += v * (0.4 + 0.6 * a)
                        push[s][0, t] += v * (1 - 0.7 * a)
            if it == 0:
                log[0] = worst
            log[1] = worst
            todo[:] = False
            if it == end or worst.max() <= 0:
                if kept or it == 0:
                    break
                for s in "lr":
                    gap = through(V, F, lab, th, s)[0]
                    odd = np.linalg.norm(off[s][1] - around(off[s][1]), axis=1)
                    for t in np.flatnonzero(gap > 0.03):
                        u = t if odd[t] >= odd[t + 1] else t + 1
                        lead = around(off[s][1])[u]
                        if odd[u] > 0.03 and np.linalg.norm(lead) > 0.01:
                            way_out[s, u] = unit(lead)
                            kept[s, u] = (gap[max(u - 1, 0):u + 1].max(), worst[u], off[s][:, u].copy())
                if not kept:
                    break
                for s, u in kept:
                    off[s][:, u] = [around(o)[u] for o in off[s]]
                    todo[u] = True
                end = it + 12
                for u in np.flatnonzero(todo):
                    place(u)
                continue
            for s in "lr":
                o = off[s] + push[s]
                if it < rounds - 4:  # an arm does not jump from one sample to the next
                    pad = np.pad(o, ((0, 0), (4, 4), (0, 0)), mode="edge")
                    sm = sum(x * pad[:, q:q + T] for q, x in enumerate(g / g.sum()))
                    big = np.linalg.norm(sm, axis=2, keepdims=True) > np.linalg.norm(o, axis=2, keepdims=True)
                    o = np.where(big, sm, 0.75 * o + 0.25 * sm)
                todo |= np.abs(o - off[s]).max((0, 2)) > 1e-4
                off[s] = o
            for t in np.flatnonzero(todo):
                place(t)
        for (s, u), (gap, deep, o) in kept.items():  # only where it is better than before
            now = through(state[i][0][max(u - 1, 0):u + 2], F, lab, th, s)[0].max()
            if now > 0.7 * gap or worst[u] > max(deep, 0.01):
                off[s][:, u] = o
                place(u)
                log[1, u] = deep
        for s in "lr":  # a quick hand goes round the body, not through it on the way
            for _ in range(5):
                gap, way = through(state[i][0], F, lab, th, s)
                bad = np.flatnonzero(gap > 0.01)
                for t in bad:
                    off[s][:, t:t + 2] += np.array([0.3, 0.8])[:, None, None] * min(gap[t], 0.05) * way[t]
                for t in {int(x) for t in bad for x in (t, t + 1)}:
                    place(t)
        rep.append(log)
    return state, rep


def lift(R, legs, gap=0.02):
    """The hem of a skirt rises where a raised leg or foot (points) would come out through the side of it."""
    rows, n = R.shape[:2]
    mid = R.mean(1)
    down = unit(mid[-1] - mid[0])
    H = (R - mid[0]) @ down
    h, x = (legs - mid[0]) @ down, legs - mid[0]
    d = R - mid[0] - H[..., None] * down
    r = np.linalg.norm(d, axis=2)
    x = x - h[:, None] * down
    q, a = np.linalg.norm(x, axis=1), np.argmax(unit(x) @ unit(d[-1]).T, axis=1)
    hem = H[-1].copy()
    for k in range(n):
        on = a == k
        if on.any():
            out = h[on][(q[on] > np.interp(h[on], H[:, k], r[:, k]) - 0.005) & (h[on] < H[-1, k]) & (h[on] > 0.15)]
            if len(out):
                hem[k] = max(out.min() - gap, 0.35 * H[-1, k])
    up = H[-1] - hem
    up = np.max([np.roll(up, k) * np.cos(k * np.pi / 22) ** 2 for k in range(-10, 11)], 0)
    s = 1 - up / np.maximum(H[-1], 1e-6)
    s = 1 + (s - 1) * np.clip(np.arange(rows) / (0.4 * rows), 0, 1)[:, None]  # the waist stays
    return R + (H * (s - 1))[..., None] * down


def press(R, hard, hands, gap=0.012):
    """Cloth rings R [rows, around, 3] give way to hands (points): pushed in where a hand is inside them, never into the body
    (hard: least distance from each ring's middle)."""
    rows, n = R.shape[:2]
    mid = R.mean(1)
    d = R - mid[:, None]
    r = np.linalg.norm(d, axis=2)
    down = unit(np.gradient(mid, axis=0))
    least = np.full((rows, n), np.inf)
    for k in range(rows):
        x = hands - mid[k]
        h = x @ down[k]
        band = 0.6 * max(np.linalg.norm(mid[min(k + 1, rows - 1)] - mid[max(k - 1, 0)]) / 2, 0.02) + 0.015
        x = x[np.abs(h) < band]
        if not len(x):
            continue
        x = x - (x @ down[k])[:, None] * down[k]
        q = np.linalg.norm(x, axis=1)
        a = np.argmax(unit(x) @ unit(d[k]).T, axis=1)
        np.minimum.at(least[k], a, q - gap)
    if not np.isfinite(least).any():
        return R
    f = np.clip(np.minimum(least, r) / np.maximum(r, 1e-6), 0, 1)  # share of the radius that is left
    f = np.min([np.roll(f, k, 1) for k in (-2, -1, 0, 1, 2)], 0)
    p = np.pad(f, ((1, 1), (0, 0)), mode="edge")
    f = np.minimum(np.minimum(p[:-2], p[1:-1]), p[2:])
    for _ in range(3):  # soft edge of the dent
        p = np.pad(f, ((1, 1), (0, 0)), mode="edge")
        s = (2 * f + p[:-2] + p[2:] + np.roll(f, 1, 1) + np.roll(f, -1, 1)) / 6
        f = np.where(np.isfinite(least), np.minimum(f, s), s)
    return mid[:, None] + d * np.maximum(f, np.minimum(hard / np.maximum(r, 1e-6), 1))[..., None]
