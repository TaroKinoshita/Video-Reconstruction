"""What the code adds to a built set, and what it still lacks: MAVE's complete.auto / complete.uncovered
(code/pipeline/agent/tools/lib/complete.py), rule for rule. Pure numpy; place axes (the plan's, SetRoot's own).

Things of the set are boxes {"min": [x, y, z], "max": [x, y, z]}. Views are what each sampled film frame saw:
(eye [3], points [M, 3]).

  front_share   share of the film pixels an axis-aligned box covers where it stands in front of what the film saw,
                by more than max(0.15 m, 8 % of the distance), and how many such pixels
  proposals     a measured wall stretch no thin upright thing stands on (things under 0.6 m thick, within 0.3 m of its
                plane, over 1 m tall; stretches of at least 0.5 m): a wall box THICK thick, from -0.15 m to max(its top,
                2.4 m); two measured walls (5000 points or more each) whose ends stop 0.3-1 m short of each other's
                plane: the corner closed; a measured ceiling no thing above 1.8 m covers (over 0.8 of its width): a
                0.1 m slab
                Not in MAVE: a stretch with a built wall up to BEHIND m behind it, and a corner the set already closes,
                are not proposed (the set's own walls would be doubled; curtains count as wall points).
  checked       a proposal is kept unless it stands in front of the film (share over 0.1 and 200 pixels or more). A wall
                that does is cut into 1 m pieces and the runs of pieces that pass are kept (glass, doorways, a corridor
                stay open); a ceiling that does is dropped
  uncovered     measurements no thing stands for: a wall when things stand in its plane (within 0.3 m, over 0.5 m tall)
                over less than half its length; a level when things have their top within 0.2 m of its height over less
                than half its area; a ceiling when things have their bottom within 0.3 m of its height over less than
                half its area. Keys "wall x=3.20" ("x" = the wall stands at that x), "level z=0.45", "ceiling z=2.70".
Our measured wall {"axis": "x"|"y" (the way it runs), "at", "from", "to", "top", "points"}: an "x" wall stands at y = at.
"""
from __future__ import annotations

import numpy as np

THICK, BEHIND = 0.15, 1.0


def _normal_axis(w: dict) -> int:
    """Index of the axis the wall's normal points along (MAVE's "axis")."""
    return 1 if w["axis"] == "x" else 0


def key(kind: str, m: dict) -> str:
    if kind == "wall":
        return f"wall {'xy'[_normal_axis(m)]}={m['at']:.2f}"
    return f"{kind} z={m['z']:.2f}"


def _cast(eye: np.ndarray, dirs: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> np.ndarray:
    """Distance along each ray to an axis-aligned box (inf where it misses; 0 when the eye is inside)."""
    with np.errstate(divide="ignore", invalid="ignore"):
        inv = 1.0 / dirs
        t0, t1 = (lo - eye) * inv, (hi - eye) * inv
    near = np.nanmax(np.minimum(t0, t1), axis=1)
    far = np.nanmin(np.maximum(t0, t1), axis=1)
    hit = (far >= np.maximum(near, 0)) & np.isfinite(near)
    return np.where(hit, np.maximum(near, 0), np.inf)


def front_share(box: dict, views) -> tuple[float, int]:
    lo, hi = np.asarray(box["min"], float), np.asarray(box["max"], float)
    covered = front = 0
    for eye, P in views:
        if not len(P):
            continue
        r = P - eye
        dist = np.linalg.norm(r, axis=1)
        t = _cast(np.asarray(eye, float), r / np.maximum(dist[:, None], 1e-6), lo, hi)
        hit = np.isfinite(t)
        covered += int(hit.sum())
        front += int((hit & (t < dist - np.maximum(0.15, 0.08 * dist))).sum())
    return (front / covered if covered else 0.0), front


def _gaps(lo: float, hi: float, spans, least: float = 0.5):
    out, cur = [], lo
    for a, b in sorted(spans):
        if b <= cur or a >= hi:
            continue
        if a - cur >= least:
            out.append((cur, a))
        cur = max(cur, b)
    if hi - cur >= least:
        out.append((cur, hi))
    return out


def _span(intervals, lo, hi) -> float:
    covered, edge = 0.0, lo
    for a, b in sorted((max(a, lo), min(b, hi)) for a, b in intervals if b > lo and a < hi):
        if b > edge:
            covered += b - max(a, edge)
            edge = b
    return covered


def _wall_box(n: int, at: float, lo: float, hi: float, top: float) -> dict:
    mn, mx = [0.0, 0.0, -0.15], [0.0, 0.0, max(top, 2.4)]
    mn[n], mx[n] = at - THICK / 2, at + THICK / 2
    mn[1 - n], mx[1 - n] = lo, hi
    return {"min": mn, "max": mx}


def _thin_spans(things, n, at, reach=0.3):
    return [(o["min"][1 - n], o["max"][1 - n]) for o in things
            if o["max"][n] - o["min"][n] < 0.6 and abs((o["min"][n] + o["max"][n]) / 2 - at) < reach and o["max"][2] - o["min"][2] > 1.0]


def _behind(things, n, at, lo, hi, eyes) -> bool:
    """A built wall stands within BEHIND m behind this stretch (away from the cameras) over half of it: the space is
    closed already, and the points are something hung or standing in front of it (a curtain, a shelf)."""
    if eyes is None or not len(eyes):
        return False
    side = np.sign(at - float(np.median(np.asarray(eyes)[:, n]))) or 1.0
    spans = [(o["min"][1 - n], o["max"][1 - n]) for o in things
             if o["max"][n] - o["min"][n] < 0.6 and o["max"][2] - o["min"][2] > 1.0
             and 0 < side * ((o["min"][n] + o["max"][n]) / 2 - at) <= BEHIND]
    return _span(spans, lo, hi) >= 0.5 * (hi - lo)


def proposals(walls: list[dict], ceilings: list[dict], things: list[dict], eyes=None) -> list[dict]:
    """eyes: the cameras' places (to tell in front from behind)."""
    out = []
    for w in walls:
        n, at = _normal_axis(w), w["at"]
        for lo, hi in _gaps(w["from"], w["to"], _thin_spans(things, n, at)):
            if _behind(things, n, at, lo, hi, eyes):
                continue
            out.append({"for": key("wall", w), "kind": "wall", **_wall_box(n, at, lo, hi, w["top"]),
                        "why": f"wall points along {lo:.1f}..{hi:.1f} with nothing standing there"})
    for a in walls:
        for b in walls:
            if a["axis"] == b["axis"] or a["points"] < 5000 or b["points"] < 5000:
                continue
            na = _normal_axis(a)
            for end in (a["from"], a["to"]):
                if 0.3 <= abs(end - b["at"]) <= 1.0 and b["from"] - 1.0 <= a["at"] <= b["to"] + 1.0:
                    lo, hi = sorted((end, b["at"]))
                    if _span(_thin_spans(things, na, a["at"]), lo, hi) >= 0.5 * (hi - lo):
                        continue  # the set closes that corner already
                    out.append({"for": key("wall", a), "kind": "wall", **_wall_box(na, a["at"], lo, hi, a["top"]),
                                "why": f"closes the corner with {key('wall', b)}"})
    for c in ceilings:
        (x0, y0), (x1, y1) = c["min"], c["max"]
        if any(o["min"][2] > 1.8 and o["max"][0] > x0 and o["min"][0] < x1 and o["max"][1] > y0 and o["min"][1] < y1
               and o["max"][0] - o["min"][0] > 0.8 * (x1 - x0) for o in things):
            continue
        out.append({"for": key("ceiling", c), "kind": "ceiling", "min": [x0, y0, c["z"]], "max": [x1, y1, c["z"] + 0.1],
                    "why": f"ceiling points at {c['z']} m over {c['cells']} m2 with nothing there"})
    return out


def checked(props: list[dict], views) -> tuple[list[dict], list[dict]]:
    """(kept, dropped) after the film's front test; walls that fail keep the 1 m pieces that pass."""
    kept, dropped = [], []
    for p in props:
        share, px = front_share(p, views)
        if not (share > 0.1 and px >= 200):
            kept.append({**p, "front_share": round(share, 3)})
            continue
        if p["kind"] != "wall":
            dropped.append({**p, "front_share": round(share, 3)})
            continue
        along = 0 if p["max"][0] - p["min"][0] > p["max"][1] - p["min"][1] else 1
        lo, size = p["min"][along], p["max"][along] - p["min"][along]
        k = max(1, int(round(size)))
        width = size / k
        good = []
        for i in range(k):
            q = {"min": list(p["min"]), "max": list(p["max"])}
            q["min"][along], q["max"][along] = lo + i * width, lo + (i + 1) * width
            s_, px_ = front_share(q, views)
            good.append(not (s_ > 0.1 and px_ >= 100))
        start = None
        for i in range(k + 1):
            if i < k and good[i]:
                start = i if start is None else start
                continue
            if start is not None:
                q = {**p, "min": list(p["min"]), "max": list(p["max"]),
                     "why": p["why"] + f" (pieces {start}..{i} of {k}; the film sees through the rest)", "front_share": 0.0}
                q["min"][along], q["max"][along] = lo + start * width, lo + i * width
                kept.append(q)
                start = None
        if not any(good):
            dropped.append({**p, "front_share": round(share, 3)})
    return kept, dropped


def uncovered(walls: list[dict], levels: list[dict], ceilings: list[dict], things: list[dict], share: float = 0.5) -> list[tuple[str, str]]:
    out = []
    for w in walls:
        n, at, lo, hi = _normal_axis(w), w["at"], w["from"], w["to"]
        spans = [(o["min"][1 - n], o["max"][1 - n]) for o in things
                 if o["min"][n] - 0.3 <= at <= o["max"][n] + 0.3 and o["max"][2] - o["min"][2] > 0.5]
        if _span(spans, lo, hi) < share * (hi - lo):
            out.append((key("wall", w), f"{w['axis']} {lo:.1f}..{hi:.1f}, top {w['top']:.1f} m"))

    def area_covered(r, pick):
        (x0, y0), (x1, y1) = r["min"], r["max"]
        a = sum(max(min(x1, o["max"][0]) - max(x0, o["min"][0]), 0.0) * max(min(y1, o["max"][1]) - max(y0, o["min"][1]), 0.0)
                for o in things if pick(o))
        return a >= share * (x1 - x0) * (y1 - y0)

    for lv in levels:
        if not area_covered(lv, lambda o, z=lv["z"]: abs(o["max"][2] - z) <= 0.2):
            out.append((key("level", lv), f"{lv.get('label', '')}, x {lv['min'][0]:.1f}..{lv['max'][0]:.1f}, "
                                          f"y {lv['min'][1]:.1f}..{lv['max'][1]:.1f}"))
    for c in ceilings:
        if not area_covered(c, lambda o, z=c["z"]: abs(o["min"][2] - z) <= 0.3):
            out.append((key("ceiling", c), f"x {c['min'][0]:.1f}..{c['max'][0]:.1f}, y {c['min'][1]:.1f}..{c['max'][1]:.1f}"))
    return out


# --- unexplained clusters (MAVE complete.auto, for the builder; not part of the coverage gate) -----------------------
FLOOR_NAMES = {"floor", "rug", "road", "ground", "grass", "sidewalk", "earth", "field", "sand", "path", "dirt track", "land"}
STRUCTURE_NAMES = {"wall", "building", "ceiling", "column", "door", "windowpane", "railing", "fence", "stairs", "stairway", "step",
                   "skyscraper", "house", "glass", "curtain", "screen door", "double door", "pillar", "bannister", "booth"}
IGNORE_NAMES = {"?", "person", "sky"}
REACH, VOXEL, VOXEL_LEAST, CLUSTER_LEAST, CLUSTERS = 0.4, 0.5, 3, 150, 15


def is_object(name: str) -> bool:
    """MAVE's group_label == 2: neither floor, structure nor ignored."""
    return name not in IGNORE_NAMES and name not in FLOOR_NAMES and name not in STRUCTURE_NAMES


def _components(cells: np.ndarray) -> np.ndarray:
    """Face-connected groups of occupied voxels (scipy.ndimage.label's default); cells: (n, 3) int, unique."""
    index = {tuple(c): i for i, c in enumerate(cells.tolist())}
    group = np.full(len(cells), -1)
    steps = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    g = 0
    for s in range(len(cells)):
        if group[s] >= 0:
            continue
        group[s], todo = g, [s]
        while todo:
            c = cells[todo.pop()]
            for d in steps:
                j = index.get((c[0] + d[0], c[1] + d[1], c[2] + d[2]))
                if j is not None and group[j] < 0:
                    group[j] = g
                    todo.append(j)
        g += 1
    return group


def clusters(points: np.ndarray, names: np.ndarray, shapes: list[dict]) -> list[dict]:
    """Object points above the floor (z > 0.15) further than REACH from every shape's box, in 0.5 m voxels holding
    at least 3 points, face-connected; groups of at least 150 points, their 3-97 % box and main label, largest 15
    first. What the set leaves unexplained: something to build, or a far part the film shows."""
    keep = (points[:, 2] > 0.15) & np.array([is_object(str(n)) for n in names], bool)
    P, N = points[keep], np.asarray(names)[keep]
    if len(shapes) and len(P):
        lo = np.array([s["min"] for s in shapes]) - REACH
        hi = np.array([s["max"] for s in shapes]) + REACH
        inside = np.zeros(len(P), bool)
        for a in range(0, len(P), 20000):
            b = P[a:a + 20000]
            inside[a:a + 20000] = ((b[:, None] >= lo[None]) & (b[:, None] <= hi[None])).all(2).any(1)
        P, N = P[~inside], N[~inside]
    if not len(P):
        return []
    vox = np.floor((P - P.min(0)) / VOXEL).astype(int)
    cells, which_, count = np.unique(vox, axis=0, return_inverse=True, return_counts=True)
    which_ = which_.ravel()
    full = count >= VOXEL_LEAST
    group = np.full(len(cells), -1)
    group[full] = _components(cells[full])
    member_of = group[which_]
    out = []
    for g in range(group.max() + 1):
        m = member_of == g
        if m.sum() < CLUSTER_LEAST:
            continue
        q = P[m]
        lab, n_ = np.unique(N[m], return_counts=True)
        out.append({"min": np.round(np.percentile(q, 3, 0), 2).tolist(), "max": np.round(np.percentile(q, 97, 0), 2).tolist(),
                    "points": int(m.sum()), "label": str(lab[n_.argmax()])})
    out.sort(key=lambda c: -c["points"])
    for i, c in enumerate(out[:CLUSTERS]):
        c["id"] = f"c{i:02d}"
    return out[:CLUSTERS]
