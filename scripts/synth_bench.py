"""Test bench for placing cuts: every known scene -> test clip -> measure -> place -> score, one table.

  python scripts/synth_bench.py NAME=SCENE.blend[@SEED] [...] [--refine]   (SEED: another set of cameras in the same place)

Each place gets runs/synth/NAME/ (clip, truth, logs, score pictures). Steps already done are skipped (never redone),
so adding a place and running again only does the new work. Prints and writes runs/synth/bench.md: one row per place.
Settings are judged on all places together, never tuned to one.
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]


def run(cmd, log: Path | None = None) -> str:
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=ROOT)
    out = r.stdout + r.stderr
    if log:
        log.write_text(out, encoding="utf-8")
    if r.returncode:
        raise SystemExit(f"failed: {' '.join(map(str, cmd))}\n{out[-1500:]}")
    return r.stdout


def place(name: str, scene: str, refine: bool, seed: str = "1") -> dict:
    O = ROOT / "runs/synth" / name
    tag = "syn" + name.replace("_", "")  # F062_a -> synF062a
    W = Path(os.environ["LOCALAPPDATA"]) / "vrecon/work" / tag
    if not (O / "clip.mp4").exists():
        run(PY + ["scripts/synth_make.py", scene, O, "--frames", "24", "--seed", seed])  # short cuts: measuring takes about 1 min per frame
    if not (W / "shots.npz").exists():
        run(PY + ["scripts/stage_measure.py", O / "clip.mp4", W, tag], O / "measure.log")
    if not (O / "place.json").exists():
        run(PY + ["scripts/stage_place.py", W, tag, W / "shots.npz", O / "place.json", "--body"], O / "place.log")
    P = O / "place.json"
    if list(W.glob(f"{tag}_shot*.parts.npz")):  # cuts the people could not size: size from shared things
        if not (O / "place_things.json").exists():
            run(PY + ["scripts/stage_place_things.py", W, tag, W / "shots.npz", P, O / "place_things.json"], O / "things.log")
        P = O / "place_things.json"
    if refine:
        if not (O / "place_refined.json").exists():
            run(PY + ["scripts/stage_place_refine.py", W / "shots.npz", P, O / "place_refined.json"])
        P = O / "place_refined.json"
    s = run(PY + ["scripts/synth_score.py", O / "truth.json", W / "shots.npz", P, O / f"score_{P.stem}.png"])
    found = re.search(r"cuts found (\d+ of \d+)", s)
    m = re.search(r"size ([\d.]+) x.*?all: ([\d.]+) m, (\d+) deg", s, re.S)
    worst = max((float(x) for x in re.findall(r"cameras ([\d.]+) m off", s)), default=float("nan"))
    return {"name": name, "size": m.group(1), "pos": m.group(2), "worst": f"{worst:.2f}", "view": m.group(3), "found": found.group(1) if found else "?"} if m else {"name": name, "error": s[-300:]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("places", nargs="+")
    ap.add_argument("--refine", action="store_true")
    a = ap.parse_args()
    rows = ["| place | cuts found | size vs truth | cameras off (median m) | worst cut (m) | view off (deg) |", "|---|---|---|---|---|---|"]
    for p in a.places:
        name, scene = p.split("=", 1)
        scene, _, seed = scene.partition("@")
        try:
            r = place(name, scene, a.refine, seed or "1")
        except SystemExit as e:  # one place failing does not stop the others
            r = {"name": name, "error": str(e).splitlines()[-1][:120]}
        rows.append(f"| {name} | {r['found']} | {r['size']} | {r['pos']} | {r['worst']} | {r['view']} |" if "size" in r else f"| {name} | {r['error']} | | | |")
        print(rows[-1], flush=True)
    (ROOT / "runs/synth/bench.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print("\n".join(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
