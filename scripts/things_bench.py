"""Does stage_place_things.py put a wrongly sized cut right? Test on placed answer clips.

  python scripts/things_bench.py NAME [NAME ...]     (runs/synth/NAME/place.json, work dir synNAME)

For every cut and every wrong factor (0.6, 0.75, 1.4, 1.8): all other cuts count as sized by people, this one takes the
wrong size, then stage_place_things.py runs. Right when the size comes back within 10 % of the placed size; "kept" when
the cut did not find enough shared things (it then stays wrong, as before: no harm). Wrong = a changed size still off.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WRONG = (0.6, 0.75, 1.4, 1.8)


def main() -> int:
    rows = []
    for name in sys.argv[1:]:
        tag = "syn" + name.replace("_", "")
        W = Path(os.environ["LOCALAPPDATA"]) / "vrecon/work" / tag
        base = json.loads((ROOT / "runs/synth" / name / "place.json").read_text("utf-8"))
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
                back = got["scale"] / base["cuts"][k].get("scale", 1.0)
                res = "kept" if got.get("size_from") != "things" else ("right" if abs(back - 1) < 0.1 else "WRONG")
                rows.append((name, k, f, round(back, 2), res, (re.findall(rf"cut {k}: [^\n]*", r.stdout) or [""])[-1]))
                print(*rows[-1], sep=" | ", flush=True)
    for res in ("right", "kept", "WRONG"):
        print(res, sum(r[4] == res for r in rows), "of", len(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
