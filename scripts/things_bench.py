"""Does stage_place_things.py put a wrongly sized cut right? Test on placed answer clips.

  python scripts/things_bench.py NAME [NAME ...]     (runs/synth/NAME/place.json, work dir synNAME)

For every cut and every wrong factor (0.6, 0.75, 1.4, 1.8): all other cuts count as sized by people, this one takes the
wrong size, then stage_place_things.py runs. Scored against the truth (placed camera height / true camera height; the
people's sizes themselves are up to 30 % off): right = within 12 % of the truth after, better = nearer than before,
kept = not changed, WORSE = changed and farther from the truth.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
WRONG = (0.6, 0.75, 1.4, 1.8)


def main() -> int:
    rows = []
    for name in sys.argv[1:]:
        tag = "syn" + name.replace("_", "")
        W = Path(os.environ["LOCALAPPDATA"]) / "vrecon/work" / tag
        base = json.loads((ROOT / "runs/synth" / name / "place.json").read_text("utf-8"))
        S = np.load(W / "shots.npz", allow_pickle=True)
        truth = json.loads((ROOT / "runs/synth" / name / "truth.json").read_text("utf-8"))["cuts"]
        # how far each placed cut's size is from the truth: placed camera height / true camera height (floor at 0)
        off0 = {k: np.median(S[f"s{k}_cam"][:, 2, 3]) * v.get("scale", 1.0) / np.median(np.array(truth[int(k)]["c2w"])[:, 2, 3])
                for k, v in base["cuts"].items()}
        for k in base["cuts"]:
            for f in WRONG:
                p = json.loads(json.dumps(base))
                for j, v in p["cuts"].items():
                    v["size_from"] = "people" if j != k else "DA3"
                p["cuts"][k]["scale"] = base["cuts"][k].get("scale", 1.0) * f
                with tempfile.TemporaryDirectory() as d:
                    i, o = Path(d) / "in.json", Path(d) / "out.json"
                    i.write_text(json.dumps(p), encoding="utf-8")
                    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "scripts/stage_place_things.py"), str(W), tag,
                                        str(W / "shots.npz"), str(i), str(o)], capture_output=True, text=True, encoding="utf-8")
                    if r.returncode:
                        print(r.stderr[-800:])
                        return 1
                    got = json.loads(o.read_text("utf-8"))["cuts"][k]
                was = off0[k] * f  # size vs truth before and after
                now = off0[k] * got["scale"] / base["cuts"][k].get("scale", 1.0)
                how = got.get("size_from")
                res = ("kept" if how not in ("things", "usual sizes") else "right" if abs(np.log(now)) < np.log(1.12) else
                       "better" if abs(np.log(now)) < abs(np.log(was)) else "WORSE")
                rows.append((name, k, f, f"x{was:.2f} -> x{now:.2f} of truth", res, (re.findall(rf"cut {k}: [^\n]*", r.stdout) or [""])[-1]))
                print(*rows[-1], sep=" | ", flush=True)
    for res in ("right", "better", "kept", "WORSE"):
        print(res, sum(r[4] == res for r in rows), "of", len(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
