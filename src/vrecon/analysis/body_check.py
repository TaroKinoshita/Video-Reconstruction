"""Body samples that belong to someone else, from the film's own masks (after MAVE's drop_stray_bodies and
taken_over_bodies, code/pipeline/observe/perception/core/whitemodel.py).

The body model gets a box per person and frame. Two ways it ends up fitting the wrong person:
  1. stray: the body's neck does not project into its own mask's box (widened by PAD of its size): the box it was
     handed covered someone else;
  2. taken over: the tracker grew this person's mask over a second person, or moved it onto them, for a few frames.
     The box then holds most of the other's box (COVER of the other's area, the other at least SMALLER of ours)
     and is not its usual self: area changed AREA_X times or more, or its centre moved more than SHIFT of its usual
     width, against its usual box (median of its nearest frames that hold less than FREE of the other).
     Runs of such frames (one-frame gaps joined) up to LONGEST frames, widened by MARGIN; longer runs are a
     different track, not a slip.
  3. jump: the neck (3D) lies more than max(0.3 m, 10 % of its distance) from the median of its good neighbours
     (3 samples each side).
The samples found are rebuilt from their neighbours by analysis/steady.py, like any wrong pose. Pure numpy.
"""
from __future__ import annotations

import numpy as np

PAD = 0.15
COVER, FREE, AREA_X, SHIFT, SMALLER, NEAR, CONTEXT, LONGEST, MARGIN = 0.6, 0.3, 1.8, 0.5, 0.3, 48, 8, 48, 1
NECK = 69
JUMP_M, JUMP_SHARE, JUMP_WINDOW = 0.3, 0.1, 3  # a neck this far from its neighbours' median: a jump


def boxes(masks: np.ndarray, ids: dict[str, int], step: int = 2) -> dict[str, dict[int, np.ndarray]]:
    """{label: {frame: box x0 y0 x1 y1}} of each person's main regions (pieces of at least a tenth of the largest),
    in film pixels. masks [N,H,W] of track numbers; read on every `step`-th pixel."""
    import cv2

    out: dict[str, dict[int, np.ndarray]] = {}
    for label, n in ids.items():
        got = {}
        for t in range(len(masks)):
            m = masks[t, ::step, ::step] == n
            if m.sum() < 8:
                continue
            k, lab, stats, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
            if k > 2:
                size = stats[1:, cv2.CC_STAT_AREA]
                m = np.isin(lab, 1 + np.flatnonzero(size >= 0.1 * size.max()))
            ys, xs = np.nonzero(m)
            got[t] = np.array([xs.min(), ys.min(), xs.max() + 1, ys.max() + 1], float) * step
        out[label] = got
    return out


def _area(b) -> float:
    return max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])


def _inside(a, b) -> float:
    """Share of box b that lies inside box a."""
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return max(0.0, w) * max(0.0, h) / max(_area(b), 1e-6)


def taken_over(own: dict[int, np.ndarray], others: list[dict[int, np.ndarray]]) -> set[int]:
    """Frames where this person's mask held someone else (see the module text)."""
    frames = np.array(sorted(own))
    bad: list[int] = []
    for other in others:
        shared = [t for t in frames if t in other]
        held = {t: _inside(own[t], other[t]) for t in shared}
        usual = np.array([t for t in frames if held.get(t, 0.0) < FREE])
        for t in shared:
            box, o = own[t], other[t]
            if held[t] < COVER or _area(o) < SMALLER * _area(box):
                continue
            around = usual[np.abs(usual - t) <= NEAR] if len(usual) else usual
            if len(around) < 3:
                continue
            near = around[np.argsort(np.abs(around - t))[:2 * CONTEXT]]
            ref = np.median([own[g] for g in near], axis=0)
            ratio = _area(box) / max(_area(ref), 1e-6)
            moved = np.hypot((box[0] + box[2] - ref[0] - ref[2]) / 2, (box[1] + box[3] - ref[1] - ref[3]) / 2) / max(ref[2] - ref[0], 1e-6)
            if ratio >= AREA_X or ratio <= 1 / AREA_X or moved > SHIFT:
                bad.append(int(t))
    out: set[int] = set()
    if not bad:
        return out
    bad = sorted(set(bad))
    runs = [[bad[0], bad[0]]]
    for t in bad[1:]:
        if t - runs[-1][1] <= 2:
            runs[-1][1] = t
        else:
            runs.append([t, t])
    for a, b in runs:
        if b - a + 1 <= LONGEST:
            out |= {int(t) for t in frames if a - MARGIN <= t <= b + MARGIN}
    return out


def stray(ts, necks_2d: np.ndarray, own: dict[int, np.ndarray]) -> np.ndarray:
    """Samples whose neck (film pixels) lies outside their own mask's box widened by PAD. No mask there: not judged."""
    out = np.zeros(len(ts), bool)
    for i, (t, (u, v)) in enumerate(zip(ts, necks_2d)):
        b = own.get(int(t))
        if b is None or not np.isfinite(u):
            continue
        px, py = PAD * (b[2] - b[0]), PAD * (b[3] - b[1])
        out[i] = not (b[0] - px <= u <= b[2] + px and b[1] - py <= v <= b[3] + py)
    return out


def jumps(necks_3d: np.ndarray, eyes: np.ndarray, good: np.ndarray) -> np.ndarray:
    """Samples whose neck (3D) lies more than max(JUMP_M, JUMP_SHARE of its distance from the camera) from the median
    of the good samples among its JUMP_WINDOW neighbours on each side (at least two of them)."""
    out = np.zeros(len(necks_3d), bool)
    for i in range(len(necks_3d)):
        w = [j for j in range(max(0, i - JUMP_WINDOW), min(len(necks_3d), i + JUMP_WINDOW + 1)) if good[j] and j != i]
        if good[i] and len(w) >= 2:
            mid = np.median(necks_3d[w], axis=0)
            out[i] = np.linalg.norm(necks_3d[i] - mid) > max(JUMP_M, JUMP_SHARE * float(np.linalg.norm(mid - eyes[i])))
    return out


def wrong_bodies(ts, necks_2d: np.ndarray, label: str, all_boxes: dict[str, dict[int, np.ndarray]],
                 necks_3d: np.ndarray | None = None, eyes: np.ndarray | None = None) -> tuple[np.ndarray, dict]:
    """Per sample: does this body belong to someone else, or jump away from its neighbours? And a report
    {stray, taken, jump: [frames]}. As MAVE: the stray and taken samples first, then the jump test against the good
    neighbours only; a track with fewer than max(3, 10 %) good samples is left alone."""
    own = all_boxes.get(label, {})
    s = stray(ts, necks_2d, own)
    taken = taken_over(own, [b for k, b in all_boxes.items() if k != label])
    t_ = np.array([int(t) in taken for t in ts], bool)
    j_ = jumps(necks_3d, eyes, ~(s | t_)) if necks_3d is not None and eyes is not None else np.zeros(len(ts), bool)
    bad = s | t_ | j_
    if (~bad).sum() < max(3, 0.1 * len(ts)):  # almost nothing left to rebuild from: leave the track alone
        bad[:] = False
    return bad, {"stray": [int(t) for t, q in zip(ts, s) if q], "taken": [int(t) for t, q in zip(ts, t_) if q],
                 "jump": [int(t) for t, q in zip(ts, j_) if q]}
