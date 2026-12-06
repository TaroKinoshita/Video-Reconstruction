"""Phase 3, step 2: from the guess (unseen/guess.json) to what may be built on each unseen side, and how finely.

  python scripts/unseen_plan.py NAME

Blind checks on a known house (docs/PHASE3_UNSEEN.md) found the guess's style, materials, light and big room features
always right, but the things on a side with no clue in the film were "the usual things" and often wrong. So how much
is built follows how sure the guess is, side by side:
  high    things as guessed, normal LOD from their size
  medium  big things only (anything 1 m or more), plain forms, LOD 2; no small things
  low     the room only: walls, floor, ceiling, openings and light continued in the film's style, at most one or two
          big plain blocks where the layout needs them (LOD 3); no small things, no pictures or decor
The layout (open or closed) is built at its own sureness: a side whose layout is low is closed by a plain wall at the
guessed distance, never opened into an invented room. Writes unseen/build.json and unseen/build.md for the builder.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES = {
    "high": {"lod": 1, "things": "as guessed", "min_size_m": 0.0},
    "medium": {"lod": 2, "things": "big things only, plain forms", "min_size_m": 1.0},
    "low": {"lod": 3, "things": "room only: walls, floor, ceiling, openings, light; at most two big plain blocks", "min_size_m": 1.0, "max_things": 2},
}


def biggest(text: str) -> float:
    """Largest size in m named in a guessed thing: from "2.4 x 0.9 x 0.8" groups, else from "1.6 m wide/tall/long/high",
    else "N m" before any distance word; 0 when none (then it counts as small)."""
    g = re.findall(r"\d+(?:\.\d+)?(?:\s*x\s*\d+(?:\.\d+)?)+", text)
    if g:
        return max(float(x) for grp in g for x in re.findall(r"\d+(?:\.\d+)?", grp))
    d = re.findall(r"(\d+(?:\.\d+)?)\s*m\s*(?:wide|tall|long|high)", text)
    if d:
        return max(float(x) for x in d)
    head = re.split(r"about|away|from|distance|-\s*\d", text)[0]
    d = re.findall(r"(\d+(?:\.\d+)?)\s*m\b", head)
    return max((float(x) for x in d), default=0.0)


def plan(guess: dict) -> dict:
    out = {"style": guess.get("style", {}), "light": guess.get("light", {}), "sides": {}}
    lay = guess.get("layout", {})
    for side, g in guess.get("sides", {}).items():
        sure = g.get("how_sure", "low").split("|")[0].strip().lower()
        sure = sure if sure in RULES else "low"
        r = RULES[sure]
        keep = [t for t in g.get("likely", []) if biggest(t) >= r["min_size_m"]]
        if "max_things" in r:
            keep = sorted(keep, key=biggest, reverse=True)[: r["max_things"]]
        L = lay.get(side, {})
        lsure = str(L.get("how_sure", sure)).split("|")[0].strip().lower()
        shell = L.get("open_or_closed", "")
        if lsure == "low" or (not shell and sure == "low"):
            shell = "closed by a plain wall at the guessed distance (layout unsure: no invented room)"
        out["sides"][side] = {"how_sure": sure, "lod": r["lod"], "build": r["things"], "shell": shell, "things": keep,
                              "dropped": [t for t in g.get("likely", []) if t not in keep]}
    out["do_not"] = guess.get("do_not", [])
    return out


def main() -> int:
    name = sys.argv[1]
    u = ROOT / "runs/auto" / name / "unseen"
    p = plan(json.loads((u / "guess.json").read_text("utf-8")))
    (u / "build.json").write_text(json.dumps(p, indent=1, ensure_ascii=False), encoding="utf-8")
    lines = [f"# Build the unseen sides of {name}", "", "Style and light as the film (guess.json). Per side:"]
    for s, v in p["sides"].items():
        lines += [f"## {s}: sure {v['how_sure']}, LOD {v['lod']} ({v['build']})", f"- shell: {v['shell']}"]
        lines += [f"- build: {t}" for t in v["things"]] + [f"- not built (too unsure or small): {t}" for t in v["dropped"]]
    lines += ["", "Never: " + "; ".join(p["do_not"])]
    (u / "build.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
