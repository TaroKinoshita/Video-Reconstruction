"""Walls measured from the film, with their openings found by looking through them (after MAVE's complete.walls and
complete.auto, code/pipeline/agent/tools/lib/complete.py: a proposed wall is tested against the video, the stretches
the cameras see through stay open, so doorways and glass come out open without guessing).

All in the place's own axes (x, y along the walls, z up from the floor, metres), pure numpy.

measured(points):  wall points (labelled wall / building) -> straight walls along x or y: a 5 cm histogram of each
                   coordinate, peaks with at least max(MIN_PTS, 1 %) of the points, the points within BAND of a peak
                   split where they leave a gap over GAP m, stretches of at least MIN_LEN m. A peak must stand SHARP times
                   above the median of the bins 0.2-0.6 m beside it; a wall needs MIN_SHARE of the biggest wall's points, and
                   is dropped when most of its points lie on a crossing wall with more points.
openings(wall, eyes, points): every ray from a sampled camera to a point it saw (any label, people left out) votes:
                   it ends on the wall (within ON m) -> "wall" in that cell; it crosses the wall's plane and ends
                   more than BEYOND m behind it -> "through" in the cell where it crosses. Cells CELL m wide and high.
                   A cell is open when through >= MIN_THROUGH and through > 2 x wall. Open cells become rectangles
                   (columns with the same open span joined; an opening goes on down over cells no ray reached, as a
                   doorway does), at least MIN_HOLE m wide and high: holes in the form
                   set_props.wall takes, (from, to, bottom, top) along the wall from its start p.
Cells no ray reaches stay wall: the place is closed where the film says nothing.
"""
from __future__ import annotations

import numpy as np

BIN, BAND, GAP, MIN_LEN, MIN_PTS, SHARP, SIDE, MIN_SHARE = 0.05, 0.08, 1.0, 0.8, 200, 3.0, 12, 0.02
CELL, ON, BEYOND, MIN_THROUGH, MIN_HOLE = 0.25, 0.12, 0.3, 3, 0.5


def measured(P: np.ndarray, rounds: int = 3) -> list[dict]:
    """P [N,3] wall points. Returns walls {"axis": "x"|"y" (the way it runs), "at", "from", "to", "top", "points"}.
    In rounds: the points of the walls found are taken away and the rest looked at again (a long wall hides the peak
    of a short one crossing it)."""
    P = P[(P[:, 2] > 0.3) & (P[:, 2] < 3.5)]
    found: list[dict] = []
    for _ in range(rounds):
        new = [w for w in _measured(P) if not any(_same(w, v) for v in found)]
        if not new:
            break
        found += new
        for w in new:
            k = 1 if w["axis"] == "x" else 0
            P = P[~((np.abs(P[:, k] - w["at"]) < BAND) & (P[:, 1 - k] >= w["from"]) & (P[:, 1 - k] <= w["to"]))]
    most = max((w["points"] for w in found), default=0)
    return [w for w in found if w["points"] >= MIN_SHARE * most]


def _same(w: dict, v: dict) -> bool:
    return w["axis"] == v["axis"] and abs(w["at"] - v["at"]) < 0.3 and min(w["to"], v["to"]) > max(w["from"], v["from"])


def _measured(P: np.ndarray) -> list[dict]:
    out = []
    if len(P) < MIN_PTS:
        return out
    for k, run in ((1, "x"), (0, "y")):  # walls running along x stand at a y, and the other way round
        c = P[:, k]
        lo = c.min()
        h = np.bincount(((c - lo) / BIN).astype(int))
        sm = np.convolve(h, [1, 2, 1], "same") / 4
        need = max(MIN_PTS, 0.01 * len(P))
        # a wall is a thin line of points: its bin stands well above the bins around it (a wall running the other way
        # spreads its points evenly over many bins and would otherwise look like a row of short walls)
        ring = np.array([np.median(np.r_[sm[max(0, i - SIDE):max(0, i - 3)], sm[i + 4:i + SIDE + 1]]) if len(sm) > 8 else 0
                         for i in range(len(sm))])
        peaks = [i for i in np.argsort(-sm) if sm[i] >= need and sm[i] >= SHARP * ring[i]]
        taken: list[float] = []
        for i in peaks:
            at = lo + (i + 0.5) * BIN
            if any(abs(at - t) < 0.3 for t in taken):
                continue
            taken.append(at)
            near = P[np.abs(c - at) < BAND]
            at = float(np.median(near[:, k]))
            along = np.sort(near[:, 1 - k])
            cuts = np.flatnonzero(np.diff(along) > GAP)
            for seg in np.split(np.arange(len(along)), cuts + 1):
                a, b = float(along[seg[0]]), float(along[seg[-1]])
                if b - a < MIN_LEN or len(seg) < MIN_PTS / 4:
                    continue
                mine = near[(near[:, 1 - k] >= a) & (near[:, 1 - k] <= b)]
                out.append({"axis": run, "at": round(at, 3), "from": round(a, 3), "to": round(b, 3),
                            "top": round(float(max(2.4, np.percentile(mine[:, 2], 95))), 2), "points": int(len(seg)),
                            "_pts": mine[:, :2]})
    if not out:
        return out
    most = max(w["points"] for w in out)
    keep = []
    for w in sorted(out, key=lambda w: -w["points"]):
        if w["points"] < MIN_SHARE * most:  # a few stray points labelled wall
            continue
        on_other = np.zeros(len(w["_pts"]), bool)
        for v in keep:  # points that lie on a crossing wall already taken are that wall's, not this one's
            if v["axis"] == w["axis"]:
                continue
            k = 1 if v["axis"] == "x" else 0
            on_other |= (np.abs(w["_pts"][:, k] - v["at"]) < 0.15) & (w["_pts"][:, 1 - k] >= v["from"] - 0.15) & (w["_pts"][:, 1 - k] <= v["to"] + 0.15)
        if on_other.mean() > 0.5:
            continue
        keep.append(w)
    for w in keep:
        w.pop("_pts")
    return keep


def votes(wall: dict, eyes: np.ndarray, points: list[np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """Cells (rows from the floor, columns from the wall's start) of "wall" and "through" votes.
    eyes [F,3] camera centres; points[f] [M,3] what camera f saw (people left out)."""
    k = 1 if wall["axis"] == "x" else 0  # the coordinate across the wall
    a, b, top = wall["from"], wall["to"], wall["top"]
    nc, nr = max(1, int(np.ceil((b - a) / CELL))), max(1, int(np.ceil(top / CELL)))
    on, thru = np.zeros((nr, nc)), np.zeros((nr, nc))
    for e, P in zip(eyes, points):
        if not len(P):
            continue
        d = P - e
        hit = np.abs(P[:, k] - wall["at"]) < ON
        u, z = P[hit, 1 - k], P[hit, 2]
        ok = (u >= a) & (u < b) & (z >= 0) & (z < top)
        np.add.at(on, ((z[ok] / CELL).astype(int), ((u[ok] - a) / CELL).astype(int)), 1)
        with np.errstate(divide="ignore", invalid="ignore"):
            s = (wall["at"] - e[k]) / d[:, k]
        X = e + s[:, None] * d
        behind = (1 - s) * np.linalg.norm(d, axis=1)
        cross = (s > 0) & (s < 1) & (behind > BEYOND)
        u, z = X[cross, 1 - k], X[cross, 2]
        ok = (u >= a) & (u < b) & (z >= 0) & (z < top)
        np.add.at(thru, ((z[ok] / CELL).astype(int), ((u[ok] - a) / CELL).astype(int)), 1)
    return on, thru


def holes(on: np.ndarray, thru: np.ndarray) -> list[tuple[float, float, float, float]]:
    """Open rectangles (from, to, bottom, top) along the wall from its start, from the cell votes."""
    open_ = (thru >= MIN_THROUGH) & (thru > 2 * on)
    nr, nc = open_.shape
    spans = []
    for j in range(nc):
        rows = np.flatnonzero(open_[:, j])
        if len(rows) < 2:
            spans.append(None)
            continue
        lo, hi = rows.min(), rows.max() + 1  # a hole is one span; a few wall votes inside it are glass bars, frames
        while lo > 0 and on[lo - 1, j] + thru[lo - 1, j] == 0:  # below it no ray came: a doorway goes on down (a window
            lo -= 1                                             # has wall seen under it and stops there)
        spans.append((lo, hi) if open_[lo:hi, j].sum() > 0.6 * (rows.max() + 1 - rows.min()) else None)
    out, j = [], 0
    while j < nc:
        if spans[j] is None:
            j += 1
            continue
        lo, hi, a = *spans[j], j
        while j + 1 < nc and spans[j + 1] is not None and abs(spans[j + 1][0] - lo) <= 1 and abs(spans[j + 1][1] - hi) <= 1:
            j += 1
            lo, hi = min(lo, spans[j][0]), max(hi, spans[j][1])
        b = j + 1
        if (b - a) * CELL >= MIN_HOLE and (hi - lo) * CELL >= MIN_HOLE:
            out.append((round(a * CELL, 2), round(b * CELL, 2), round(lo * CELL if lo > 1 else 0.0, 2), round(hi * CELL, 2)))
        j += 1
    return out


def openings(wall: dict, eyes: np.ndarray, points: list[np.ndarray]) -> dict:
    """The wall with its holes, how much of it the cameras saw at all, and the vote grids (for pictures)."""
    on, thru = votes(wall, eyes, points)
    seen = float(((on + thru) > 0).mean())
    return {**wall, "holes": holes(on, thru), "seen": round(seen, 2), "_on": on, "_through": thru}


def picture(walls: list[dict], px: int = 24) -> np.ndarray:
    """Each wall as seen from the room side: grey = no ray, white = wall seen, red = seen through, blue frame = hole."""
    rows = []
    width = max((w["_on"].shape[1] for w in walls), default=1) * px
    for w in walls:
        on, th = w["_on"], w["_through"]
        im = np.full(on.shape + (3,), 70, np.uint8)
        im[on > 0] = (220, 220, 220)
        im[(th >= MIN_THROUGH) & (th > 2 * on)] = (40, 40, 230)
        im = np.repeat(np.repeat(im[::-1], px, 0), px, 1)
        for a, b, lo, hi in w["holes"]:
            y0, y1 = im.shape[0] - int(hi / CELL * px), im.shape[0] - int(lo / CELL * px) - 1
            x0, x1 = int(a / CELL * px), int(b / CELL * px) - 1
            im[y0:y1 + 1, [x0, x1]] = (255, 160, 0)
            im[[y0, y1], x0:x1 + 1] = (255, 160, 0)
        pad = np.full((im.shape[0], width - im.shape[1], 3), 25, np.uint8) if im.shape[1] < width else np.zeros((im.shape[0], 0, 3), np.uint8)
        rows += [np.concatenate([im, pad], 1), np.full((10, width, 3), 25, np.uint8)]
    return np.concatenate(rows) if rows else np.zeros((10, 10, 3), np.uint8)



# MAVE's measured walls, levels and ceilings (code/pipeline/agent/tools/lib/complete.py), with its names of things
WALL_LABELS = ("wall", "building", "door", "double door", "screen door", "windowpane", "window", "column", "pillar", "glass",
               "railing", "fence", "curtain", "blind", "stairway", "stairs")
SUPPORT_LABELS = ("floor", "rug", "road", "sidewalk", "grass", "earth", "field", "sand", "path", "runway", "dirt track",
                  "land", "stairs", "stairway", "step")
CEILING_LABELS = ("ceiling", "light", "chandelier")


def _regions(mask: np.ndarray, eight: bool) -> tuple[np.ndarray, int]:
    import cv2

    n, lab = cv2.connectedComponents(mask.astype(np.uint8), connectivity=8 if eight else 4)
    return lab, n - 1


def levels(P: np.ndarray, names: np.ndarray | None = None, cell: float = 0.5, step: float = 0.15, least: int = 4) -> list[dict]:
    """Level surfaces people can stand on (floors, landings, steps), as MAVE measures them: support points binned into
    `cell` m cells across; a cell with 10 points or more takes its median height, rounded to `step` m; touching cells of
    one height (8 neighbours) make one region of at least `least` cells: {"z", "min" [x, y], "max" [x, y], "cells",
    "label"}. The 16 largest, by height. names: the points' kind names (for the label), or None."""
    P = P[np.isfinite(P).all(1)]
    if len(P) < 200:
        return []
    lo = np.floor(P[:, :2].min(0) / cell) * cell
    cells = np.floor((P[:, :2] - lo) / cell).astype(int)
    shape = cells.max(0) + 1
    flat = cells[:, 0] * shape[1] + cells[:, 1]
    order = np.argsort(flat, kind="stable")
    flat, z = flat[order], P[order, 2]
    nm = names[order] if names is not None else None
    starts = np.flatnonzero(np.r_[True, np.diff(flat) > 0])
    height, main = np.full(shape, np.nan), np.full(shape, "", object)
    for a, b in zip(starts, np.r_[starts[1:], len(flat)]):
        if b - a >= 10:
            i, j = divmod(int(flat[a]), int(shape[1]))
            height[i, j] = np.median(z[a:b])
            if nm is not None:
                v, c = np.unique(nm[a:b], return_counts=True)
                main[i, j] = v[c.argmax()]
    rounded = np.round(height / step) * step
    out = []
    for level in np.unique(rounded[np.isfinite(rounded)]):
        lab, n = _regions(rounded == level, True)
        for r in range(1, n + 1):
            ii, jj = np.nonzero(lab == r)
            if len(ii) < least:
                continue
            v, c = np.unique(main[ii, jj], return_counts=True)
            out.append({"z": round(float(np.median(height[ii, jj])), 2),
                        "min": [round(float(lo[0] + ii.min() * cell), 2), round(float(lo[1] + jj.min() * cell), 2)],
                        "max": [round(float(lo[0] + (ii.max() + 1) * cell), 2), round(float(lo[1] + (jj.max() + 1) * cell), 2)],
                        "cells": int(len(ii)), "label": str(v[c.argmax()])})
    out.sort(key=lambda x: -x["cells"])
    return sorted(out[:16], key=lambda x: x["z"])


def ceilings(P: np.ndarray) -> list[dict]:
    """Ceiling rectangles of one height, as MAVE measures them: ceiling / lamp points above 1.8 m in 1 m cells; a cell
    with 15 points or more takes their 90th percentile height, rounded to 0.3 m; touching cells of one height (4
    neighbours) make one region of at least 2 cells: {"z", "min", "max", "cells"}."""
    P = P[np.isfinite(P).all(1) & (P[:, 2] > 1.8)] if len(P) else P
    if len(P) < 200:
        return []
    lo = np.floor(P[:, :2].min(0))
    cells = np.floor(P[:, :2] - lo).astype(int)
    shape = cells.max(0) + 1
    height = np.full(shape, np.nan)
    flat = cells[:, 0] * shape[1] + cells[:, 1]
    for f in np.unique(flat):
        sel = flat == f
        if sel.sum() >= 15:
            i, j = divmod(int(f), int(shape[1]))
            height[i, j] = np.percentile(P[sel, 2], 90)
    out = []
    lv = np.round(height / 0.3) * 0.3
    for level in np.unique(lv[np.isfinite(lv)]):
        lab, n = _regions(lv == level, False)
        for r in range(1, n + 1):
            ii, jj = np.nonzero(lab == r)
            if len(ii) < 2:
                continue
            out.append({"z": round(float(np.nanmedian(height[ii, jj])), 2),
                        "min": [float(lo[0] + ii.min()), float(lo[1] + jj.min())],
                        "max": [float(lo[0] + ii.max() + 1), float(lo[1] + jj.max() + 1)], "cells": int(len(ii))})
    return out
