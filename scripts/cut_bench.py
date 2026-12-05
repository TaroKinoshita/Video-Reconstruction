"""Cut detection against clips with known cuts (scripts/synth_make.py): misses and false cuts per clip.

  python scripts/cut_bench.py DIR [DIR ...] [--search]

DIR holds answer clips (each a folder with clip.mp4 and truth.json). Prints, per clip, the cuts missed and the false
ones (a found cut within 1 frame of a true one counts). --search: try settings of detect_shots_fine and print, per
setting, the total errors; choose settings on one set of clips (dev) and check them on another (held), never on the
same: a number chosen by looking at the clips it is judged on is a per-clip fix.
"""
import itertools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vrecon.control.core import read_video_rgb  # noqa: E402
from vrecon.video import cut_signals, detect_shots_fine  # noqa: E402


def truth_cuts(d: Path) -> list[int]:
    T = json.loads((d / "truth.json").read_text("utf-8"))["cuts"]
    at, out = 0, []
    for t in T[:-1]:
        at += len(t["c2w"])
        out.append(at)
    return out


def errors(found, true):
    miss = [t for t in true if not any(abs(t - f) <= 1 for f in found)]
    false = [f for f in found if not any(abs(t - f) <= 1 for t in true)]
    return miss, false


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    clips = sorted(c for a in args for c in Path(a).glob("*/") if (c / "truth.json").exists() and (c / "clip.mp4").exists())
    data = []
    for c in clips:
        F = read_video_rgb(c / "clip.mp4")
        data.append((c.name, cut_signals(F), truth_cuts(c)))
    if "--search" not in sys.argv:
        tot = 0
        for name, F, true in data:
            s, _ = detect_shots_fine(None, signals=F)
            miss, false = errors([a for a, _ in s][1:], true)
            tot += len(miss) + len(false)
            print(f"{name}: {len(true)} cuts, missed {miss}, false {false}")
        print(f"{len(data)} clips, {sum(len(t) for _, _, t in data)} cuts, errors {tot}")
        return 0
    pre = data
    grid = {"tile_min": [0.0, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5], "soft_form": [99, 0.3, 0.35, 0.4, 0.45, 0.5], "soft_peak": [2.0, 2.5, 3.0, 4.0]}
    res = []
    for tm, sf, sp in itertools.product(*grid.values()):
        if sf == 99 and sp != 2.0:
            continue
        e = 0
        for name, F, true in pre:
            s, _ = detect_shots_fine(None, tile_min=tm, soft_form=sf, soft_peak=sp, signals=F)
            m, f = errors([a for a, _ in s][1:], true)
            e += len(m) + len(f)
        res.append((e, tm, sf, sp))
        print(f"tile_min {tm} soft_form {sf} soft_peak {sp}: errors {e}", flush=True)
    best = min(r[0] for r in res)
    print("fewest errors", best, "with", [r[1:] for r in res if r[0] == best])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
