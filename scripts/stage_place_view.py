"""Top view of how the cuts sit in one space: every cut's still points (its own colour) and camera path, placed by PLACE.json.
If the cuts are placed right, the same wall, column or floor edge seen by several cuts lands on one line.

  python scripts/stage_place_view.py SHOTS.npz PLACE.json OUT.png [--cuts 0 1 ..] [--metres 40]

PLACE.json: {"cuts": {"0": {"yaw_deg", "xy", "scale", "measured"}}} as written by stage_place.py (or by hand).
Cuts marked "measured": false are drawn with a dashed camera path.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

COLS = [(230, 25, 75), (60, 180, 75), (255, 225, 25), (0, 130, 200), (245, 130, 48), (145, 30, 180), (70, 240, 240),
        (240, 50, 230), (210, 245, 60), (250, 190, 212), (0, 128, 128), (220, 190, 255), (170, 110, 40), (255, 250, 200)]


def placed(p, c):
    t = np.radians(c["yaw_deg"])
    R = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
    return c.get("scale", 1.0) * p[:, :2] @ R.T + np.array(c["xy"])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shots")
    ap.add_argument("place", type=Path)
    ap.add_argument("out")
    ap.add_argument("--cuts", type=int, nargs="*")
    ap.add_argument("--metres", type=float, default=0)
    a = ap.parse_args()
    S = np.load(a.shots, allow_pickle=True)
    P = json.loads(a.place.read_text("utf-8"))["cuts"]
    cuts = a.cuts if a.cuts else sorted(int(c) for c in P if "xy" in P[c])
    pts, cams = {}, {}
    for c in cuts:
        p = S[f"s{c}_pts"]
        p = p[(p[:, 2] > 0.1) & (p[:, 2] < 2.6)]  # walls and things, not floor or ceiling
        pts[c] = placed(p, P[str(c)])
        cams[c] = placed(S[f"s{c}_cam"][:, :3, 3], P[str(c)])
    allp = np.concatenate([cams[c] for c in cuts])
    mid = np.median(allp, 0)
    span = a.metres or 2.4 * np.percentile(np.abs(np.concatenate(list(pts.values())) - mid), 95, axis=0).max()
    W = 900
    px = lambda q: np.round((np.c_[q[:, 0] - mid[0], mid[1] - q[:, 1]] / span + 0.5) * W).astype(int)  # noqa: E731
    img = np.full((W, W, 3), 25, np.uint8)
    for x in range(-200, 201):  # 1 m grid, 5 m lines brighter
        for k, g in ((0, (x, None)), (1, (None, x))):
            v = px(np.array([[x, x]], float))[0][k]
            if 0 <= v < W:
                col = (70, 70, 70) if x % 5 == 0 else (40, 40, 40)
                cv2.line(img, (v, 0), (v, W) if k == 0 else (W, v), col, 1) if k == 0 else cv2.line(img, (0, v), (W, v), col, 1)
    for c in cuts:
        col = COLS[c % len(COLS)][::-1]
        for u, v in px(pts[c]):
            if 0 <= u < W and 0 <= v < W:
                img[v, u] = col
    for c in cuts:
        col = COLS[c % len(COLS)][::-1]
        q = px(cams[c])
        for i in range(len(q) - 1):
            if P[str(c)].get("measured", True) or i % 2 == 0:
                cv2.line(img, tuple(map(int, q[i])), tuple(map(int, q[i + 1])), col, 2)
        cv2.circle(img, tuple(map(int, q[0])), 6, col, -1)
        cv2.putText(img, str(c), tuple(map(int, q[0] + 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, col, 2)
    cv2.putText(img, f"{a.place.name}  grid 1 m", (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (220, 220, 220), 1)
    ok, buf = cv2.imencode(".png", img)
    Path(a.out).write_bytes(buf.tobytes())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
