"""Does measuring help? The same LLM, the same film shot, the same number of renders: with the measured stage, or alone.

  python scripts/stage_bench.py init WORK_DIR TAG OUT_DIR      make OUT_DIR/measured and OUT_DIR/bare from a measured shot
  python scripts/stage_bench.py init-bare VIDEO OUT_DIR         make OUT_DIR/bare only, from a film shot never measured
                                                               (the bare-Claude baseline of the judge clips, docs/EVAL_SET.md)
  python scripts/stage_bench.py render OUT_DIR/measured        (or bare) build set.py and write sheet.jpg; at most ROUNDS
  python scripts/stage_bench.py final OUT_DIR                  film | A | B at the test frames and turned, order hidden (key.json)

Only one Blender runs at a time (the renders of parallel agents wait for each other), at low priority."""
from __future__ import annotations

import json
import os
import random
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
ROUNDS = 6
LOW = getattr(subprocess, "IDLE_PRIORITY_CLASS", 0)


def sh(cmd):
    return subprocess.run([str(c) for c in cmd], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", creationflags=LOW, env=dict(os.environ, PYTHONUTF8="1"))


def init(work: Path, tag: str, out: Path) -> None:
    import cv2
    from vrecon.control.core import read_video_rgb
    v = read_video_rgb(work / f"{tag}_shot00.mp4")
    fr = [int(x) for x in np.linspace(0.04, 0.96, 6) * (len(v) - 1)]
    place = json.loads((work / "place0.json").read_text("utf-8"))
    info = {"work": str(work), "tag": tag, "frames": fr, "n": len(v)}
    for kind in ("measured", "bare"):
        d = out / kind
        (d / "film").mkdir(parents=True, exist_ok=True)
        for t in fr:
            cv2.imencode(".jpg", v[t][:, :, ::-1], [1, 92])[1].tofile(d / "film" / f"f{t:04d}.jpg")
        (d / "info.json").write_text(json.dumps(info), encoding="utf-8")
    (out / "measured/place.json").write_text(json.dumps(place, indent=1), encoding="utf-8")
    z = np.load(work / "shots.npz", allow_pickle=True)
    cam = np.eye(4)
    cam[:3, :3], cam[2, 3] = [[1, 0, 0], [0, 0, -1], [0, 1, 0]], 1.5  # level, looking along +y
    meta = {"cuts": {"0": {"frames": len(v), "lens_35mm": 35.0, "why": "", "person": None, "bodies": {}}}, "people": {},
            "size": [int(z["W"]), int(z["H"])], "fps": float(z["fps"]), "extras": []}
    np.savez_compressed(out / "bare/stage.npz", cam_0=np.repeat(cam[None], len(v), 0), info=np.array(json.dumps(meta)))


def init_bare(video: Path, out: Path) -> None:
    """The bare condition alone: six film frames, a level camera, nothing measured (the film is copied in as src/)."""
    import shutil

    import cv2
    from vrecon.control.core import read_video_rgb
    d = out / "bare"
    (d / "film").mkdir(parents=True, exist_ok=True)
    (d / "src").mkdir(exist_ok=True)
    shutil.copy(video, d / "src" / "clip_shot00.mp4")
    v = read_video_rgb(d / "src" / "clip_shot00.mp4")
    r = sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", d / "src" / "clip_shot00.mp4"])
    a, b = (r.stdout.strip() or "24/1").split("/")
    fr = [int(x) for x in np.linspace(0.04, 0.96, 6) * (len(v) - 1)]
    for t in fr:
        cv2.imencode(".jpg", v[t][:, :, ::-1], [1, 92])[1].tofile(d / "film" / f"f{t:04d}.jpg")
    (d / "info.json").write_text(json.dumps({"work": str(d / "src"), "tag": "clip", "frames": fr, "n": len(v)}), encoding="utf-8")
    cam = np.eye(4)
    cam[:3, :3], cam[2, 3] = [[1, 0, 0], [0, 0, -1], [0, 1, 0]], 1.5
    meta = {"cuts": {"0": {"frames": len(v), "lens_35mm": 35.0, "why": "", "person": None, "bodies": {}}}, "people": {},
            "size": [int(v.shape[2]), int(v.shape[1])], "fps": float(a) / float(b), "extras": []}
    np.savez_compressed(d / "stage.npz", cam_0=np.repeat(cam[None], len(v), 0), info=np.array(json.dumps(meta)))


def render(d: Path) -> int:
    i = json.loads((d / "info.json").read_text("utf-8"))
    log = d / "renders.txt"
    used = len(log.read_text("utf-8").splitlines()) if log.exists() else 0
    if used >= ROUNDS:
        print(f"no renders left ({ROUNDS} used): finish with the set.py you have")
        return 1
    lock = d.parent.parent / "blender.lock"
    while True:
        try:
            lock.mkdir()
            break
        except FileExistsError:
            time.sleep(3)
    try:
        if (d / "place.json").exists():
            r = sh([sys.executable, "scripts/stage_prep.py", Path(i["work"]) / "shots.npz", d / "place.json",
                    Path(i["work"]) / "body_", "x", d / "stage.npz"])
            if r.returncode:
                print(r.stderr[-1500:])
                return 1
        r = sh([sys.executable, "scripts/stage_sheet.py", d / "stage.npz", d / "set.py", d / "scene.blend",
                Path(i["work"]) / f"{i['tag']}_shot", d / "sheet.jpg",
                *[f"0:{t}" + (":35" if k in (1, 4) else "") for k, t in enumerate(i["frames"])]])
    finally:
        lock.rmdir()
    if r.returncode:
        print(r.stdout[-2500:], "\n(this failed build does not count)")
        return 1
    with open(log, "a", encoding="utf-8") as f:
        f.write(time.strftime("%H:%M:%S") + "\n")
    (d / f"set_{used + 1}.py").write_text((d / "set.py").read_text("utf-8"), encoding="utf-8")
    print(f"wrote {d / 'sheet.jpg'} (film | render | render turned by 35 degrees); {ROUNDS - used - 1} renders left")
    return 0


def between(d: Path) -> None:
    """Frames nobody was shown: in the middle between the given ones, from the last rendered set."""
    i = json.loads((d / "info.json").read_text("utf-8"))
    last = max(d.glob("set_*.py"), key=lambda f: int(f.stem[4:]))
    fr = [(a + b) // 2 for a, b in zip(i["frames"], i["frames"][1:])]
    r = sh([sys.executable, "scripts/stage_sheet.py", d / "stage.npz", last, d / "scene_final.blend",
            Path(i["work"]) / f"{i['tag']}_shot", d / "sheet_between.jpg", *[f"0:{t}" for t in fr]])
    if r.returncode:
        raise SystemExit(r.stdout[-2000:])


def final(out: Path) -> None:
    import cv2
    rd = lambda p: cv2.imdecode(np.fromfile(p, np.uint8), 1)  # noqa: E731
    order = random.Random(os.urandom(8)).sample(["measured", "bare"], 2)
    for name in ("sheet", "sheet_between"):
        if name == "sheet_between":
            for k in order:
                between(out / k)
        a, b = (rd(out / k / f"{name}.jpg") for k in order)
        w = a.shape[1] // 3
        cv2.imencode(".jpg", np.concatenate([a[:, :w], a[:, w:2 * w], b[:, w:2 * w]], 1), [1, 90])[1].tofile(
            out / f"blind_{'given' if name == 'sheet' else 'between'}_film_A_B.jpg")
        if name == "sheet":
            h = a.shape[0] // 6
            cv2.imencode(".jpg", np.concatenate([np.concatenate([x[k * h:(k + 1) * h, 2 * w:] for x in (a, b)], 1)
                                                 for k in (1, 4)]), [1, 90])[1].tofile(out / "blind_turned_A_B.jpg")
    (out / "key.json").write_text(json.dumps({"A": order[0], "B": order[1]}), encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1] == "init-bare":
        init_bare(Path(sys.argv[2]), Path(sys.argv[3]))
    elif sys.argv[1] == "init":
        init(Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]))
    elif sys.argv[1] == "render":
        raise SystemExit(render(Path(sys.argv[2]).resolve()))
    else:
        final(Path(sys.argv[2]))
