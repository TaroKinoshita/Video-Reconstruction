"""System pre-build before the agent starts (PLAN_v1_1 12.22): what the checks already decide is done by the system.

  python scripts/agent_prebuild.py RUN_DIR

1. Remove primitives that fail a hard check on their own (in front of the observed surface on more than PHI_HARD of
   their pixels, in front of a visible person, on sky). Repeated until none is left (removing one can change none of
   the others, but the loop is cheap and safe).
2. Add the build hint of every must-build coverage issue (a box that passes the hard checks on its own) as a
   primitive named Auto_<class>_NN.
3. Verify again; any added box that now fails a hard check (together with the scene) is removed.
Everything goes through Session.edit, so each step is a revision the agent (and a human) can see and undo.
Prints a summary as JSON.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vrecon.agent.session import Session  # noqa: E402

HARD = ("video:hides_person:", "video:in_sky:")


def hard_failing(res: dict) -> set[str]:
    out = set()
    for i in res["issues"]:
        if i.get("justifiable", True) or not i.get("primitive"):
            continue
        if i["id"].startswith(HARD) or i["id"].startswith("video:"):
            out.add(i["primitive"])
    return out


def main() -> int:
    s = Session(Path(sys.argv[1]))
    rep = {"removed": [], "added": [], "dropped_after_adding": []}
    for _ in range(3):
        bad = hard_failing(s.verify(max_issues=10000))
        bad &= {p["name"] for p in s.scene()["primitives"]}
        if not bad:
            break
        s.edit([{"op": "remove", "names": sorted(bad)}])
        rep["removed"] += sorted(bad)
    res = s.verify(max_issues=10000)
    adds = []
    for n, i in enumerate(i for i in res["issues"] if i["id"].startswith("coverage") and i.get("build_hint")
                          and not i.get("justifiable", True)):
        cls = {"support": "ground", "vertical": "wall", "ceiling": "ceiling"}.get(i.get("class"), "prop")
        h = i["build_hint"]
        adds.append({"name": f"Auto_{cls}_{n:02d}", "type": "box", "center": h["center"], "size": h["size"],
                     "rotation": h["rotation"], "class": cls, "colour": [0.55, 0.52, 0.48], "imagined": False})
    if adds:
        r = s.edit([{"op": "add", "primitives": adds}])
        if r.get("applied"):
            rep["added"] = [p["name"] for p in adds]
        else:
            rep["add_problems"] = r.get("problems")
    bad = hard_failing(s.verify(max_issues=10000)) & set(rep["added"])
    if bad:
        s.edit([{"op": "remove", "names": sorted(bad)}])
        rep["dropped_after_adding"] = sorted(bad)
    res = s.verify(max_issues=10000)
    rep["open_hard_after"] = sum(1 for i in res["issues"] if not i.get("justifiable", True))
    rep["primitives_after"] = len(s.scene()["primitives"])
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
