# Review instructions for GPT: whole project, 2026-11-30

You are an outside reviewer of a research project. Review **all of it**: the research question, the method, the code,
the experiments, the claims, and the plan. Give an honest second opinion: no flattery, no softening. Do not edit
files and do not apply fixes. Write one report (structure at the end).

The author is not an expert in this field. Explain problems plainly, say why each matters, and rank them.

## 1. What the project is

A research, non-commercial project. It turns a short reference video into an **editable 3D scene in Blender**.
The scene can be edited (camera, objects, timing). It is then used to steer a video generator (V2V, MiniMax-H3)
for the final look. The claim behind it: a measured scene gives the generator structure it can follow, and edits
made in the scene survive generation; a scene drafted by an LLM alone falls apart when the camera moves.

History in short:
- **v1.0 (2026-11-19)**: tennis case study (measured scene vs. bare LLM draft, both through V2V), and a 2x3 study on
  synthetic clips. See `README.md` and `evaluation/RESULTS.md`.
- **Multi-cut film clips (from 2026-11-20)**: one world for all cuts, an AI agent that builds the set. Quality was
  not good enough; not published.
- **Since 2026-11-28**: reproduce MAVE (arXiv 2611.22464) from the paper with our own tools, score on MAVEBench,
  then go beyond it (several cuts in one world, surroundings outside the view). MAVE's code is still not public.
  MAVE measures camera, people and geometry; an LLM agent places primitives with query / edit / verify tools; fixed
  checks report issues that must be resolved or justified before submitting.

## 2. What to read (in this order)

Docs:
1. `README.md`: summary and all published results.
2. `docs/STATUS.md`: current state in one page.
3. `docs/PLAN_v1_1.md` sections 11-12 (Japanese): every MAVE part mapped to this project, all runs, 12.5 (five
   shots), 12.7 (experiment 1, ten shots x 3 runs).
4. `docs/HANDOFF_EXP2_2026-11-30.md`: what changed after experiment 1 and what experiment 2 will test.
5. `docs/PLAN_v2.md`, `docs/DESIGN_v3.md` (Japanese), `docs/ARCHITECTURE.md`, `docs/CONVENTIONS.md`: longer plans
   and rules.
6. Earlier reviews and how they were answered: `docs/REVIEW_GPT_F002.md`, `docs/REVIEW_GPT_MAVE_AGENT.md`,
   `docs/REVIEW_INSTRUCTIONS.md`.

Code:
- `src/vrecon/agent/`: `prims.py` (primitives), `evidence.py` (depth, labelled points, structures, people and sky
  pixels), `checks.py` (all checks; which issues may be justified), `gravity.py` (MAVE eq. 3), `session.py`,
  `tools_mcp.py` (agent tools).
- `scripts/agent_run.py` (agent loop via `claude -p`), `scripts/mave_pipeline.py` (video to .blend),
  `scripts/v11_*.py` (measurement steps; `v11_parts.py` builds our own scene parts, now including furniture boxes),
  `scripts/exp1_score.sh`, `scripts/exp1_table.py`, `scripts/exp1_sheet.py`, `scripts/exp2.sh`.
- `src/vrecon/scene/` (the only code that calls `bpy`; `mave_blend.py` writes the .blend).
- `gpu/observe/` (SAM 3.1, Mask2Former, DA3, 4RC wrappers), `metrics/`, `tests/`.

Pictures (git-ignored; the author can send them): `runs/mave/exp1/review/<shot>.jpg`, columns film | our parts, no
agent | our parts + agent | agent from empty (= MAVE reproduction).

## 3. Key results (MAVEBench total = 100 x mean of camera, depth order, people)

| Setting | Mean |
|---|---|
| Experiment 1, 10 unused shots, our parts, no agent | 80.6 |
| same, our parts corrected by the agent (3 runs each) | 79.6 (-0.9, 95 % -2.2 to +0.1) |
| same, agent from an empty scene = MAVE reproduction | 76.1 (-4.5, 95 % -6.3 to -2.6) |
| Paper's MAVE, same agent model, all 50 shots | 72.7 |
| F002 only: our parts / parts + agent / MAVE reproduction (two runs) | 85.5 / 86.1 / 73.9, 78.5 |

11 of 60 runs in experiment 1 could not submit: two of our own non-justifiable rules conflicted (cover a recognised
surface vs. never hide a visible person). Visually, agents put walls in the sky (R173), and our parts had no
medium-size furniture (R195 bench and table).

Changes made after experiment 1 (commit `19d78cb`, not yet measured):
- A structure that cannot be built without hiding a visible person may be justified (>= 300 hidden person pixels,
  ground layers excluded).
- A primitive whose pixels lie >= 15 % on labelled sky (Mask2Former) is a non-justifiable error.
- Furniture found by SAM text prompts (table, bench, chair, ...) becomes oriented boxes in our parts.

## 4. Questions (answer every one; say "no opinion" if so)

Research framing
1. Is the research question clear and worth answering? What exactly can be claimed today, and what not?
2. Is "reproduce MAVE, then go beyond it" a sound plan while MAVE's code is not public? What is the risk if the
   released code differs from our reading of the paper?
3. Is the link to V2V (the original goal) still clear, or has the project drifted into benchmark work?

Method and fidelity
4. Which parts of our MAVE reproduction are faithful, which are our deviations, and are the deviations reported
   honestly in `PLAN_v1_1.md` section 11-12?
5. The submit rule: which issues may be justified and which may not. After the two new rules, is the set coherent,
   or will it produce new deadlocks or new loopholes (e.g. justifying real walls away as "would hide a person")?
6. Thresholds: 0.1 m + 5 % depth tolerance, 15 m near the camera path, 300 px, 15 % sky. Are any of them tuned on
   the test shots? Which should be fixed before experiment 2 and frozen?
7. Furniture boxes from SAM: is a box from percentiles of observed points a reasonable primitive, or will it add
   errors (wrong size, boxes on people)?
8. Depth sources: DA3 vs. 4RC, 4RC non-determinism (up to 13 %). Is using one measurement for all variants enough?

Experiments and statistics
9. Is experiment 1 designed correctly (shots not used for tuning, 3 repeats, paired bootstrap over shots)? Is the
   scoring of runs that did not submit (scored on their last state) fair?
10. Experiment 2 changes the rules and then reruns the same 10 shots. Is that a valid comparison, or is it now
    tuning on these shots? What would you require (new shots, the full 50)?
11. What minimum evidence is needed before saying "matches MAVE" or "beats MAVE"?
12. The paper's 72.7 used the paper's tools; ours uses different tools and the same agent model. Is comparing to
    it meaningful at all?

Code and engineering
13. Correctness risks in `checks.py`, `evidence.py`, `v11_parts.py`, `agent_run.py`: projection, depth units,
    frame indexing, masks, anything that could silently change scores.
14. Anything that is a per-clip patch rather than a general mechanism (the project rule is: generic only).
15. Ground truth must never be an input to reconstruction. Do you see any leak?
16. Test coverage: what important behaviour has no test?
17. Reproducibility: could someone else rerun experiment 1 from the repo and docs? What is missing?

Results and presentation
18. Is `README.md` accurate and not exaggerated? Any sentence you would remove or weaken?
19. Looking at the review pictures (if provided): do the scenes look like a usable previs set? What is the most
    visible failure?

Plan
20. Remaining phases: experiment 2; watch for MAVE's code and run all 50 shots; multi-cut (several cuts in one
    world, a Matrix scene S3-S5); comparisons and V2V on a rented GPU. Is the order right? What would you drop,
    add, or do first? What is the single most valuable next step?

## 5. Report structure

1. Verdict in five lines: what is solid, what is weak, what to do next.
2. Problems ranked by severity (critical / major / minor). For each: where (file:line or doc section), what is
   wrong, why it matters, a concrete suggestion.
3. Answers to questions 1-20, numbered.
4. Claims: a list of what the project may claim now, and what it must not claim yet.
5. A recommended plan for the next two weeks, in order.
