"""Experiment 1 table: per-shot MAVEBench totals for each variant (agent repeats averaged, their spread kept), the
per-shot difference between variants and a 95 % bootstrap interval over shots. Reads the evaluator's summary.json.

  python scripts/exp1_table.py SUMMARY.json [MORE.json ...] [--pairs ...] [--runs WORK PREFIX]

Two aggregations, reported under separate names (they differ when a metric is missing on some shots; in
experiment 1 RRA/RTA exist on 2 of 10 shots, which moves the totals by about 2.6):
- "evaluator total": as the evaluator's summary (`score`): each metric averaged over the shots where it exists,
  then 100 x mean(camera, depth, people); agent repeats averaged. Use this next to published numbers.
- "per-shot total": the total per shot, then averaged; used for the paired per-shot differences.
--runs WORK PREFIX also counts the agent runs' end states (WORK/<shot>/<PREFIX>_<variant>_r<k>/final.json).

Method names: b_noagent, b_agent_system_r1..r3, b_agent_empty_r1..r3 (repeats grouped by the part before _r).
Total per shot as code/eval/score.py: 100 x mean(camera, depth, people).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np

TAU_ORE = 0.168


def total(r: dict) -> float:
    c = r["camera"]
    cam = [1 - min(1, c["ORE"] / TAU_ORE)] + [c[k] for k in ("RRA@15", "RTA@15") if c.get(k) is not None]
    p = r["people"]
    return 100 * (np.mean(cam) + (r["depth"].get("ordinal") or 0) + (p["HOTA"] + p["J"]) / 2) / 3


def end_states(work: Path, prefix: str, shots: list) -> None:
    """Submitted = final.json exists. Not submitted: rounds and the agent's own stop reason (its words, not a
    checked cause)."""
    rows: dict = {}
    for s in shots:
        for d in sorted(x for x in (work / s).glob(f"{prefix}_*_r*") if x.is_dir() and re.search(r"_r\d+$", x.name)):
            v = re.sub(r"_r\d+$", "", d.name[len(prefix) + 1:])
            ok = (d / "final.json").exists()
            rows.setdefault(v, {"submitted": 0, "not": []})
            if ok:
                rows[v]["submitted"] += 1
            else:
                summ = d / "agent_summary.json"
                why = json.loads(summ.read_text(encoding="utf-8")).get("why", "?") if summ.exists() else "no summary"
                rows[v]["not"].append(f"{s} {d.name[-2:]} ({why})")
    print("| variant | submitted | not submitted | runs not submitted |")
    print("|---|---|---|---|")
    for v, r in rows.items():
        print(f"| {v} | {r['submitted']} | {len(r['not'])} | {', '.join(r['not'])} |")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("summary", nargs="+", help="one or more evaluator summary.json (merged; e.g. exp1 + a control)")
    ap.add_argument("--pairs", nargs="*", default=["b_agent_system:b_noagent", "b_agent_empty:b_noagent",
                                                   "b_agent_system:b_agent_empty"])
    ap.add_argument("--runs", nargs=2, metavar=("WORK", "PREFIX"))
    a = ap.parse_args()
    d = {"per_clip": [], "score": {}}
    for f in a.summary:
        x = json.load(open(f, encoding="utf-8"))
        d["per_clip"] += x["per_clip"]
        d["score"].update(x.get("score", {}))
    per: dict = {}
    for r in d["per_clip"]:
        g = re.sub(r"_r\d+$", "", r["method"])
        per.setdefault(g, {}).setdefault(r["code"], []).append(total(r))
    shots = sorted({s for v in per.values() for s in v})
    print("| variant | " + " | ".join(shots) + " | mean | repeat spread (mean of per-shot sd) |")
    print("|---" * (len(shots) + 3) + "|")
    for g, v in per.items():
        means = [np.mean(v[s]) if s in v else np.nan for s in shots]
        sd = np.nanmean([np.std(v[s], ddof=1) if len(v.get(s, [])) > 1 else np.nan for s in shots]) \
            if any(len(v.get(s, [])) > 1 for s in shots) else float("nan")
        print(f"| {g} | " + " | ".join(f"{m:.1f}" for m in means) + f" | {np.nanmean(means):.1f} | {sd:.1f} |")
    print()
    print("| variant | evaluator total (repeats averaged) | per-shot total mean |")
    print("|---|---|---|")
    ev: dict = {}
    for m, sc in d.get("score", {}).items():
        ev.setdefault(re.sub(r"_r\d+$", "", m), []).append(sc["total"])
    for g, v in per.items():
        means = [np.mean(v[s]) for s in shots if s in v]
        e = f"{np.mean(ev[g]):.2f}" if g in ev else "-"
        print(f"| {g} | {e} | {np.mean(means):.2f} |")
    if a.runs:
        print()
        end_states(Path(a.runs[0]), a.runs[1], shots)
    rng = np.random.default_rng(0)
    print()
    for pair in a.pairs:
        x, y = pair.split(":")
        if x not in per or y not in per:
            continue
        common = [s for s in shots if s in per[x] and s in per[y]]
        diff = np.array([np.mean(per[x][s]) - np.mean(per[y][s]) for s in common])
        boot = [rng.choice(diff, len(diff)).mean() for _ in range(10000)]
        lo, hi = np.percentile(boot, [2.5, 97.5])
        print(f"{x} - {y}: mean {diff.mean():+.1f} (95 % {lo:+.1f} to {hi:+.1f}), better on "
              f"{int((diff > 0).sum())}/{len(diff)} shots")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
