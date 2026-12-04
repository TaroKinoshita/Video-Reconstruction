"""One person's mask without stray pieces (a cyclist far behind taken for a part of the woman in front)."""
from __future__ import annotations

import cv2
import numpy as np


def own_part(m, near=0.35):
    """The biggest piece of mask m [H,W] and the pieces close to it (a rope or a pillar may cut a body in two):
    within `near` of the body's larger side, and not further than that from what is kept already."""
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
    if n <= 2:
        return m.astype(bool)
    k = 1 + int(st[1:, 4].argmax())
    box = lambda i: np.array([st[i, 0], st[i, 1], st[i, 0] + st[i, 2], st[i, 1] + st[i, 3]], float)  # noqa: E731
    keep, b = {k}, box(k)
    reach = near * max(st[k, 2], st[k, 3])
    grown = True
    while grown:
        grown = False
        for i in sorted(range(1, n), key=lambda i: -st[i, 4]):
            if i in keep or st[i, 4] < 0.002 * st[k, 4]:
                continue
            q = box(i)
            if max(q[0] - b[2], b[0] - q[2], q[1] - b[3], b[1] - q[3], 0) <= reach:
                keep.add(i)
                if st[i, 4] > 0.03 * st[k, 4]:  # crumbs do not carry the reach further
                    b = np.r_[np.minimum(b[:2], q[:2]), np.maximum(b[2:], q[2:])]
                grown = True
    return np.isin(lab, list(keep))


def own_track(M, reach=8, room=0.1):
    """One person's masks over time [T,H,W]. A piece far from the rest stays only if it lies where the person is in the
    frames around (hidden in the middle by someone in front)."""
    T = len(M)
    out, box = [own_part(m) if m.any() else np.zeros(m.shape, bool) for m in M], np.full((T, 4), np.nan)
    for t, m in enumerate(out):
        if m.any():
            ys, xs = np.nonzero(m)
            box[t] = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    for t in range(T):
        rest = np.asarray(M[t], bool) & ~out[t]
        around = np.delete(box[max(0, t - reach):t + reach + 1], min(t, reach), 0)
        around = around[np.isfinite(around[:, 0])] if len(around) else around
        if not rest.any() or len(around) < 4:
            continue
        b = np.median(around, 0)
        pad = room * max(b[2] - b[0], b[3] - b[1])
        n, lab, st, _ = cv2.connectedComponentsWithStats(rest.astype(np.uint8), connectivity=8)
        here = [i for i in range(1, n) if st[i, 0] >= b[0] - pad and st[i, 1] >= b[1] - pad
                and st[i, 0] + st[i, 2] <= b[2] + pad and st[i, 1] + st[i, 3] <= b[3] + pad]
        if not here:
            continue
        q = box[t]
        if q[0] > b[2] + pad or q[2] < b[0] - pad or q[1] > b[3] + pad or q[3] < b[1] - pad:
            out[t] = False  # the biggest piece was the stray one
        out[t] |= np.isin(lab, here)
    return np.stack(out)
