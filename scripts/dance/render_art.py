"""Pictures drawn in numpy for the room: the flowered curtain cloth and the two framed pictures. Used by render.py"""
import numpy as np


def _blend(I, m, c): I[...] = I * (1 - m[..., None]) + np.asarray(c, float) * m[..., None]


def curtain(n=1024, seed=5):
    """deep green-blue ground, white, yellow and burgundy blossoms with leaves; tiles in both directions (display colours 0..1)"""
    g = np.random.default_rng(seed); I = np.ones((n, n, 3)) * (.25, .39, .41); y, x = np.mgrid[:n, :n] / n
    def local(cx, cy): return (x - cx + .5) % 1 - .5, (y - cy + .5) % 1 - .5
    P = []
    for _ in range(4000):                        # places that keep their distance, across the seams too
        q = g.random(2)
        if all(np.hypot(*((q - p + .5) % 1 - .5)) > .165 for p in P): P.append(q)
        if len(P) >= 27: break
    for (cx, cy) in P:                           # leaves first, then blossoms over them
        for k in range(g.integers(6, 9)):
            t = g.random() * 6.283; r = g.uniform(.09, .125); u, v = local(cx + np.cos(t) * r, cy + np.sin(t) * r); a = u * np.cos(t) + v * np.sin(t); b = -u * np.sin(t) + v * np.cos(t); d = np.abs(b) / (.024 * np.clip(1 - (a / .058) ** 2, 1e-3, 1)); m = np.clip((1 - d) * 5, 0, 1) * (np.abs(a) < .058)
            c = np.array([(.45, .56, .40), (.33, .49, .40), (.60, .67, .50)][g.integers(3)]); _blend(I, m, c); _blend(I, m * np.clip(1 - np.abs(b) / .002, 0, 1), c * .6)
    C = [((.93, .91, .84), (.80, .72, .62)), ((.84, .74, .42), (.62, .47, .22)), ((.44, .10, .19), (.24, .05, .11)), ((.88, .72, .72), (.66, .38, .44)), ((.93, .91, .84), (.78, .66, .60)), ((.50, .12, .20), (.27, .05, .10))]
    for i, (cx, cy) in enumerate(P):
        hi, lo = (np.array(c) for c in C[i % 6]); R = g.uniform(.068, .092); t0 = g.random() * 6.283; u, v = local(cx, cy); r = np.hypot(u, v); t = np.arctan2(v, u) + t0
        for ring, (s, k) in enumerate(((1., 6), (.74, 5), (.48, 5), (.25, 3))):
            e = R * s * (.86 + .14 * np.abs(np.cos(k * (t + ring * .7) / 2)) ** .5); m = np.clip((e - r) / .004, 0, 1); w = np.clip(r / e, 0, 1) ** 2; q = np.abs(np.cos(k * (t + ring * .7) / 2)) ** .35
            I[...] = I * (1 - m[..., None]) + (lo + (hi - lo) * (w * q)[..., None]) * m[..., None]
        _blend(I, np.clip((R * .11 - r) / .004, 0, 1), lo * .8)
    return np.clip(I, 0, 1)


def _hill(x, g, base, amp): return base + amp * sum(np.sin(x * f * 6.283 + g.random() * 6.283) / f for f in (1, 2, 3.7, 7.3)) / 1.6


def landscape(w, h, seed, ink):
    """a quiet drawn landscape: sky, hills, a lake, trees and a small house. ink: grey print, otherwise pale water colours"""
    g = np.random.default_rng(seed); y, x = np.mgrid[:h, :w]; X = x / w; Y = 1 - y / h; asp = h / w; I = np.zeros((h, w, 3)); sky0, sky1 = ((.86, .84, .78), (.70, .68, .63)) if ink else ((.90, .85, .74), (.56, .68, .72)); I[:] = np.array(sky0) + (np.array(sky1) - np.array(sky0)) * Y[..., None]
    lay = ((.56, .07, (.58, .56, .52) if ink else (.55, .63, .64)), (.44, .06, (.44, .42, .39) if ink else (.45, .55, .46)), (.30, .05, (.32, .30, .28) if ink else (.37, .46, .30)))
    for b, a, c in lay: _blend(I, np.clip((_hill(X, g, b, a) - Y) * 160, 0, 1), c)
    _blend(I, np.clip(1 - np.hypot((X - .55) / .28, (Y - .20) / .05), 0, .12) / .12, (.74, .73, .69) if ink else (.70, .78, .78))
    for cx, base, s in ((.17, .16, .30), (.86, .22, .22), (.74, .25, .13)):
        _blend(I, ((np.abs(X - cx) < .010 * s / .3) & (Y > base) & (Y < base + s * .6)).astype(float), (.20, .18, .16) if ink else (.33, .23, .16))
        for _ in range(34): a, r = g.random() * 6.283, g.random() ** .5; px, py, q = cx + np.cos(a) * r * s * .36, base + s * .72 + np.sin(a) * r * s * .30 / asp, s * g.uniform(.09, .15); k = g.uniform(.7, 1.15); _blend(I, np.clip((1 - np.hypot(X - px, (Y - py) * asp) / q) * 4, 0, .8), np.array((.27, .26, .24) if ink else (.25, .38, .20)) * k)
    hx, hy = .43, .33; _blend(I, ((np.abs(X - hx) < .055) & (np.abs(Y - hy) < .035)).astype(float), (.80, .78, .73) if ink else (.90, .85, .74)); _blend(I, ((Y > hy + .035) & (Y < hy + .085 - np.abs(X - hx) * .75)).astype(float), (.27, .25, .24) if ink else (.56, .27, .19))
    I = I if ink else I * .62 + np.array((.86, .82, .74)) * .38          # pale, like an old water colour
    return np.clip(I * (1 + g.normal(0, .02, (h, w, 1))), 0, 1)
