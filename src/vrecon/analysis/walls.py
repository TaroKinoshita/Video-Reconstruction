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


GROUND = ("floor", "rug", "stairs", "step", "stairway", "road", "sidewalk", "grass", "earth", "field", "sand", "path",
          "runway", "dirt track", "stage", "carpet", "land")
LEVEL_BIN, LEVEL_SHARE, LEVEL_MIN, MAIN_FLOOR, LEVEL_AREA = 0.05, 0.03, 300, 0.2, 0.5


def _peaks(z, need):
    """Heights (5 cm bins, joined with a neighbour bin) where at least `need` points lie, strongest first, 0.25 m apart."""
    if len(z) < need:
        return []
    lo = np.floor(z.min() / LEVEL_BIN) * LEVEL_BIN
    h = np.bincount(((z - lo) / LEVEL_BIN).astype(int))
    h3 = np.convolve(h, [1, 1, 1], "same")
    out = []
    for i in np.argsort(-h3):
        if h3[i] < need:
            break
        at = lo + (i + 0.5) * LEVEL_BIN
        if all(abs(at - a) >= 0.25 for a, _ in out):
            out.append((float(at), int(h3[i])))
    return out


def _box(P):
    a, b = np.percentile(P[:, :2], [5, 95], axis=0)
    return [round(float(x), 2) for x in (a[0], a[1], b[0], b[1])]


def levels(ground: np.ndarray, ceiling: np.ndarray) -> dict:
    """Measured floor levels other than the main floor (z = 0: a stage, steps, a raised floor, a pit) and ceilings, from
    points named as ground or ceiling (place axes). Each: {"z", "points", "box" [x0, y0, x1, y1] (5-95 % of its
    points)}. The main floor is the strongest level within 0.3 m of z = 0 (a sloping street measures a little off);
    levels within MAIN_FLOOR of it are the same floor. A level holds at least max(LEVEL_MIN, LEVEL_SHARE of the ground points)."""
    out = {"levels": [], "ceilings": []}
    for key, P, skip in (("levels", ground, MAIN_FLOOR), ("ceilings", ceiling, -1.0)):
        P = P[np.isfinite(P).all(1)]
        if len(P) < LEVEL_MIN:
            continue
        pk = _peaks(P[:, 2], max(LEVEL_MIN, LEVEL_SHARE * len(P)))
        main = max([p for p in pk if abs(p[0]) < 0.3], key=lambda p: p[1], default=(0.0, 0))[0]  # the floor measured as z = 0
        for z, n in pk:
            if (key == "levels" and abs(z - main) < max(skip, 0.2)) or (key == "ceilings" and z < 1.8):
                continue
            on = P[np.abs(P[:, 2] - z) < 1.5 * LEVEL_BIN]
            box = _box(on)
            if (box[2] - box[0]) * (box[3] - box[1]) >= LEVEL_AREA:  # a smaller patch is a beam, a top, a step's nose
                out[key].append({"z": round(z, 2), "points": n, "box": box})
    return out
