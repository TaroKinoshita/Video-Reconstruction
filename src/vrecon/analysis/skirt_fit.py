"""Skirts, dresses and long coats, shaped by the film: where a person's outline is much wider than the legs inside it.

A closed tube from the waist down, in every sample as wide as the mask shows it; its depth is guessed from its width.
"""
from __future__ import annotations

import warnings

import numpy as np

LEG, ROWS, AROUND, WIDEST = 0.10, 22, 48, 1.1


def soft(x, s):
    """Along the first axis, gaps (nan) filled."""
    x = np.array(x, float)
    i = np.arange(len(x))
    for c in np.ndindex(x.shape[1:]):
        v = x[(slice(None),) + c]
        ok = np.isfinite(v)
        x[(slice(None),) + c] = np.interp(i, i[ok], v[ok]) if ok.any() else 0.0
    r = int(3 * s) + 1
    g = np.exp(-0.5 * (np.arange(-r, r + 1) / s) ** 2)
    p = np.pad(x, ((r, r),) + ((0, 0),) * (x.ndim - 1), mode="edge")
    return sum(w * p[k:k + len(x)] for k, w in enumerate(g / g.sum()))


def frame(K):
    """Waist, direction down the legs, the person's front, length to the ankles."""
    hips, feet = (K[9] + K[10]) / 2, (K[13] + K[14]) / 2
    up = K[69] - hips
    waist = hips + 0.2 * up / np.linalg.norm(up)
    down = feet - waist
    n = np.linalg.norm(down)
    down = down / n
    side = K[9] - K[10]
    side = side - (side @ down) * down
    side /= np.linalg.norm(side)
    return waist, down, np.cross(down, side), n


def fit(K, cams, masks, other, f, sure=None):
    """K [T,70,3], cams [T,4,4], masks [T,H,W] bool (this person), other (somebody else), f in pixels.
    Returns (vertices [T,N,3], faces), or None when the person wears nothing wide below the waist.
    sure: somebody looked, the person wears a skirt (True) or none (False)."""
    if sure is False:
        return None
    T, (H, W) = len(K), masks.shape[1:]
    ext, leg, full = np.full((T, ROWS, 2), np.nan), np.zeros((T, ROWS, 2)), np.full((T, ROWS), np.nan)
    base = []
    span = np.median([frame(k)[3] for k in K])
    for t in range(T):
        waist, down, front, n = frame(K[t])
        C = cams[t]
        eye = waist - C[:3, 3]
        wide = np.cross(down, eye)
        wide /= max(np.linalg.norm(wide), 1e-6)
        if wide @ C[:3, 0] < 0:
            wide = -wide
        deep = np.cross(wide, down)
        base.append((waist, down, front, wide, deep))
        l = np.linspace(-WIDEST, WIDEST, 221)
        for r in range(ROWS):
            at = waist + down * span * r / (ROWS - 1)
            for a, b in ((9, 11), (11, 13), (10, 12), (12, 14)):  # the legs at this height
                za, zb = (K[t][a] - waist) @ down, (K[t][b] - waist) @ down
                h = span * r / (ROWS - 1)
                if min(za, zb) - 0.02 <= h <= max(za, zb) + 0.02:
                    s = np.clip((h - za) / (zb - za if abs(zb - za) > 1e-6 else 1e-6), 0, 1)
                    o = ((1 - s) * K[t][a] + s * K[t][b] - waist) @ wide
                    leg[t, r] = np.maximum(leg[t, r], [-o + LEG, o + LEG])
            leg[t, r] = np.maximum(leg[t, r], LEG)
            q = (at + l[:, None] * wide - C[:3, 3]) @ C[:3, :3]
            if (q[:, 2] > -0.1).any():
                continue
            x, y = np.round(W / 2 - f * q[:, 0] / q[:, 2]).astype(int), np.round(H / 2 + f * q[:, 1] / q[:, 2]).astype(int)
            inn = (x >= 0) & (x < W) & (y >= 0) & (y < H)
            if not inn[110]:
                continue
            m = np.zeros(221, bool)
            o = np.ones(221, bool)
            m[inn], o[inn] = masks[t][y[inn], x[inn]], other[t][y[inn], x[inn]]
            full[t, r] = m[np.abs(l) < max(leg[t, r].max() - LEG, 0.05)].mean()
            for side, step in ((0, -1), (1, 1)):
                i, gap = 110, 0
                far = 110
                while 0 < i < 220 and gap < 6:
                    i += step
                    gap = 0 if m[i] else gap + 1
                    far = i if m[i] else far
                beyond = o[min(max(far + step * 3, 0), 220)]
                if not beyond and m[105:116].any():  # ends in front of the background, not behind somebody
                    ext[t, r, side] = abs(l[far])
    known = np.isfinite(ext).all(2) & np.isfinite(full)
    if (known.any(1)).sum() < 3:
        return None
    more = np.where(known, (ext - leg).sum(2), np.nan)  # both sides together
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        wide_, solid, n_ = np.nanmedian(more, 0), np.nanmedian(full, 0), known.sum(0)
    yes = (wide_ > (0.05 if sure else 0.12)) & (solid > 0.85) & (n_ >= 3)
    lo, hi = int(0.28 * ROWS), int(0.5 * ROWS)
    if yes[lo:hi].mean() < 0.7 and not sure:  # thighs
        return None
    hem = lo
    while hem + 1 < ROWS and (yes[hem + 1] or hem + 2 < ROWS and yes[hem + 2]):
        hem += 1
    ext = np.where(known[..., None], np.maximum(ext, leg + 0.015), np.nan)[:, :hem + 1]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        usual = np.nanmedian(ext, 0)
    usual = np.where(np.isfinite(usual), usual, np.nanmax(usual, 0))
    ext = np.where(np.isfinite(ext).any(0), ext, usual)  # a height never seen well
    top = np.linspace(0, 1, 4)[:, None] if hem >= 4 else None
    if top is not None:  # arms hang beside the waist: it is as narrow as a waist there
        ext[:, :4] = np.minimum(ext[:, :4], 0.155 + 0.1 * top)
    ext = np.clip(soft(ext, 1.0), 0.1, WIDEST)
    ext = np.maximum(ext, leg[:, :hem + 1] * np.linspace(0.6, 1, hem + 1)[None, :, None])
    ext = soft(ext.transpose(1, 0, 2), 1.0).transpose(1, 0, 2)
    ext = np.maximum.accumulate(ext, axis=1)  # cloth falls outwards or straight, never in again
    ang = np.linspace(0, 2 * np.pi, AROUND, endpoint=False)
    fold = 1 + 0.05 * np.sin(12 * ang) * np.linspace(0, 1, hem + 1)[:, None]
    out = []
    for t, (waist, down, front, wide, deep) in enumerate(base):
        side = np.cross(front, down)
        rad = np.cos(ang)[:, None] * front + np.sin(ang)[:, None] * side
        u, v = rad @ wide, rad @ deep
        half, mid = ext[t].mean(1), (ext[t, :, 1] - ext[t, :, 0]) / 2
        deepest = np.maximum(0.7 * half, 0.12)
        ring = waist + down * (span * np.arange(hem + 1) / (ROWS - 1))[:, None]
        knee = np.array([abs((K[t][k] - waist) @ deep) for k in (11, 12)]).max() + LEG  # a lifted knee stays inside
        deepest = np.maximum(deepest, np.where(np.arange(hem + 1) > 2, np.minimum(knee, 0.6), 0))
        P = ring[:, None] + (mid[:, None] + half[:, None] * fold * u)[..., None] * wide + (deepest[:, None] * fold * v)[..., None] * deep
        out.append(P.reshape(-1, 3))
    a = (np.arange(hem)[:, None] * AROUND + np.arange(AROUND)).ravel()
    b = (np.arange(hem)[:, None] * AROUND + (np.arange(AROUND) + 1) % AROUND).ravel()
    F = np.concatenate([np.stack([a, b + AROUND, b], 1), np.stack([a, a + AROUND, b + AROUND], 1)])
    return np.stack(out).astype(np.float32), F.astype(np.int32)
