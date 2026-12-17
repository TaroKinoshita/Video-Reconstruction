"""A film clip in, a Blender scene of separate, editable objects out.

  python scripts/stage_make.py VIDEO NAME [--set SET.py]

1. Measures cuts, people, cameras and bodies (stage_measure.py) and draws the floor plan (stage_plan.py). Steps that are done are skipped.
2. Stops: whoever builds (an LLM) plans from the floor plan and the film, writes evaluation/recipes/NAME/set.py and the wardrobe in place.json.
3. Run again: fits light and colour to the film, builds runs/auto/NAME/scene.blend and compare.mp4 (film | scene), lists what is still wrong. Work files: %LOCALAPPDATA%/vrecon/work/NAME (ASCII).
How to build: docs/AUTO_SCENE.md.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from multishot_prep import sampled  # noqa: E402
from vrecon.control.core import encode_mp4, read_video_rgb  # noqa: E402

BLENDER = os.environ.get("VRECON_BLENDER", r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe")
LOCAL = Path(os.environ["LOCALAPPDATA"]) / "vrecon"
PY = sys.executable


def step(name, done, *cmds):
    if done is not None and Path(done).exists():
        print(f"{name}: done before", flush=True)
        return
    t = time.time()
    for c in cmds:
        r = subprocess.run([str(x) for x in c], cwd=ROOT, env=dict(os.environ, PYTHONUTF8="1"), capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if r.returncode or done is not None and c is cmds[-1] and not Path(done).exists():
            raise SystemExit(f"{name} failed\n" + (r.stdout + r.stderr)[-3000:])
    print(f"{name}: {time.time() - t:.0f} s", flush=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("name")
    ap.add_argument("--set", type=Path)
    a = ap.parse_args()
    d, o, g = LOCAL / "work" / a.name, ROOT / "runs/auto" / a.name, a.name
    o.mkdir(parents=True, exist_ok=True)
    step("measuring", d / "place0.json", [PY, "scripts/stage_measure.py", a.video, d, g])
    n = len(json.loads((d / f"shots_{g}.json").read_text("utf-8"))["shots"])
    for k in range(n):
        step(f"sky {k}", d / f"{g}_shot{k:02d}.sem.npz",
             [LOCAL / "envs/sem/Scripts/python.exe", "gpu/observe/run_mask2former.py", d / f"{g}_shot{k:02d}.mp4", d / f"{g}_shot{k:02d}.sem.npz"])
        t = len(read_video_rgb(d / f"{g}_shot{k:02d}.mp4"))
        step(f"names of things {k}", d / f"{g}_shot{k:02d}.parts.npz",
             [LOCAL / "envs/sem/Scripts/python.exe", "gpu/observe/run_mask2former.py", d / f"{g}_shot{k:02d}.mp4", d / f"{g}_shot{k:02d}.parts.npz",
              "--every", "--frames", *sampled(t)])
    shots_info = json.loads(str(np.load(d / "shots.npz", allow_pickle=True)["info"]))["shots"]
    if not (o / "stage.npz").exists() and not all(x.get("gravity", {}).get("named") for x in shots_info):
        # up once more, now with the names of things (ground, ceiling, walls: analysis/gravity.py); a clip measured
        # before is never redone
        step("up from named ground, ceiling and walls", None, [PY, "scripts/stage_shots.py", d, g, d / "body_", d / "shots.npz"])
    if not (o / "place.json").exists():
        (o / "place.json").write_text((d / "place0.json").read_text("utf-8"), encoding="utf-8")
    prep = [PY, "scripts/stage_prep.py", d / "shots.npz", o / "place.json", d / "body_", d / f"{g}_shot", o / "stage.npz"]
    step("people and cameras", o / "stage.npz", prep)
    for c, cut in json.loads(str(np.load(o / "stage.npz")["info"]))["cuts"].items():  # people moved far to stand on the floor
        for pid, r in cut.get("steady", {}).items():
            if r.get("height_note") and r.get("floor_pull_note") != "check the support":
                print(f"CHECK height | {pid} | {r.get('height_m')} m tall: {r['height_note']}")
            if r.get("floor_pull_note") == "check the support":
                print(f"CHECK feet | {pid} | moved {100 * (r['floor_pull'] - 1):+.0f} % along the camera ray to stand on the floor, "
                      f"{r.get('height_m')} m tall: "
                      "if they stand on something (stairs, a stage) or jump, set \"airborne\" in place.json and build the support")
    step("vehicles", o / "vehicles.json", [PY, "scripts/stage_vehicles.py", g])  # parked or driving; driving ones are animated
    step("floor plan", o / "plan.json", [PY, "scripts/stage_plan.py", g])
    recipe = a.set or ROOT / f"evaluation/recipes/{g}/set.py"
    if not recipe.exists():
        print(f"measured. Now plan and build: read {o / 'plan.png'}, {o / 'plan.json'} and the film, write {recipe} (see docs/AUTO_SCENE.md), run this again")
        return 0
    if not a.set and '"Standard"' in recipe.read_text("utf-8"):  # lamps and colours against the film; delete the file to measure again
        step("light and colour", recipe.with_suffix(".tone.json"), [PY, "scripts/stage_tone.py", g])
    for f in (o / "movie").glob("f*.png"):  # this run's pictures only
        f.unlink()
    step("scene", None, [BLENDER, "-b", "--factory-startup", "-P", ROOT / "src/vrecon/scene/stage_blend.py", "--", o / "stage.npz",
                         recipe.resolve(), o / "scene_built.blend"])
    # people out of the set, off each other, feet on the floor; then limbs out of bodies (people_fix, pose_fix: the
    # MAVE rule "fix, then check again"). scene_built.blend stays as built.
    step("people moved", None, [BLENDER, "-b", "--factory-startup", o / "scene_built.blend", "-P", ROOT / "src/vrecon/scene/people_fix.py",
                                "--", o / "scene_moved.blend"])
    step("poses fixed", None, [BLENDER, "-b", "--factory-startup", o / "scene_moved.blend", "-P", ROOT / "src/vrecon/scene/pose_fix.py",
                               "--", o / "scene.blend"])
    (o / "scene_moved.blend").unlink()
    step("movie", None, [BLENDER, "-b", o / "scene.blend", "-P", ROOT / "src/vrecon/scene/stage_movie.py", "--", o / "movie"])
    F, k, out = sorted((o / "movie").glob("f*.png")), 0, []
    cuts = json.loads(str(np.load(o / "stage.npz")["info"]))["cuts"]
    for c in sorted(cuts, key=int):
        for x in read_video_rgb(d / f"{g}_shot{int(c):02d}.mp4")[:cuts[c]["frames"]]:
            if k < len(F):
                r = cv2.imdecode(np.fromfile(F[k], np.uint8), 1)[:, :, ::-1]
                out.append(np.concatenate([cv2.resize(x, r.shape[1::-1], interpolation=cv2.INTER_AREA), r], 1))
            k += 1
    encode_mp4(np.stack(out), str(o / "compare.mp4"), fps=float(np.load(d / "shots.npz")["fps"]))
    r = subprocess.run([BLENDER, "-b", str(o / "scene.blend"), "-P", str(ROOT / "src/vrecon/scene/stage_check.py"), "--", str(o / "plan.json")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("\n".join(x for x in r.stdout.splitlines() if x.startswith(("CHECK", "LOD", "COVERAGE"))) or "check failed\n" + (r.stdout + r.stderr)[-1500:])
    r = subprocess.run([BLENDER, "-b", str(o / "scene.blend"), "-P", str(ROOT / "src/vrecon/scene/front_check.py"), "--", str(o / "stage.npz"),
                        str(o / "front.json"), str(d / f"{g}_shot")], capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("\n".join(x for x in r.stdout.splitlines() if x.startswith(("CHECK", "FRONT"))) or "front check failed\n" + (r.stdout + r.stderr)[-1500:])
    r = subprocess.run([BLENDER, "-b", "--factory-startup", str(o / "scene.blend"), "-P", str(ROOT / "src/vrecon/scene/people_check.py"), "--",
                        str(o / "people")], capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("\n".join(x for x in r.stdout.splitlines() if x.startswith("CHECK")) or "people: no fault"
          if r.returncode == 0 else "people check failed\n" + (r.stdout + r.stderr)[-1500:])  # feet, bodies through things
    if (o / "front.json").exists():  # film | scene with the cells where a set object hides what the film shows
        subprocess.run([PY, "scripts/stage_front.py", o / "front.json", d / f"{g}_shot", o / "movie", o / "front"], cwd=ROOT)
    (o / "lod").mkdir(exist_ok=True)  # pictures coloured by LOD: did the care go where the film looks?
    subprocess.run([BLENDER, "-b", str(o / "scene.blend"), "-P", str(ROOT / "src/vrecon/scene/lod_view.py"), "--", str(o / "lod.json"), str((o / "lod" / "view").resolve())],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("LOD pictures:", o / "lod")
    print("finished:", o / "compare.mp4")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
