"""How far a placement of cuts is from the truth of a test clip made by synth_make.py.

  python scripts/synth_score.py TRUTH.json SHOTS.npz PLACE.json [OUT.png]

The placed cameras of every cut (its own cameras from SHOTS.npz, moved by PLACE.json) are laid on the true ones with one
turn, size and shift for the whole clip (the common space has no fixed origin). Per cut: how far its cameras are from the
truth (m), how much its view direction is off (deg). OUT.png: top view, true cameras grey, placed ones in colour.
Frames are matched to the truth by their place in the clip (shots_*.json next to SHOTS.npz), so a missed or extra cut
does not stop the score: it shows as error, and the cut count found is printed.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

COLS = [(230, 25, 75), (60, 180, 75), (255, 225, 25), (0, 130, 200), (245, 130, 48), (145, 30, 180), (70, 240, 240), (240, 50, 230)]


def placed(M, c):
    t = np.radians(c["yaw_deg"])
    R = np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]])
    s = c.get("scale", 1.0)
    p = s * M[:, :3, 3] @ R.T + np.r_[c["xy"], 0]
    look = -(M[:, :3, 2]) @ R.T
    return p, look


def main() -> int:
    truth = json.loads(Path(sys.argv[1]).read_text("utf-8"))["cuts"]
    S = np.load(sys.argv[2], allow_pickle=True)
    info = json.loads(str(S["info"]))["shots"]
    P = json.loads(Path(sys.argv[3]).read_text("utf-8"))["cuts"]
    spans = json.loads(next(Path(sys.argv[2]).parent.glob("shots_*.json")).read_text("utf-8"))["shots"]
    TT = np.concatenate([np.array(t["c2w"]) for t in truth])  # true camera of every frame of the clip
    TC = np.concatenate([[k] * len(t["c2w"]) for k, t in enumerate(truth)])
    print(f"cuts found {len(spans)} of {len(truth)}" + ("" if len(spans) == len(truth) else ": cut detection is wrong here"))
    A, B, LA, LB, who = [], [], [], [], []
    for c, (s0, s1) in enumerate(spans):
        if str(c) not in P or "xy" not in P[str(c)]:
            continue
        p, look = placed(S[f"s{c}_cam"], P[str(c)])
        n = min(len(p), s1 - s0)
        T = TT[s0:s0 + n]
        A.append(p[:n, :2]); B.append(T[:, :2, 3]); LA.append(look[:n, :2]); LB.append(-T[:, :2, 2]); who += list(TC[s0:s0 + n])
    A, B, LA, LB, who = np.concatenate(A), np.concatenate(B), np.concatenate(LA), np.concatenate(LB), np.array(who)
    za, zb = A[:, 0] + 1j * A[:, 1], B[:, 0] + 1j * B[:, 1]  # one similarity in the plane: zb = k za + d
    ma, mb = za.mean(), zb.mean()
    k = np.vdot(za - ma, zb - mb) / np.vdot(za - ma, za - ma)
    fit = k * (za - ma) + mb
    err = np.abs(fit - zb)
    la, lb = (LA[:, 0] + 1j * LA[:, 1]) * k / abs(k), LB[:, 0] + 1j * LB[:, 1]
    ang = np.degrees(np.abs(np.angle(lb / la)))
    print(f"whole clip: size {abs(k):.2f} x the truth, turned {np.degrees(np.angle(k)):.0f} deg")
    for c in sorted(set(who)):
        m = who == c
        print(f"true cut {c}: cameras {np.median(err[m]):.2f} m off, view {np.median(ang[m]):.0f} deg off, ")
    print(f"all: {np.median(err):.2f} m, {np.median(ang):.0f} deg")
    if len(sys.argv) > 4:
        W, pts = 700, np.r_[zb, fit]
        lo, span = np.array([pts.real.min(), pts.imag.min()]), max(np.ptp(pts.real), np.ptp(pts.imag)) * 1.3 + 1
        px = lambda z: (int((z.real - lo[0]) / span * W + 0.12 * W), int(W - ((z.imag - lo[1]) / span * W + 0.12 * W)))  # noqa: E731
        img = np.full((W, W, 3), 25, np.uint8)
        for c in sorted(set(who)):
            m = np.where(who == c)[0]
            col = COLS[c % len(COLS)][::-1]
            for i in m[:-1]:
                cv2.line(img, px(zb[i]), px(zb[i + 1]), (150, 150, 150), 2)
                cv2.line(img, px(fit[i]), px(fit[i + 1]), col, 2)
            for z, l, cl in ((zb[m[0]], lb[m[0]], (150, 150, 150)), (fit[m[0]], la[m[0]] * 1.0, col)):
                cv2.arrowedLine(img, px(z), px(z + 0.8 * l / abs(l)), cl, 2, tipLength=0.3)
            cv2.putText(img, str(c), px(fit[m[0]]), cv2.FONT_HERSHEY_SIMPLEX, 0.7, col, 2)
        cv2.putText(img, "grey = truth, colour = placed (arrow = view)", (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (220, 220, 220), 1)
        Path(sys.argv[4]).write_bytes(cv2.imencode(".png", img)[1].tobytes())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
