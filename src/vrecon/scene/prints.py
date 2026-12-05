"""Patterns drawn by the computer, petal by petal, for printed cloth, wallpaper, carpets and painted furniture. Pure numpy; tiles without a seam.

Seen in finished Blender scenes: a pattern that reads as flowers is drawn as flowers (rings of petals, leaves with a middle vein), not made of
noise. Nothing here comes from a film picture.
"""
import math
import random

import numpy as np


def dab(T, at, way, long, wide, c0, c1, rim=.55, vein=0.0, point=.75):
    """One petal or leaf on the tile T (n, n, 4): from `at`, in the direction `way`, colour c0 at its root and c1 at its tip. Units: tiles."""
    n = len(T)
    r = int(math.ceil(max(long, wide) * n)) + 2
    cx, cy = int(at[0] * n), int(at[1] * n)
    ys, xs = np.mgrid[cy - r:cy + r + 1, cx - r:cx + r + 1]
    dx, dy = xs / n - at[0], ys / n - at[1]
    u = (dx * math.cos(way) + dy * math.sin(way)) / long
    v = (-dx * math.sin(way) + dy * math.cos(way)) / (wide / 2)
    half = np.sin(np.pi * np.clip(u, 0, 1) ** point) ** .7
    inside = np.clip((half - np.abs(v)) * wide / 2 * n, 0, 1) * ((u > 0) & (u < 1))
    edge = np.clip((np.abs(v) / np.maximum(half, 1e-3) - .72) / .28, 0, 1)
    c = np.asarray(c0)[None, None] * (1 - u[..., None]) + np.asarray(c1)[None, None] * u[..., None]
    c = c * (1 - (1 - rim) * edge[..., None])
    if vein:
        c = c * (1 + vein * (np.abs(v) < .12)[..., None])
    i, j = ys % n, xs % n
    a = inside[..., None]
    T[i, j, :3] = T[i, j, :3] * (1 - a) + np.clip(c, 0, 1) * a
    T[i, j, 3] = np.maximum(T[i, j, 3], inside)


def line(T, pts, wide, c):
    for p, q in zip(pts[:-1], pts[1:]):
        l = math.hypot(q[0] - p[0], q[1] - p[1])
        dab(T, p, math.atan2(q[1] - p[1], q[0] - p[0]), l * 1.25, wide, c, c, 1, point=1)


def flower(T, at, r, c, rnd, rings=4):
    """A full flower seen from the front: rings of petals, darker inside."""
    c = np.asarray(c, float)
    turn = rnd.uniform(0, 6)
    for k in range(rings):
        f = 1 - k / rings
        n = 5 + round(4 * f)
        for i in range(n):
            a = turn + k * .5 + 2 * math.pi * i / n + rnd.uniform(-.12, .12)
            dab(T, (at[0] + .05 * r * math.cos(a), at[1] + .05 * r * math.sin(a)), a, r * f * rnd.uniform(.9, 1.06), r * f * 1.05, c * (.30 + .2 * (1 - f)), np.minimum(1, c * rnd.uniform(.92, 1.2)), .62, point=1.5)


def places(n, apart, rnd):
    out = []
    for _ in range(4000):
        p = rnd.random(), rnd.random()
        if all(math.hypot(*(min(abs(a - b), 1 - abs(a - b)) for a, b in zip(p, q))) > apart for q in out):
            out.append(p)
            if len(out) == n:
                break
    return out


def bouquets(colours, leaf, count=9, big=.13, n=768, seed=1):
    """Flowers of every colour with leaves and twigs, as on chintz. A tile (n, n, 4); the last channel is 0 where the cloth shows."""
    rnd, T, leaf = random.Random(seed), np.zeros((n, n, 4)), np.asarray(leaf, float)
    P = places(count, .86 / math.sqrt(count), rnd)
    for x, y in P:
        for _ in range(3):
            a, r = rnd.uniform(0, 2 * math.pi), big * rnd.uniform(1.5, 2.0)
            bend = rnd.uniform(-.5, .5)
            pts = [(x + r * t * math.cos(a + bend * t), y + r * t * math.sin(a + bend * t)) for t in (0, .25, .5, .75, 1)]
            line(T, pts, .006, leaf * .6)
            for k, p in enumerate(pts[2:]):
                for s in (-1, 1):
                    dab(T, p, a + bend + s * .8, big * .7, big * .3, leaf * .55, leaf * rnd.uniform(.9, 1.7), .7, .5)
            flower(T, pts[-1], big * .30, colours[rnd.randrange(len(colours))], rnd, 2)
        for k in range(5):
            a = 2 * math.pi * k / 5 + rnd.uniform(-.4, .4)
            dab(T, (x, y), a, big * rnd.uniform(1.25, 1.6), big * .55, leaf * .5, leaf * rnd.uniform(.8, 1.6), .7, .5)
    for i, p in enumerate(P):
        flower(T, p, big * rnd.uniform(.8, 1.1), colours[i % len(colours)], rnd)
    return T


def sprigs(line_colour, count=5, n=768, seed=1):
    """Thin branches with leaves and small blossoms, growing upwards: gold painted on lacquer, a toile."""
    rnd, T, c = random.Random(seed), np.zeros((n, n, 4)), np.asarray(line_colour, float)
    for x, y in places(count, .8 / math.sqrt(count), rnd):
        s, tall = rnd.choice((-1, 1)), rnd.uniform(.30, .42)
        stem = [(x + s * .05 * math.sin(3.2 * t), y + tall * t - tall / 2) for t in [i / 8 for i in range(9)]]
        line(T, stem, .016, c)
        for k, p in enumerate(stem[1:]):
            q = (-1) ** k
            tip = (p[0] + q * rnd.uniform(.05, .10), p[1] + rnd.uniform(.01, .05))
            line(T, [p, ((p[0] + tip[0]) / 2, (p[1] + tip[1]) / 2 + .012), tip], .011, c)
            if k % 3 == 1:
                flower(T, tip, .045, c * 1.1, rnd, 2)
            else:
                for a in (-.5, .4, 1.2):
                    dab(T, tip, math.pi / 2 - q * a, .085, .036, c * .75, c * 1.15, .9)
    return T
