"""Vehicles of a measured clip: tracked through each cut, parked or driving, placed in the common world.

  python scripts/stage_vehicles.py NAME        (after stage_make.py has measured the clip and built stage.npz)

Per cut whose names of things (Mask2Former, NAME_shotNN.parts.npz) show a car, truck, bus or van on at least MIN_AREA
of a sampled frame: SAM 3 follows every "vehicle" through the cut (NAME_shotNN.cars.npz, as the people are tracked).
A track counts when it lies mostly (MIN_KIND) on pixels named car / truck / bus / van. Its 3D on the 30 sampled frames
is the film's points (4RC depth, as stage_plan.py reads it) inside its mask; analysis/vehicles.py decides parked or
driving, its size, its way and heading. Writes runs/auto/NAME/vehicles.json:
  {"vehicles": [{"id", "cut", "kind", "moving", "why", "size" [w, l, h], "path" [[frame, x, y, z, yaw]], "seen"
  [first, last frame], "rgb"}]}, world axes (the stage's), frames of the cut.
stage_blend.py builds a driving vehicle as an animated car; a parked one is a thing of the floor plan (stage_plan.py
leaves the pixels of driving vehicles out, so a car that drives by leaves no smear of boxes).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from multishot_prep import sampled  # noqa: E402
from vrecon.analysis import vehicles  # noqa: E402
from vrecon.analysis.from_4d import load_4rc  # noqa: E402
from vrecon.control.core import read_video_rgb  # noqa: E402

KINDS = ("car", "truck", "bus", "van")
MIN_AREA, MIN_KIND = 0.002, 0.5


def kind_ids(parts) -> dict[int, str]:
    names = {int(k): v.split(",")[0].strip() for k, v in json.loads(str(parts["id_map"])).items()}
    return {k: v for k, v in names.items() if v in KINDS}


def main() -> int:
    g = sys.argv[1]
    W_, o = Path(os.environ["LOCALAPPDATA"]) / "vrecon/work" / g, ROOT / "runs/auto" / g
    d = np.load(o / "stage.npz")
    info = json.loads(str(d["info"]))
    fps = float(info.get("fps", 24.0))
    shots = json.loads(str(np.load(W_ / "shots.npz", allow_pickle=True)["info"]))["shots"]
    out = []
    for key in sorted(info["cuts"], key=int):
        c = int(key)
        pf = W_ / f"{g}_shot{c:02d}.parts.npz"
        if not pf.exists() or f"cam_{c}" not in d.files:
            continue
        parts = np.load(pf)
        ids = kind_ids(parts)
        area = np.isin(parts["masks"], list(ids)).mean((1, 2)) if ids else np.zeros(1)
        if area.max() < MIN_AREA:
            print(f"cut {c}: no vehicle")
            continue
        video, cars = W_ / f"{g}_shot{c:02d}.mp4", W_ / f"{g}_shot{c:02d}.cars.npz"
        if not cars.exists():
            r = subprocess.run([sys.executable, "-c", "import sys; sys.path[:0]=['scripts']; from pathlib import Path; "
                                "from stage_measure import people_masks; "
                                f"people_masks(Path(r'{video}'), Path(r'{cars}'), Path(r'{W_}'), {c}, prompt='vehicle', kind='cars')"],
                               cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if not cars.exists():
                print(f"cut {c}: vehicle tracking failed\n" + (r.stdout + r.stderr)[-1500:])
                continue
        z = np.load(cars)
        M, tracks = z["masks"], {int(k): v for k, v in json.loads(str(z["id_map"])).items()}
        rgb = read_video_rgb(video)
        n, H, W = rgb.shape[:3]
        fr = sampled(min(n, info["cuts"][key]["frames"]))
        m = load_4rc(W_ / f"rc_{g}{c:02d}/4rc.npz", W, H, fr)
        w2c = np.linalg.inv(m.c2w)
        depth = (np.einsum("nj,nhwj->nhw", w2c[:, 2, :3], m.pts) + w2c[:, 2, 3][:, None, None]) * shots[c]["scale"]
        uv = np.clip(np.round(m.src_uv).astype(int), 0, [W - 1, H - 1])
        C, f = d[f"cam_{c}"][fr], info["cuts"][key]["lens_35mm"] / 36 * W
        ray = np.stack([(m.src_uv[..., 0] - W / 2) / f, -(m.src_uv[..., 1] - H / 2) / f, -np.ones(depth.shape[1:])], -1)
        X = np.einsum("nhwj,nkj->nhwk", ray * depth[..., None], C[:, :3, :3]) + C[:, None, None, :3, 3]
        names = parts["masks"]  # names of things on the sampled frames, in the order of fr
        for tid, label in tracks.items():
            on_all = [t for t in range(len(M)) if (M[t] == tid).any()]
            if not on_all:
                continue
            votes = np.concatenate([names[i][M[t] == tid] for i, t in enumerate(fr) if i < len(names) and t < len(M)] or [np.zeros(0, int)])
            named = float(np.isin(votes, list(ids)).mean()) if len(votes) else 0.0
            if named < MIN_KIND:
                print(f"cut {c} track {label}: not a car by its pixels ({named:.0%}), left out")
                continue
            v = votes[np.isin(votes, list(ids))]
            kind = ids[int(np.bincount(v).argmax())] if len(v) else "car"
            cent, area = [], []
            for t in on_all:
                ys, xs = np.nonzero(M[t] == tid)
                cent.append((xs.mean() / M.shape[2], ys.mean() / M.shape[2]))
                area.append(len(xs))
            for k, piece in enumerate(vehicles.split(on_all, cent, area)):  # the tracker may hand the id to another vehicle
                first, last = on_all[piece[0]], on_all[piece[-1]]
                ts, seen, eyes = [], [], []
                for i, t in enumerate(fr):
                    if not first <= t <= last or t >= len(M):
                        continue
                    P = vehicles.seen_points(X[i][M[t][uv[..., 1], uv[..., 0]] == tid], C[i, :3, 3])
                    if P is not None:
                        ts.append(t), seen.append(P), eyes.append(C[i, :3, 3])
                if len(ts) < 2:
                    continue
                desc = vehicles.describe(np.array(ts), seen, np.array(eyes), fps)
                col = np.median(np.concatenate([rgb[t][M[t] == tid] for t in on_all[piece[0]:piece[-1] + 1:4] or [first]]), 0) / 255.0
                out.append({"id": f"{kind}_{c}_{tid}" + (f"_{k}" if k else ""), "cut": c, "kind": kind, "track": tid, **desc,
                            "seen": [int(first), int(last)], "rgb": [round(float(x), 3) for x in col]})
                print(out[-1]["id"], "driving" if desc["moving"] else "parked", desc["why"], "size", desc["size"])
    (o / "vehicles.json").write_text(json.dumps({"vehicles": out}, indent=1), encoding="utf-8")
    print("vehicles:", o / "vehicles.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
