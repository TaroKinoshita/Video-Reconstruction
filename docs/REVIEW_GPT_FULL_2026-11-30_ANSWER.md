# GPT review of the whole project (2026-11-30): findings, checks, actions

Request: `docs/REVIEW_GPT_FULL_2026-11-30.md`. This file records what the review found, what was checked
against the saved data, and what is done about it. The full answer was pasted in the chat (Japanese).

## Verdict (reviewer, short)
1. Strongest result: our measured scene parts are a strong baseline on 10 unused film shots. Letting the agent
   correct them does not raise the mean; starting from an empty scene is lower.
2. Scores must be reported with the evaluator's own aggregation as well (see below).
3. The empty-start gap cannot be attributed to the agent's starting point alone: the people placement differs too.
4. "Edits survive generation" is supported by the tennis case only; the film benchmark measures reconstruction.
5. Next: fix the counts, then compare agent before/after on the same people and the same export path; then a small
   test of whether real camera edits survive generation (R195 bench, R173 tower).

## Checked against the saved data
| Claim | Check | Result |
|---|---|---|
| 50 runs submitted, 10 did not (docs said 49 / 11) | `final.json` per run dir | **confirmed**: system 28 / 2 (R246 r2, r3), empty 22 / 8 (R173 x3, R199 x3, R054 r1, r2) |
| Evaluator aggregation differs from our per-shot mean by about 2.6 | `exp1_eval/summary.json` `score` | **confirmed**: the evaluator averages each metric over the shots where it exists (RRA/RTA on 2 of 10), then totals; e.g. empty r1/r2/r3 = 73.8 / 73.5 / 73.0 |

## Findings and actions
| Severity | Finding | Action |
|---|---|---|
| Critical | Two aggregations mixed up; README shows only per-shot means | `exp1_table.py` prints both, named; README and PLAN 12.7 corrected |
| Critical | empty vs. system also changes the people placement | Plan: paired runs with the same people; an unedited-spec export control |
| Major | 49/11 wrong; cause "all from the rule conflict" stronger than the logs show | End states counted from files; causes stated as observed only |
| Major | Furniture object ids collide across prompts (`cc + 5000` reused) | Ids made unique per prompt, frame, component; test |
| Major | "Would hide a person" exempts a whole structure from points in its bounding box | Only the structure's own points; the part that does not hide people must still be built |
| Major | Caches reused by file name; sheet script hard-codes exp1 | Experiment id passed to the sheet; settings hash planned |
| Major | Experiment 2 on the same 10 shots is a regression check, not generalisation | Stated in the plan; unused shots kept for the final check |
| Major | README tennis / bare-LLM claim too strong | Weakened to what the case study shows |
| Minor | Sky threshold `> 0.15` vs. doc ">= 15 %"; `inf - inf` warning | Made consistent; warning removed |

## Multi-cut work done by GPT as a separate project (checked 2026-11-30)
Location: `%LOCALAPPDATA%\vrecon\multicut_gpt_20261130` (moved out of Temp; ~1 GB, film-derived, not committed).
- Repository untouched; no ground truth used; hold-out cut kept out of the build (frozen by SHA256); no paid runs.
  Its own selftest and regression checks pass; all 8 `.blend` files open in Blender 4.5.
- Result: the held-out camera could not be verified in any of 8 folds (PnP 0/32); neural re-estimation moves the
  training cameras by 8-21 degrees; renders show a broken building and a person left in the set.
- Main cause (not in its report): of the 8 Matrix cuts only 0, 1, 4, 7 show the set; 2, 3 are blurred gun close-ups
  and 5, 6 dark coat close-ups. All 8 were weighted equally, with 2 frames per cut.
- Reusable: the hand-off contract (`HANDOFF_CONTRACT.json`), frozen-build-then-evaluate flow and tests, edit and
  control-video tools, rater page, scoring tools. The 152 control clips, 216 budget trials and 144 prepared H3 jobs
  rest on an unaligned set and should not be run.
