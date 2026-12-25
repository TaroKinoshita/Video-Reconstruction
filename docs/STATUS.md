# Paused on 2026-12-25: read `docs/WRAP_UP_2026-12-25.md` first

What works, what is not shown yet, how to go on, where the data is. Everything below is older.

# Status (2026-12-06): phases 1-3 of docs/PLAN_v3.md

Current state, by phase, in `docs/PLAN_v3.md` ("今の位置（2026-12-06）"). In short:
- Phase 1: LOD from where people look (measured cues + an LLM judgement, median of several), `docs/LOD_ATTENTION.md`.
- Phase 2: cut detection chosen on dev clips and right on held-out clips; per-cut floors follow standing people.
  Open: joining cuts in plain rooms (size 1.5-2.2x off in R224); two tries recorded and not adopted.
- Phase 3: guess from the film -> build rules by sureness -> trim never-seen things (`scripts/unseen_run.py NAME`).
  No image generation yet (fal on hold, user's choice).

# Status (2026-12-04): measured cameras and people, set written by the LLM

**Start with `docs/HANDOFF_2026-12-05.md`** (aim, history, next steps).

**Now: every scene is built from separate, editable objects in a closed place; people wear removable clothes; no film pictures pasted.**
Procedure (measure, floor plan, the LLM plans and writes the set, build, check from all sides): `docs/AUTO_SCENE.md`. First scene made this way: F062,
`runs/auto/F062/scene.blend`, rebuilt with clothes, materials, light and checks that work for any clip (`docs/PLAN_v1_1.md` 12.34). Next: R224 and R089 the same way. The depth-surface and painting method is abandoned.
Cleaned up 2026-12-05: code of abandoned methods (`multishot_*` except prep and cuts, `multicut_*`, `v3_run`, `v4_refine`, `stage_skin`, ...) is only in git history (commit c7f23d3); their outputs under `runs/` are gone. Older sections and docs still name them.
Generic mechanisms only, no per-scene fixes. RunPod stays off.

- Current approach and results: `docs/PLAN_v1_1.md` 12.25-12.30. Scenes: `evaluation/recipes/matrix_A` (rooftop, all 8 cuts, 4 of them close-ups placed by assumption)
  and `matrix_B` (subway, all 11 parts) -> `runs/movie/stageA|stageB/scene.blend`; rebuild with `go.sh prep` there.
- Film vs render: `runs/look/matrix_film_opus_ours.mp4`, `runs/look/subway_film_ours.mp4`.
- Measured stage vs the same LLM alone, 3 shots (12.26): the set looks about equal; measuring wins on people's movement
  between the given frames (2 of 3 shots). Run it on any clip: `scripts/stage_measure.py`, `stage_place.py` (cuts, first draft).
- Motion is corrected after measuring (12.28): jumps found, rebuilt from neighbours, one body size per cut; check with `scripts/stage_jumps.py`.
- The finished scene is watched too (12.29): `scene/stage_tracks.py` then `scripts/stage_watch.py` list camera jolts, twitches, loose things and pops.
- Everything is now held to the film (12.30): `scripts/stage_fit.py` reports how many pixels each object is off and bends the set into place;
  `scripts/stage_anchor.py` places cuts from a few marks when they are far off or everything looks alike (subway columns).
- People now get hair, eyes, 3D sunglasses and shoes (12.27); no facial expression, extras are still plain.
- Next: V2V camera test (prepared, paid GPU, waits for the user's OK). A multi-cut film scene not used for development is still missing.
- Review by GPT asked for on 2026-12-03: `docs/REVIEW_GPT_2026-12-03.md`.

## Before 2026-12-03: MAVE reproduction

## Now (2026-11-30)

- Direction since 2026-11-28: reproduce MAVE (arXiv 2611.22464) with our own tools, score on MAVEBench, then go
  beyond it (several cuts, unseen surroundings; `docs/PLAN_v1_1.md` 0-9). Results: `docs/PLAN_v1_1.md` 12-12.7.
- Experiment 1 (10 unused shots x 3 agent runs), evaluator aggregation: own parts without agent 77.9, own parts +
  agent 77.0, MAVE reproduction from empty 73.4 (per-shot means: 80.6 / 79.6 / 76.1; paper's MAVE, 50 shots: 72.7).
  50 of 60 runs submitted. Check pictures `runs/mave/exp1/review/`.
- GPT whole-project review and what was done: `docs/REVIEW_GPT_FULL_2026-11-30_ANSWER.md`. Fixed: both
  aggregations and end states in `exp1_table.py`; furniture ids unique per prompt; the "would hide a person"
  exemption covers only the points in front of the person; sky threshold >=; experiment id in the sheet; pipeline
  stops when an output was made from other inputs. Unedited-export control done (PLAN 12.7: export path -0.0;
  people placement about 0.4 of the empty-start gap; the rest is the set's depth order). Still to do: paired runs
  with the same people placement, then experiment 2 (a regression check on these 10 shots) and unused shots.
- Experiment 2 (same 10 shots, rules changed: sky check, hide-a-person exemption, furniture props), evaluator
  aggregation: own parts 76.4, own parts + agent 76.3, from empty 71.1 (per-shot means 79.1 / 78.9 / 73.7). The
  furniture props lowered our parts (R054 73.5 -> 61.9): boxes too big, in front of people; leave them out until fixed.
  37 of 60 runs submitted; the coverage-vs-person conflict is not fixed. Driver: Claude Code sub-agents; a shared
  temp-file incident and 12 resumed runs are recorded in PLAN_v1_1 12.8. Pictures `runs/mave/exp2/review/`.
- After experiment 2 (PLAN_v1_1 12.9, no agent runs): furniture boxes holding a person or seen through are dropped
  (R054 11 -> 1; no-agent score on the 4 furniture shots 72.7 -> 74.9, still below the parts without furniture);
  coverage ignores points on a person's body, on labelled sky, and in the space bodies pass through; a structure in
  front of a person on 2+ keyframes may be explained (PLAN_v1_1 12.10). Check with 6 agent runs on shots that failed:
  R173 and S010 now submit (first time for R173), R054 still fails (people tracks pass through its walls).
- MAVE code: MAVEBench and its evaluator are public; the MAVE pipeline/agent code and MAVEData-3K are still
  "coming soon" on github.com/yfChang-cv/MAVE (checked 2026-12-01, no date).
- Multi-cut design (S3-S5: one space, filling unseen parts, detail by importance): `docs/DESIGN_MULTICUT.md`.
- Multi-cut side project by GPT: `%LOCALAPPDATA%\vrecon\multicut_gpt_20261130` (assessment in the review answer).
- Scoring: `scripts/exp1_score.sh` (Python 3.11 + Blender 4.5; GT through the ASCII junction
  `%LOCALAPPDATA%\vrecon\mave_repo`, `MAVE_GT`, because the evaluator reads GT with cv2).
- Next: controls above (no GPU, no agent runs needed for the export control); then experiment 2; MAVE's code once
  released; 50 shots for a parity claim.

---

## Earlier: v1.0 (2026-11-19)

Read this first. History: `docs/HANDOFF_EN.md` (and the Japanese `docs/HANDOFF.md`). Plan and decisions:
`docs/PLAN.md` (16.6 = review decisions D1-D8). Review and work packages: `docs/REVIEW_INSTRUCTIONS.md`.

## F002 (MAVEBench, forest staff fight) — closed 2026-11-28 at v11

- Final scene: `runs/mave/F002/scene_v11.blend`; film vs render: `runs/mave/F002/review/compare_v11.mp4`;
  work data (git-ignored): `runs/mave/F002/work/` (the Temp copies were partly deleted on 2026-11-28).
- MAVE eval 86.8 (MAVE baseline 76.5); second GPT review 7/10 at v9. Details and history: `docs/PLAN_v1_1.md` 11.1-11.4.
- Pipeline (all from the clip only): `scripts/v11_mave_prep.py` (camera) -> `gpu/body/run_sam3dbody.py` ->
  `scripts/v11_people_anim.py` (fit-weighted smoothing) -> `scripts/v11_parts.py` -> SAM stick masks
  (`gpu/observe/run_sam3.py`, `scripts/v11_hand_windows.py`, `gpu/observe/run_sam3_points.py`) ->
  `scripts/v11_staffs.py` -> `scripts/v11_colour_gain.py` -> `src/vrecon/scene/mave_blend.py`.
- Known gaps left as they are: staff at 00:09.0 (thin, blurred, crossing a body; no local tool segments it),
  staff holder can switch people, sacks are part of the backdrop, imagined trunks too regular.

## Where things are

- **v1.0 = tennis case study (V2V, RQ2) + RQ1 2x3 study** (user, 2026-11-18). RQ1 runs unattended:
  `bash scripts/rq1_resume.sh` (starts `scripts/rq1_all.sh` unless running/finished; log `runs/rq1/progress.log`).
  Cells S0/S1 (4RC start, fixed-order repair) and L0/L1 (Claude-built scene, + repair); H4 (S2/L2) dropped.
  Done 2026-11-19: verdicts in `evaluation/RESULTS.md` section 8 (H1 supported for 4RC starts only; H2, H3, H5
  not supported by the rule). Tables `runs/rq1/compare/`.
- **V2V works.** ComfyUI on a RunPod pod (RTX 4090 24 GB or 5090 32 GB; network volume in euro-3 with MiniMax-H3
  int8 weights, SAM 3.1). Method: the ComfyUI **r2v** template (`MiniMaxH3ReferenceToVideo`, no ControlNet):
  `<Video 1>` = a clay render of the 3D scene (camera, layout, motion), pictures = frames and crops of the source
  video (look), prompt built from the scene. 1024x896, 30 steps, seed 43. Main runs: `runs/tennis/main/`
  (source camera nearly identical to the source; small dolly and a 90-degree orbit follow the 3D camera).
  Fun ControlNet on proxy depth was coarse and is kept only as `control_depth_legacy`.
- **RQ2 (edits survive generation)**: on phase 1a all three edits (camera, object size, timing) show with both the
  ControlNet and r2v (`gpu/h3_control/RESULTS_2026-11-16.md`).
- **M1 done**: scorer v3, synthetic v2 (12 clips), thresholds frozen at `ff8c6b0`, one time base (WP-2).
- **M2 done**: hypothesis spans and status pass (WP-3), RQ2 scorer `vrecon score-generated` (WP-4).

## How to run tennis V2V

1. Pod: RunPod, euro-3, network volume, RTX 4090/5090, the runpod-slim ComfyUI template. Right after start, run
   the auto-stop command once (`docs/HANDOFF_EN.md`, "pod"); never kill its `sleep`.
2. `vrecon pipeline-v2v evaluation/recipes/tennis/v2v.json --server https://<pod>-8188.proxy.runpod.net`
   (stages: shapes, floor, export, crops, prompts, generate; log in `<work>/pipeline_log.jsonl`).
3. Score: `scripts/score_generated_sam.py` (SAM 3.1 masks on the pod -> IoU, centroid, onset vs the 3D scene).

## Generic pieces added for V2V (scene-independent)

| Piece | File |
|---|---|
| ComfyUI job runner, settings profiles | `gpu/h3_control/comfy_jobs.py`, `gpu/h3_control/comfy/profiles/` |
| SAM 3.1 on the pod (text prompt -> masks npz) | `gpu/h3_control/comfy_sam.py` |
| Scene inventory for prompts (who/what is in shot, cut by the edge) | `src/vrecon/control/inventory.py`, `scripts/make_prompts.py` |
| Reference crops with context | `scripts/make_ref_crops.py` |
| Category shapes for box-only objects | `src/vrecon/analysis/shape_library.py` |
| Floor-contact check from a floor mask | `src/vrecon/analysis/floor_contact.py`, `scripts/fix_floor_contact.py` |
| Colour-coded clay | `control/core.shaded_identity`, export kind `idclay` |
| Pose control from the rig, status pass, hypothesis treatments | `control/pose.py`, `control/status.py` |

## Open

- Labels for unusual objects (how far SAM gets; label-free fallback). Unknown categories keep their box.
- A white shape at the frame edge was drawn as a sneaker once; prompts now say edge-cut parts continue outside.
- Tennis observation -> scene: `vrecon pipeline-scene evaluation/recipes/tennis/scene.json --check` rebuilds
  calibrate, person, proxies, observe, venue, props and matches the stored results (recipe "rebuild_check");
  and further export and status, to the finished scene (RESULTS 10).
- H5 has both halves: edits applied without repair, and scores after the edit (RESULTS 9).
- Repair loop: objects are drawn from their own mesh when they have one (`optimize/shape.py`); a mesh object keeps
  its proportions.

## Rules (unchanged, see CLAUDE.md)

Only `src/vrecon/scene` calls bpy; ground truth is for scorers only; `runs/` is not in git; commit when the user
asks; the user approves downloads and anything sent to outside services.

## Paused 2026-12-01 (rest50, S3)
- rest50 done 2026-12-02 09:49: all 50 MAVEBench shots have a no-agent scene; score 78.1 (PLAN_v1_1.md 12.13, work/all50_table.md).
- S3: one command `scripts/multicut_pipeline.py` (DESIGN_MULTICUT.md 6); scenes A and B. Next: GVHMR for cuts without a body (B cut 3) so they can be placed; per-place background fixes.
- Agent (from parts) on 15 shots with the sky dome: 76.54 vs no-agent 75.81 (+0.7); scene guard adopted (PLAN_v1_1.md 12.15-12.19). Depth-by-people closed (12.14).
- exp6 (2026-12-03): 50 shots with agent + guard 79.24 vs no-agent 78.73; 3-run spread about 1 point, as large as the gain. 10 runs not submitted (rule deadlock, next). PLAN_v1_1.md 12.20.
- exp7 (2026-12-03): rule fix (unbuildable release, build hint, see-through for floors); 7 of the 10 stuck runs submit, the other 3 on a rerun after the floor fix, mean 73.35 vs 72.77 before and 73.12 no-agent (PLAN_v1_1.md 12.21). Judge looks from the .blend, not from the agent render (12.23).
- exp9 (2026-12-03): the agent sees a still of the real .blend (PLAN_v1_1.md 12.24). 2 shots: no visual gain; its plain boxes look worse than the film-coloured backdrop.
