"""Everything the stage needs from a film clip, in one command: cuts, people masks, cameras, bodies (local GPU).

  python scripts/stage_measure.py VIDEO WORK_DIR TAG [--width 1280] [--max-people 8]

Stages whose output exists are skipped (delete it to redo). WORK_DIR must be an ASCII path. Writes what
scripts/stage_prep.py reads: WORK_DIR/TAG_shotNN.mp4, TAG_shotNN.masks.npz, body_NN/, shots.npz (with the bodies' scale),
and place0.json: every cut in its own world, people = the tracks that are big enough, to be named and placed.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from mave_pipeline import link_chunks, merge_tracks  # noqa: E402
from vrecon.control.core import encode_mp4, read_video_rgb  # noqa: E402

LOCAL = Path(os.environ["LOCALAPPDATA"]) / "vrecon"


def env(k: str) -> Path:
    return LOCAL / "envs" / k / "Scripts" / "python.exe"


def run(name: str, cmd: list, log: Path, cwd=ROOT) -> None:
    t = time.time()
    with open(log, "w", encoding="utf-8") as f:
        p = subprocess.run([str(c) for c in cmd], cwd=cwd, stdout=f, stderr=subprocess.STDOUT,
                           env=dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8"))
    print(f"{name}: exit {p.returncode}, {time.time() - t:.0f} s", flush=True)
    if p.returncode:
        raise SystemExit(f"stage failed, see {log}")


def join_parts(npz: Path) -> None:
    """One person cut in two by the tracker (chest and legs under two numbers) becomes one track again: whenever both
    are there, one is right above the other."""
    d = dict(np.load(npz))
    m, ids = d["masks"], json.loads(str(d["id_map"]))
    box = {}
    for n in ids:
        for t in range(len(m)):
            ys, xs = np.nonzero(m[t] == int(n))
            if len(ys) > 0.0008 * m[t].size:
                box.setdefault(n, {})[t] = np.percentile(xs, [3, 97]).tolist() + np.percentile(ys, [3, 97]).tolist()
    joined = False
    for a in list(box):
        for b in list(box):
            both = sorted(set(box.get(a, {})) & set(box.get(b, {}))) if int(a) < int(b) else []
            stacked = 0
            for t in both:
                p, q = box[a][t], box[b][t]
                x = min(p[1], q[1]) - max(p[0], q[0])
                y = min(p[3], q[3]) - max(p[2], q[2])
                stacked += x > 0.5 * min(p[1] - p[0], q[1] - q[0]) and abs(y) < 0.3 * min(p[3] - p[2], q[3] - q[2])
            if len(both) >= 8:
                print(ids[a], ids[b], "stacked in", stacked, "of", len(both), "frames", flush=True)
            if len(both) >= 8 and stacked > 0.6 * len(both):
                m[m == int(b)] = int(a)
                ids.pop(b)
                box[a] = {**box.pop(b), **box[a]}
                joined = True
    if joined:
        d["masks"], d["id_map"] = m, np.array(json.dumps(ids))
        np.savez_compressed(npz, **d)


def big_people(npz: Path, most: int) -> list[str]:
    """Tracks that are at some time at least 0.4 % of the picture and stay for a fifth of the cut (or 12 frames)."""
    d = np.load(npz)
    m, ids = d["masks"], json.loads(str(d["id_map"]))
    area = {v: (m == int(k)).mean((1, 2)) for k, v in ids.items()}
    ok = [v for v, a in area.items() if a.max() >= 0.004 and (a > 0.001).sum() >= min(12, 0.2 * len(m))]
    return sorted(ok, key=lambda v: -area[v].sum())[:most]


def people_masks(video: Path, out: Path, d: Path, k: int, chunk: int = 80, overlap: int = 8, prompt: str = "person", kind: str = "people") -> None:
    """People masks (or other movers: prompt, kind), in pieces that are joined again: tracking slows down tenfold when a long
    clip fills 8 GB of VRAM."""
    import cv2
    v = read_video_rgb(video)
    n, h, w = v.shape[:3]
    hs = int(round(h * 480 / w / 2) * 2)
    small = np.stack([cv2.resize(x, (480, hs), interpolation=cv2.INTER_AREA) for x in v])
    parts = []
    for a in [0] + [s for s in range(chunk - overlap, n, chunk - overlap) if s + overlap < n]:
        b, part = min(a + chunk, n), d / f"{kind}{k:02d}_{a:04d}"
        if not part.with_suffix(".npz").exists():
            encode_mp4(small[a:b], part.with_suffix(".mp4"), fps=24)
            run(f"{kind} {k}, frames {a}-{b}", [env("observe"), "gpu/observe/run_sam3.py", part.with_suffix(".mp4"), part.with_suffix(".npz"),
                                                "--movers", prompt, "--max-objects", "4", "--min-present", "0.1", "--max-area", "0.9"],
                part.with_suffix(".log"))
        parts.append((a, b, np.load(part.with_suffix(".npz"))))
    m = np.stack([cv2.resize(x, (w, h), interpolation=cv2.INTER_NEAREST) for x in link_chunks(parts, n, (hs, 480), overlap)])
    m = merge_tracks(m, v)
    np.savez_compressed(out, masks=m, id_map=json.dumps({str(i): f"obs_{i - 1}" for i in range(1, int(m.max()) + 1) if (m == i).any()}),
                        meta=json.dumps({"tool": "sam3.1 chunked"}))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("dir", type=Path)
    ap.add_argument("tag")
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--max-people", type=int, default=8)
    a = ap.parse_args()
    d, g, py = a.dir.resolve(), a.tag, sys.executable
    d.mkdir(parents=True, exist_ok=True)
    if not (d / f"shots_{g}.json").exists():
        run("cuts", [py, "scripts/multishot_cuts.py", a.video, d, g, "--width", a.width], d / "cuts.log")
    n = len(json.loads((d / f"shots_{g}.json").read_text("utf-8"))["shots"])
    for k in range(n):
        v, m, rc = d / f"{g}_shot{k:02d}.mp4", d / f"{g}_shot{k:02d}.masks.npz", d / f"rc_{g}{k:02d}"
        if not m.exists():
            people_masks(v, m, d, k)
            join_parts(m)
        if not (rc / "4rc.npz").exists():
            run(f"camera {k}", [env("4rc"), "inference.py", "--input", rc / "frames", "--save", rc / "4rc.npz"],
                rc / "4rc.log", LOCAL / "src" / "4RC")
    shots = [py, "scripts/stage_shots.py", d, g, d / "body_", d / "shots.npz"]
    if not (d / "place0.json").exists():
        run("lenses", shots, d / "shots.log")  # without bodies: only the lens is used
        z = np.load(d / "shots.npz", allow_pickle=True)
        info, cuts, people = json.loads(str(z["info"]))["shots"], {}, {}
        for k in range(n):
            who = big_people(d / f"{g}_shot{k:02d}.masks.npz", a.max_people)
            N = info[k]["frames"]
            fr = sorted(set(range(0, N, 2 if N < 60 else 3)) | {N - 1})
            if who and not (d / f"body_{k:02d}.done").exists():
                run(f"bodies {k}", [env("body"), "gpu/body/run_sam3dbody.py", d / f"{g}_shot{k:02d}.mp4",
                                    d / f"{g}_shot{k:02d}.masks.npz", d / f"body_{k:02d}", "--focal",
                                    info[k]["lens_35mm"] / 36 * int(z["W"]), "--min-area", "0.0008", "--frames", *fr,
                                    "--labels", *who], d / f"body{k:02d}.log")
                (d / f"body_{k:02d}.done").touch()
            cuts[str(k)] = {"yaw_deg": 0, "xy": [0, 0], "why": "its own world", "people": {w: f"c{k}_{w}" for w in who}}
            people |= {f"c{k}_{w}": {"top": [0.2, 0.2, 0.2], "legs": [0.08, 0.08, 0.1]} for w in who}
        run("shots", shots, d / "shots.log")
        (d / "place0.json").write_text(json.dumps({"cuts": cuts, "people": people}, indent=1), encoding="utf-8")
    print((d / "shots.log").read_text("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
