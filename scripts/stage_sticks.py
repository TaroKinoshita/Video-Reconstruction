"""Follow long thin things in people's hands (swords, sticks) through the film, from a few marked frames.

  python scripts/stage_sticks.py STAGE.npz VIDEO.mp4 MARKS.json OUT.json [CUT]

MARKS.json: {person id in the stage: [[frame, dx, dy, nearer], ...]}: tip minus hand in pixels of a 960 wide picture, on the
frames someone looked at. OUT.json: the same for every body sample. Between the marks the direction is the thin bright (or
dark) line from the hand in the film that fits best over time, not far from the marks; with no line to be seen, the marks.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vrecon.control.core import read_video_rgb  # noqa: E402

d, marks = np.load(sys.argv[1]), json.loads(Path(sys.argv[3]).read_text("utf-8"))
cut = sys.argv[5] if len(sys.argv) > 5 else "0"
v = read_video_rgb(sys.argv[2])
n, H, W = v.shape[:3]
f = json.loads(str(d["info"]))["cuts"][cut]["lens_35mm"] / 36 * W
C, TH = d[f"cam_{cut}"], np.radians(np.arange(0, 360, 3))


def evidence(img, p, L):
    """How much of a thin line of length L leaves p in every direction."""
    r = np.linspace(0.25, 0.95, 24) * L
    u = np.stack([np.cos(TH), np.sin(TH)], 1)
    s = np.stack([-u[:, 1], u[:, 0]], 1)
    best = np.zeros(len(TH))
    for shift in (-4, 0, 4):  # the hand's place is not exact
        at = p + u[:, None] * r[None, :, None] + s[:, None] * shift
        g = [cv2.remap(img, (at + s[:, None] * o)[..., 0].astype(np.float32), (at + s[:, None] * o)[..., 1].astype(np.float32),
                       cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for o in (-5, -1, 0, 1, 5)]
        mid, side = np.stack(g[1:4]), np.stack([g[0], g[4]])
        bright, dark = mid.max(0) - side.max(0), side.min(0) - mid.min(0)
        best = np.maximum(best, np.maximum(np.clip(bright, 0, 35).mean(1), np.clip(dark, 0, 35).mean(1)))
    return best


out = {}
for pid, M in marks.items():
    M = sorted(M)
    ts, K = d[f"body_{pid}_t"], d[f"kp_{pid}"]
    mt = np.array([m[0] for m in M], float)
    a = np.unwrap([np.arctan2(m[2], m[1]) for m in M])
    ln = np.array([np.hypot(m[1], m[2]) for m in M]) * W / 960
    S, pri, Ls = [], [], []
    for t, k in zip(ts, K):
        q = (0.6 * k[29] + 0.4 * k[41] - C[t, :3, 3]) @ C[t, :3, :3]
        p = np.array([-q[0] / q[2] * f + W / 2, q[1] / q[2] * f + H / 2])
        L, th = np.interp(t, mt, ln), np.interp(t, mt, a)
        img = cv2.GaussianBlur(cv2.cvtColor(v[t], cv2.COLOR_RGB2GRAY), (0, 0), 0.8).astype(np.float32)
        S.append(evidence(img, p, max(L, 30)) if -20 < p[0] < W + 20 and -20 < p[1] < H + 20 else np.zeros(len(TH)))
        near = np.abs(t - mt).min()
        pri.append((th, np.radians(12 + 2.5 * min(near, 14))))  # on a marked frame the mark counts, far from any the film does
        Ls.append(L)
    S = np.array(S)
    turn = lambda x: np.abs((x + np.pi) % (2 * np.pi) - np.pi)  # noqa: E731
    U = S / 8.0 - 0.5 * np.array([np.minimum(turn(TH - th) / sg, 4) ** 2 for th, sg in pri])
    T = turn(TH[:, None] - TH[None])
    D, back = U[0], []
    for i in range(1, len(ts)):
        step = -0.5 * (T / (np.radians(9) * (ts[i] - ts[i - 1]) ** 0.7)) ** 2
        x = D[:, None] + np.maximum(step, -12)
        back.append(x.argmax(0))
        D = x.max(0) + U[i]
    j = [int(D.argmax())]
    for b in back[::-1]:
        j.append(int(b[j[-1]]))
    th = np.unwrap(TH[j[::-1]])
    out[pid] = [[int(t), round(float(np.cos(x) * L * 960 / W), 1), round(float(np.sin(x) * L * 960 / W), 1),
                 bool(M[int(np.argmin(np.abs(mt - t)))][3])] for t, x, L in zip(ts, th, Ls)]
    print(pid, "samples", len(ts), "with a clear line", int((S.max(1) > 10).sum()), "median turn from the marks",
          round(float(np.degrees(np.median([turn(x - q[0]) for x, q in zip(th, pri)]))), 1), "deg")
Path(sys.argv[4]).write_text(json.dumps(out), encoding="utf-8")
