"""Find twitches, wobbles, pops and camera jolts in the tracks of a finished scene (see scripts/stage_watch.py)."""
from __future__ import annotations

import numpy as np


def project(X, cam, lens, size, width=1280):
    """World points [T,...,3] through each frame's camera: pixels [T,...,2] and distance in front."""
    R, o = cam[:, :3, :3], cam[:, :3, 3]
    ex = (slice(None),) + (None,) * (X.ndim - 2)
    q = np.einsum("t...j,tjk->t...k", X - o[ex], R)
    z = np.maximum(-q[..., 2], 0.05)
    uv = np.stack([q[..., 0], -q[..., 1]], -1) / z[..., None] * (lens * width)[ex + (None,)]
    return uv + [width / 2, width * size[1] / size[0] / 2], -q[..., 2]


def off_line(X):
    """Distance of every frame from the middle of its neighbours [T,...]; nan at the ends."""
    d = np.full(X.shape[:-1], np.nan)
    d[1:-1] = np.linalg.norm(X[1:-1] - (X[:-2] + X[2:]) / 2, axis=-1)
    return d


def spikes(d, floor, times=4.0, reach=6):
    """Frames where d is over the floor and far over what is usual around them."""
    out = []
    for t in np.flatnonzero(np.nan_to_num(d) > floor):
        around = np.r_[d[max(0, t - reach):max(0, t - 1)], d[t + 2:t + reach + 1]]
        around = around[np.isfinite(around)]
        if len(around) >= 3 and d[t] > times * np.median(around):
            out.append(int(t))
    return out


def watch(D, twitch=2.5, wobble=1.5, jolt=1.5, pop=12.0) -> list[dict]:
    P, vis, cam, lens, cut, size = (D[k] for k in ("P", "vis", "cam", "lens", "cut", "size"))
    names = [str(n) for n in D["names"]]
    h = 1280 * size[1] / size[0]
    rows = []

    def row(kind, c, t, px, what):
        rows.append({"kind": kind, "cut": int(c), "frames": t, "px": float(px), "what": what})

    for c in np.unique(cut):
        at = np.flatnonzero(cut == c)
        if len(at) < 5:
            continue
        C, L, X, V = cam[at], lens[at], P[at].astype(float), vis[at]
        uv, z = project(X, C, L, size)
        near = z > 0.1
        inside = near & (uv[..., 0] > 0) & (uv[..., 0] < 1280) & (uv[..., 1] > 0) & (uv[..., 1] < h)
        # the camera: how far points 6 m ahead would move in the picture, compared with their neighbours' line
        grid = np.array([[x, y, -6.0] for x in (-2, 0, 2) for y in (-1, 1)])
        d = np.zeros(len(at))
        for t in range(1, len(at) - 1):
            W = grid @ C[t, :3, :3].T + C[t, :3, 3]
            q = [project(W[None], C[s:s + 1], L[s:s + 1], size)[0][0] for s in (t - 1, t, t + 1)]
            d[t] = np.linalg.norm(q[0] + q[2] - 2 * q[1], axis=1).mean() / 2
        s = spikes(d, jolt, 3.0)
        if s:
            row("camera", c, s, d[s].max(), "camera")
        for i, n in enumerate(names):
            ok = V[:, i] & (inside[:, i].mean(1) > 0.2)
            if not ok.any():
                continue
            for t in range(1, len(at)) if not D["sudden"][i] else ():  # flashes are meant to
                if V[t, i] != V[t - 1, i]:
                    a = t if V[t, i] else t - 1
                    if ok[a]:
                        e = uv[a, i][inside[a, i]]
                        big = np.ptp(e, 0).max()
                        free = float(D["free"][at[t], i]) if V[t, i] else 1.0
                        if big > pop and free > 0.15:
                            row("pop", c, [t], big * free, n + (" appears" if V[t, i] else " goes"))
            px = (1280 * L / np.maximum(np.median(np.where(near[:, i], z[:, i], np.nan), 1), 0.3))  # pixels per metre
            m = np.nanpercentile(off_line(np.where(ok[:, None, None], X[:, i], np.nan)), 80, axis=1) * px if ok.sum() > 4 else np.zeros(len(at))
            s = spikes(m, twitch)
            if s:
                row("twitch", c, s, m[s].max(), n)
        # worn things: held in the frame of the nearest body points
        body = [i for i, n in enumerate(names) if n.endswith("_body") and (V[:, i]).sum() > 4]
        for i, n in enumerate(names):
            if i in body or not body or V[:, i].sum() < 6:
                continue
            on = np.flatnonzero(V[:, i] & (inside[:, i].mean(1) > 0.2))
            on = on[np.isfinite(X[on][:, i]).all((1, 2))]
            if len(on) < 6 or np.ptp(X[on[0], i], 0).max() > 0.6:
                continue
            o = X[on, i].mean(1)
            gap = [np.linalg.norm(X[on, b] - o[:, None], axis=2).min(1) for b in body if V[on, b].all()]
            gap = min(gap, key=np.median) if gap else np.zeros(1)
            if np.percentile(gap, 10) < 0.35 and gap.max() > np.percentile(gap, 10) + 0.4:  # worn, and then far from the wearer
                k = int(gap.argmax())
                row("loose", c, [int(on[k])], gap[k] * 1280 * L[on[k]] / max(np.median(z[on[k], i]), 0.3), n)
            best = None
            for b in body:
                if not V[on, b].all():
                    continue
                r = np.linalg.norm(X[on, b] - o[:, None], axis=2)
                j = np.argsort(r.max(0))[:3]
                if best is None or r[:, j].mean() < best[0]:
                    best = (r[:, j].mean(), b, j)
            if best is None or best[0] > 0.45:
                continue
            rel = o - X[on][:, best[1]][:, best[2]].mean(1)
            px = 1280 * L[on] / np.maximum(np.median(z[on, i], 1), 0.3)
            w = off_line(rel) * px
            shake = float(np.nanpercentile(w, 90))
            if shake > wobble:
                row("wobble", c, [int(on[int(np.nanargmax(w))])], shake, f"{n} on {names[best[1]]}")
    return rows
