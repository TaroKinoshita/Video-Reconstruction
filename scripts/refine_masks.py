"""Sharper film outlines of things: the plan's masks (Mask2Former, attention/masks.npz) often cover only part of a
thing (a curtain's shadowed folds, a plant's outer leaves). Fitting objects to such outlines shrinks them. This seeds
SAM 3.1 with points deep inside each thing's Mask2Former outline and lets SAM's tracker find the whole thing through
the cut, then writes the same grid format with SAM's outlines.

    python scripts/refine_masks.py NAME [--batch 4]

Reads runs/auto/NAME/attention/masks.npz, runs/auto/NAME/stage.npz (cut lengths), work/NAME_shotCC.mp4.
Runs gpu/observe/run_sam3_points.py in the observe env (SAM 3.1 already on disk; no new download).
Writes runs/auto/NAME/attention/masks_sam.npz (same keys as masks.npz) and masks_sam_<frame>.png (old | new).

Guards, per thing and frame: SAM's outline is used only if it holds at least KEEP of the Mask2Former points of that
thing (it grew around the seed, it did not jump to something else) and is at most GROW times as large; otherwise the
Mask2Former outline stays. Things are written smallest first, so a small thing in front keeps its place.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vrecon.control.core import encode_mp4, read_video_rgb  # noqa: E402

KEEP, GROW, MIN_PTS, SEEDS = 0.6, 4.0, 20, 3
LOCAL = Path(os.environ["LOCALAPPDATA"]) / "vrecon"


def seeds_of(mask: np.ndarray, uv: np.ndarray, sx: float, sy: float) -> list[list[float]]:
    """SEEDS points deepest inside mask (grid), in video pixels."""
    d = cv2.distanceTransform(np.pad(mask, 1).astype(np.uint8), cv2.DIST_L2, 3)[1:-1, 1:-1]
    order = np.argsort(-d.ravel())
    pts, taken = [], []
    for n in order:
        i, j = divmod(int(n), mask.shape[1])
        if d[i, j] < 1:
            break
        if all(abs(i - a) + abs(j - b) > 6 for a, b in taken):
            taken.append((i, j))
            pts.append([float(uv[i, j, 0] * sx), float(uv[i, j, 1] * sy)])
        if len(pts) == SEEDS:
            break
    return pts


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--batch", type=int, default=4)
    a = ap.parse_args()
    g = a.name
    att = ROOT / f"runs/auto/{g}/attention"
    M = np.load(att / "masks.npz")
    lab, FR, UV, ids = M["lab"].astype(int), M["frame"], M["uv"], M["ids"]
    FW, FH = [int(x) for x in M["size"]]
    info = json.loads(str(np.load(ROOT / f"runs/auto/{g}/stage.npz")["info"]))["cuts"]
    start, s = {}, 0
    for k in sorted(info, key=int):
        start[int(k)], s = s, s + info[k]["frames"]
    new = lab.copy()
    report = {}
    tmp = LOCAL / "work" / g / "refine"
    tmp.mkdir(parents=True, exist_ok=True)
    for c in sorted(start):
        n = info[str(c)]["frames"]
        ks = [k for k in range(len(FR)) if start[c] <= FR[k] < start[c] + n]
        if not ks:
            continue
        # only the sampled frames, as a short clip: SAM tracks 30 frames instead of the whole cut (7 s a frame)
        video = tmp / f"sampled_{c}.mp4"
        V = read_video_rgb(LOCAL / "work" / g / f"{g}_shot{c:02d}.mp4")
        V = V[[min(int(FR[k] - start[c]), len(V) - 1) for k in ks]]
        vh, vw = V.shape[1:3]
        if not video.exists():
            encode_mp4(V, video, fps=24)
        sx, sy = vw / FW, vh / FH
        things = [t for t in np.unique(lab[ks]) if t > 0]
        seeds = {}
        for t in things:
            ss = []
            for k in ks:
                m = lab[k] == t
                if m.sum() >= MIN_PTS:
                    p = seeds_of(m, UV[k], sx, sy)
                    if p:
                        ss.append({"frame": ks.index(k), "points": p})
            if ss:
                seeds[int(t)] = ss
        order = sorted(seeds, key=lambda t: (lab[ks] == t).sum())  # smallest first
        sam = {}  # thing -> bool [len(ks), gridH, gridW]
        for b in range(0, len(order), a.batch):
            part = order[b:b + a.batch]
            sf, of = tmp / f"seeds_{c}_{b}.json", tmp / f"sam_{c}_{b}.npz"
            if not of.exists():  # resume: a finished batch is kept
                sf.write_text(json.dumps({"objects": {str(t): seeds[t] for t in part}}), encoding="utf-8")
                subprocess.run([str(LOCAL / "envs/observe/Scripts/python.exe"), str(ROOT / "gpu/observe/run_sam3_points.py"),
                                str(video), str(sf), str(of), "--max-objects", str(a.batch)], check=True, encoding="utf-8")
            R = np.load(of)
            idm = {int(k): int(v.removeprefix("pt_")) for k, v in json.loads(str(R["id_map"])).items()}
            vm = R["masks"]
            for oid, t in idm.items():
                grid = []
                for k in ks:
                    f = min(ks.index(k), len(vm) - 1)
                    u = np.clip(np.round(UV[k][..., 0] * sx).astype(int), 0, vw - 1)
                    v = np.clip(np.round(UV[k][..., 1] * sy).astype(int), 0, vh - 1)
                    grid.append(vm[f][v, u] == oid)
                sam[t] = np.stack(grid)
        for t in order:
            used = 0
            for n_, k in enumerate(ks):
                old, s_ = lab[k] == t, sam[t][n_]
                if old.sum() < MIN_PTS or not s_.any():
                    continue
                if (s_ & old).sum() >= KEEP * old.sum() and s_.sum() <= GROW * old.sum():
                    new[k][old & ~s_ & (new[k] == t)] = 0
                    smaller = order[: order.index(t)]  # already written: they keep their points
                    new[k][s_ & ~np.isin(new[k], smaller)] = t
                    used += 1
            report[str(ids[t - 1])] = f"SAM outline used in {used} frames"
    np.savez_compressed(att / "masks_sam.npz", frame=FR, lab=new.astype(np.int16), uv=UV, size=M["size"], ids=ids)
    rng = np.random.RandomState(0)
    col = rng.randint(40, 255, (len(ids) + 2, 3)).astype(np.uint8)
    col[0] = 0
    for k in np.linspace(0, len(FR) - 1, 3).round().astype(int):
        side = [col[lab[k]], col[new[k]]]
        cv2.imencode(".png", np.concatenate(side, 1))[1].tofile(str(att / f"masks_sam_{int(FR[k])}.png"))
    (att / "masks_sam.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
