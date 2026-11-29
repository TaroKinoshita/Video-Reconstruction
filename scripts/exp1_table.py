"""Experiment 1 table: per-shot MAVEBench totals for each variant (agent repeats averaged, their spread kept), the
per-shot difference between variants and a 95 % bootstrap interval over shots. Reads the evaluator's summary.json.

  python scripts/exp1_table.py SUMMARY.json [--pairs b_agent_system:b_noagent b_agent_empty:b_noagent]

Method names: b_noagent, b_agent_system_r1..r3, b_agent_empty_r1..r3 (repeats grouped by the part before _r).
Total per shot as code/eval/score.py: 100 x mean(camera, depth, people).
"""
from __future__ import annotations

import argparse
import json
import re

import numpy as np

TAU_ORE = 0.168


def total(r: dict) -> float:
    c = r["camera"]
    cam = [1 - min(1, c["ORE"] / TAU_ORE)] + [c[k] for k in ("RRA@15", "RTA@15") if c.get(k) is not None]
    p = r["people"]
    return 100 * (np.mean(cam) + (r["depth"].get("ordinal") or 0) + (p["HOTA"] + p["J"]) / 2) / 3


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("summary")
    ap.add_argument("--pairs", nargs="*", default=["b_agent_system:b_noagent", "b_agent_empty:b_noagent",
                                                   "b_agent_system:b_agent_empty"])
    a = ap.parse_args()
    d = json.load(open(a.summary, encoding="utf-8"))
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
