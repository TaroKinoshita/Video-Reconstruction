"""The floor plan that comes before building: what the film shows, where it stands, how much it matters.

  python scripts/stage_plan.py NAME [--cut 0] [--origin X Y]   (after stage_make.py has measured the clip)

Writes runs/auto/NAME/plan.json (things in the place's own axes: x along the walls, so that boxes stay straight) and
plan.png (from above, 1 m grid, people's ways in red). --origin: world point that becomes 0,0. Whoever builds the set reads both, looks at
the film, and writes SET.py: h.origin(origin, yaw_deg) with the numbers of plan.json.
"""
import argparse
import json
import os
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from multishot_prep import sampled  # noqa: E402
from vrecon.analysis import auto_set, plan_set  # noqa: E402
from vrecon.analysis.from_4d import load_4rc  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--cut", type=int, default=0)
    ap.add_argument("--origin", type=float, nargs=2)
    a = ap.parse_args()
    g, c, W_ = a.name, a.cut, Path(os.environ["LOCALAPPDATA"]) / "vrecon/work" / a.name
    d = np.load(ROOT / f"runs/auto/{g}/stage.npz")
    q = json.loads(str(d["info"]))["cuts"][str(c)]
    p = np.load(W_ / f"{g}_shot{c:02d}.parts.npz")
    names, M = {int(k): v for k, v in json.loads(str(p["id_map"])).items()}, p["masks"]
    H, W = M.shape[1:]
    fr = sampled(q["frames"])
    m = load_4rc(W_ / f"rc_{g}{c:02d}/4rc.npz", W, H, fr)
    w2c = np.linalg.inv(m.c2w)
    z = np.einsum("nj,nhwj->nhw", w2c[:, 2, :3], m.pts) + w2c[:, 2, 3][:, None, None]
    z = z * json.loads(str(np.load(W_ / "shots.npz", allow_pickle=True)["info"]))["shots"][c]["scale"]
    uv = np.clip(np.round(m.src_uv).astype(int), 0, [W - 1, H - 1])
    L, C, f = M[:, uv[..., 1], uv[..., 0]].astype(int), d[f"cam_{c}"][fr], q["lens_35mm"] / 36 * W
    ray = np.stack([(m.src_uv[..., 0] - W / 2) / f, -(m.src_uv[..., 1] - H / 2) / f, -np.ones(z.shape[1:])], -1)
    X = np.einsum("nhwj,nkj->nhwk", ray * z[..., None], C[:, :3, :3]) + C[:, None, None, :3, 3]
    cut = np.stack([auto_set.jumps((1 / np.maximum(s, 0.05)).astype(np.float32)) for s in z])
    which = lambda *w: np.isin(L, [k for k, v in names.items() if v.split(",")[0].strip() in w]) & ~cut
    wall = X[which("wall", "building")][::17]
    wall = wall[(wall[:, 2] > 0.3) & (wall[:, 2] < 3)][:, :2]

    def sharp(deg):  # walls seen end-on are thin lines: few places, many points
        r = np.radians(deg)
        s = wall @ np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]])
        return sum((np.bincount(np.round((s[:, i] - s[:, i].min()) / 0.06).astype(int)).astype(float) ** 2).sum() for i in (0, 1))
    yaw = float(max(np.arange(-45, 45, 1.0), key=sharp)) if len(wall) > 50 else 0.0
    o = np.array(a.origin or [0.0, 0.0])
    r = np.radians(yaw)
    R = np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]])  # world row vectors -> the place's axes
    Y = X.copy()
    Y[..., :2] = (X[..., :2] - o) @ R
    ways = [(d[f"kp_{b}"][:, 9, :2] - o) @ R for b in q["bodies"]]
    people = np.concatenate([np.c_[w, np.full(len(w), 0.9)] for w in ways]) if ways else None
    eye = (C[:, :2, 3] - o) @ R
    plan = plan_set.things(Y, L, cut, names, np.c_[eye, C[:, 2, 3]], people)
    for t in plan:
        t.pop("frames")
    out = ROOT / f"runs/auto/{g}"
    (out / "plan.json").write_text(json.dumps({"origin": o.tolist(), "yaw_deg": yaw, "camera": np.c_[eye, C[:, 2, 3]][[0, -1]].round(2).tolist(),
                                               "things": plan}, indent=1), encoding="utf-8")
    keep = (Y[..., 2] > -0.5) & (Y[..., 2] < 2.6) & ~cut
    lo, hi = np.percentile(Y[keep][:, :2], [1, 99], axis=0)
    lo, hi = np.floor(np.minimum(lo, eye.min(0)) - 0.5).astype(int), np.ceil(np.maximum(hi, eye.max(0)) + 0.5).astype(int)
    S = int(1100 / max(hi - lo))
    im = np.full(((hi[1] - lo[1]) * S, (hi[0] - lo[0]) * S, 3), 25, np.uint8)
    at = lambda P: np.stack([(P[:, 0] - lo[0]) * S, (hi[1] - P[:, 1]) * S], 1).astype(int)
    rng, todo = np.random.default_rng(3), []
    for k in np.unique(L):
        n = names.get(int(k), "").split(",")[0].strip()
        if n in ("", "person", "ceiling", "sky"):
            continue
        u = at(Y[(L == k) & keep])
        u = u[((u >= 0) & (u < im.shape[1::-1])).all(1)]
        hit = np.zeros(im.shape[:2], int)
        np.add.at(hit, (u[:, 1], u[:, 0]), 1)
        on = hit > 3
        im[on] = (170, 170, 170) if n == "wall" else (70, 70, 40) if n == "floor" else rng.integers(60, 255, 3)
        if on.sum() > 150:
            todo.append((n, np.median(np.argwhere(on), 0)[::-1].astype(int)))
    for i in range(lo[0], hi[0]):
        cv2.line(im, ((i - lo[0]) * S, 0), ((i - lo[0]) * S, im.shape[0]), (60, 60, 60), 1)
        cv2.putText(im, str(i), ((i - lo[0]) * S + 2, im.shape[0] - 4), 0, 0.45, (255, 255, 255), 1)
    for i in range(lo[1], hi[1]):
        cv2.line(im, (0, (hi[1] - i) * S), (im.shape[1], (hi[1] - i) * S), (60, 60, 60), 1)
        cv2.putText(im, str(i), (2, (hi[1] - i) * S - 3), 0, 0.45, (255, 255, 255), 1)
    for w in ways:
        for u in at(w):
            cv2.circle(im, tuple(map(int, u)), 2, (0, 0, 255), -1)
    cv2.circle(im, tuple(map(int, at(eye[:1])[0])), 6, (0, 255, 255), -1)
    for n, u in todo:
        cv2.putText(im, n, tuple(map(int, u)), 0, 0.5, (255, 255, 255), 1)
    cv2.imencode(".png", im)[1].tofile(out / "plan.png")
    print("yaw", yaw, "camera", eye[0].round(2))
    for t in plan:
        print(t["importance"], t["id"], "at", t["at"], "size", t["size_m"], "share", t["share"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
