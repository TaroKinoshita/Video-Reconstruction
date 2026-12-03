"""System pre-build before the agent starts (PLAN_v1_1 12.22): what the checks already decide is done by the system.

  python scripts/agent_prebuild.py RUN_DIR

1. Scene type from the segmenter's labels: in a built scene (walls outnumber trunks) the imagined trees, canopies and
   the forest wall (a green curtain in front of the sky and the far houses) are removed.
2. Remove primitives that fail a hard check on their own (video above PHI_HARD, a visible person, sky).
No boxes are added: the backdrop mesh already carries the film's surfaces and colours, and plain boxes covered them
(runs/look/real_blend_prebuilt.jpg).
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


NATURE_TRUNK_SHARE = 0.5  # trunk points / (trunk + wall points) at or above this: a nature scene


def scene_type(ev: dict) -> dict:
    """From the segmenter's labels on the static points (evidence Q_sem): built (walls, maybe ceilings) or nature
    (trunks). The starting parts were made with a forest vocabulary; in a built scene the trees and canopies the
    system imagined outside the view do not belong."""
    from vrecon.agent.evidence import SEM
    sem = ev.get("Q_sem")
    if sem is None:
        return {"type": "unknown"}
    n = {lab: int((sem == k).sum()) for k, lab in enumerate(SEM)}
    share = n["trunk"] / max(n["trunk"] + n["wall"], 1)
    return {"type": "nature" if share >= NATURE_TRUNK_SHARE else "built", "trunk_share": round(share, 3),
            "ceiling_points": n["ceiling"], "counts": n}


def main() -> int:
    s = Session(Path(sys.argv[1]))
    rep = {"removed": []}
    st = scene_type(s.c["ev"])
    rep["scene"] = st
    if st["type"] == "built":
        sc = s.scene()
        drop = sorted(p["name"] for p in sc["primitives"]
                      if p.get("imagined") or p.get("class") in ("canopy", "foliage"))
        if drop:
            s.edit([{"op": "remove", "names": drop}])
            rep["removed_not_built_scene"] = len(drop)
        if sc.get("fixed", {}).get("forest_wall"):
            s.edit([{"op": "fixed", "forest_wall": False}])
            rep["forest_wall_off"] = True
    for _ in range(3):
        bad = hard_failing(s.verify(max_issues=10000))
        bad &= {p["name"] for p in s.scene()["primitives"]}
        if not bad:
            break
        s.edit([{"op": "remove", "names": sorted(bad)}])
        rep["removed"] += sorted(bad)
    res = s.verify(max_issues=10000)
    rep["open_hard_after"] = sum(1 for i in res["issues"] if not i.get("justifiable", True))
    rep["primitives_after"] = len(s.scene()["primitives"])
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
