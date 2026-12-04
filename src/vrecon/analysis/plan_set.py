"""What is in the scene, and how carefully each thing is made: the plan that comes before building.

Every frame sampled for depth has class labels (chair, table, wall ...). Pieces of one class that lie at the same place in
space are one thing. How much it matters follows from how much of the picture it fills and how near people come to it:
1 = made carefully, 2 = made roughly, 3 = part of the background. The plan is a list anyone may change before building.
"""
from __future__ import annotations

import cv2
import numpy as np

STRUCTURE = {  # the shell of the place: stays background, but in separate parts
    "floor": "floor road sidewalk earth grass field sand path rug stairs stairway step land runway water sea river lake dirt_track hill pool",
    "ceiling": "ceiling", "sky": "sky", "people": "person",
    "walls": "wall building house skyscraper mountain rock windowpane door screen_door railing fence bannister column"}
POINTS = {1: 260, 2: 60}  # corners inside a thing, next to those of its outline
EDGE = {1: 0.004, 2: 0.012}  # how far the outline may be off, as a part of its length


def structure(name: str) -> str | None:
    words = {w.strip().replace(" ", "_") for w in name.split(",")}
    return next((g for g, keys in STRUCTURE.items() if words & set(keys.split())), None)


def pieces(label, cut, names, least=0.002):
    """[(class, mask)] of one frame: connected, not torn by a jump in depth."""
    out = []
    for i in np.unique(label):
        name = names.get(int(i))
        if not name or structure(name):
            continue
        m = cv2.morphologyEx(((label == i) & ~cut).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=4)
        for j in range(1, n):
            if st[j, cv2.CC_STAT_AREA] > least * label.size:
                whole = cv2.dilate((lab == j).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0  # up to the jump again
                out.append((name.split(",")[0].strip(), whole & (label == i)))
    return out


def things(X, labels, cuts, names, eye, people=None, reach=1.2):
    """X [n,h,w,3] world points, labels [n,h,w], cuts [n,h,w] bool (depth jumps), eye [n,3], people [K,3] places they come to.
    Returns the plan: [{id, what, importance, share, size_m, at, frames: {frame: mask}}], most important first."""
    n, h, w = labels.shape
    found = []
    for k in range(n):
        for name, m in pieces(labels[k], cuts[k], names):
            P = X[k][m]
            step = max(0.05, 0.03 * float(np.median(np.linalg.norm(P - eye[k], axis=1))))
            found.append({"what": name, "k": k, "m": m, "P": P[:: max(1, len(P) // 1500)], "step": step})
    groups = []
    for p in sorted(found, key=lambda p: -p["m"].sum()):
        best, at = 0.3, None
        for g in groups:
            if g["what"] != p["what"]:
                continue
            s = g["step"]
            mine = {tuple(c) for c in np.round(p["P"] / s).astype(int)}
            near = sum(c in g["cells"] for c in mine) / max(len(mine), 1)
            if near > best:
                best, at = near, g
        if at is None:
            at = {"what": p["what"], "frames": {}, "cells": set(), "step": p["step"], "P": []}
            groups.append(at)
        at["frames"][p["k"]] = at["frames"].get(p["k"], False) | p["m"]
        at["P"].append(p["P"])
        c = np.round(p["P"] / at["step"]).astype(int)
        at["cells"] |= {tuple(q) for q in (c[:, None] + np.stack(np.meshgrid(*[[-1, 0, 1]] * 3), -1).reshape(-1, 3)).reshape(-1, 3)}
    plan, count = [], {}
    for g in groups:
        P = np.concatenate(g["P"])
        lo, hi = np.percentile(P, [3, 97], axis=0)
        share = sum(m.mean() for m in g["frames"].values()) / n
        most = max(m.mean() for m in g["frames"].values())
        near = False
        if people is not None and len(people):
            near = bool((np.linalg.norm(np.maximum(0, np.maximum(lo - people, people - hi)), axis=1) < reach).any())
        imp = 1 if most > 0.04 or near and most > 0.012 else 2 if most > 0.008 or near and most > 0.004 else 3
        if len(g["frames"]) < min(3, n):  # labelled now and then: not a thing
            imp = 3
        count[g["what"]] = count.get(g["what"], 0) + 1
        plan.append({"id": f"{g['what'].replace(' ', '_')}_{count[g['what']]}", "what": g["what"], "importance": imp, "near_people": near,
                     "share": round(float(share), 4), "size_m": np.round(hi - lo, 2).tolist(), "at": np.round((lo + hi) / 2, 2).tolist(),
                     "frames": g["frames"]})
    return sorted(plan, key=lambda p: (p["importance"], -p["share"]))


def worth(m):
    """How good a view a mask is: large, and not cut off by the rim of the picture."""
    rim = np.r_[m[:2].ravel(), m[-2:].ravel(), m[:, :2].ravel(), m[:, -2:].ravel()].sum()
    return m.sum() / (1 + 2 * rim / max(np.sqrt(m.sum()), 1))


def lowpoly(m, d, uv, cam, f, size, importance, thick):
    """A solid low-poly thing from its mask m [h,w] and 1 / depth d in its best frame.
    Vertices (world) and triangles: front as the film shows it, the same outline `thick` metres behind, and sides."""
    up = 4
    M = cv2.resize(m.astype(np.uint8) * 255, None, fx=up, fy=up, interpolation=cv2.INTER_LINEAR)
    M = (cv2.GaussianBlur(M, (0, 0), up) > 127).astype(np.uint8)
    lines, _ = cv2.findContours(M, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    inner = cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    inner = inner if inner.sum() > 12 else m
    near, where = cv2.distanceTransformWithLabels((~inner).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    back = np.zeros(where.max() + 1)
    back[where[inner]] = d[inner]
    depth = cv2.medianBlur(back[where].astype(np.float32), 5)  # the border takes the depth just inside
    V, F, n = [], [], 0
    for line in lines:
        if cv2.contourArea(line) < 25 * up * up:
            continue
        c = cv2.approxPolyDP(line, EDGE[importance] * cv2.arcLength(line, True), True)[:, 0].astype(float)
        if len(c) < 3:
            continue
        poly = np.round(c).astype(np.int32)
        inside = np.zeros_like(M)
        cv2.fillPoly(inside, [poly], 1)
        gap = np.sqrt(inside.sum() / POINTS[importance])
        gx, gy = np.meshgrid(np.arange(gap / 2, M.shape[1], gap), np.arange(gap / 2, M.shape[0], gap))
        far = cv2.distanceTransform(inside, cv2.DIST_L2, 5)
        ok = far[gy.astype(int), gx.astype(int)] > 0.45 * gap
        edge = []  # long sides get corners too, so that they can follow the depth
        for a, b in zip(c, np.roll(c, -1, 0)):
            k = max(1, int(np.linalg.norm(b - a) // (1.5 * gap)))
            edge += [a + (b - a) * j / k for j in range(k)]
        edge = np.array(edge)
        P = np.r_[edge, np.c_[gx[ok], gy[ok]]]
        T = triangles(P, inside)
        if not len(T):
            continue
        q = P / up - 0.5 + 0.5 / up
        x, y = np.clip(q[:, 0], 0, m.shape[1] - 1), np.clip(q[:, 1], 0, m.shape[0] - 1)
        z = 1 / np.maximum(cv2.remap(depth, x.astype(np.float32)[None], y.astype(np.float32)[None], cv2.INTER_LINEAR)[0], 1e-5)
        sx, sy = (uv[0, -1, 0] - uv[0, 0, 0]) / (m.shape[1] - 1), (uv[-1, 0, 1] - uv[0, 0, 1]) / (m.shape[0] - 1)
        ray = np.stack([(uv[0, 0, 0] + q[:, 0] * sx - size[0] / 2) / f, -(uv[0, 0, 1] + q[:, 1] * sy - size[1] / 2) / f, -np.ones(len(q))], -1)
        for zz in (z, np.maximum(z, np.median(z)) + thick):
            V.append((ray * zz[:, None]) @ cam[:3, :3].T + cam[:3, 3])
        k, N = len(edge), len(P)
        a, b = np.arange(k), (np.arange(k) + 1) % k
        F += [T + n, T[:, ::-1] + n + N, np.stack([a, b, b + N], 1) + n, np.stack([a, b + N, a + N], 1) + n]
        n += 2 * N
    return (np.concatenate(V).astype(np.float32), np.concatenate(F).astype(np.int32)) if V else None


def triangles(P, inside):
    """Delaunay triangles of P (picture pixels) that lie in the mask, turned towards the camera."""
    h, w = inside.shape
    s = cv2.Subdiv2D((-5, -5, w + 10, h + 10))
    ids = {}
    for i, p in enumerate(P):
        ids.setdefault((round(float(p[0]), 2), round(float(p[1]), 2)), i)
        s.insert((float(p[0]), float(p[1])))
    keys = np.array(list(ids))
    val = np.array(list(ids.values()))
    T = []
    for t in s.getTriangleList().reshape(-1, 3, 2):
        if (t < -4).any() or (t[:, 0] > w + 4).any() or (t[:, 1] > h + 4).any():
            continue
        c = t.mean(0).astype(int)
        if not inside[np.clip(c[1], 0, h - 1), np.clip(c[0], 0, w - 1)]:
            continue
        i = [int(val[np.argmin(((keys - p) ** 2).sum(1))]) for p in t]
        if len(set(i)) < 3:
            continue
        a, b = t[1] - t[0], t[2] - t[0]
        T.append(i if a[0] * b[1] - a[1] * b[0] < 0 else i[::-1])  # y points down in pictures
    return np.array(T, int).reshape(-1, 3)
