# MAVE code read (2026-12-16)

Source: github yfChang-cv/MAVE (MIT), shallow clone without files > 1 MB in `runs/ext/MAVE` (git-ignored).
About 15k lines of Python, 175 files. Read: all docs, every module outline, and in full the agent loop
(`agent/tools/step.py`, `finish.py`, `wm.py` people parts, `lib/complete.py` measurements), the observation
core (`observe/perception/core/whitemodel.py`: scale, gravity, people placement), and the Claude harness.

## What it is

Film shot -> metric observation -> LLM agent builds a grey box model in Blender -> checks -> `scene.blend` +
`whitemodel.mp4`. Single shot only (a video with cuts: only shot 1). No materials or look: one flat grey.

1. Observe (`observe/run.py`, ~7 min / 400 frames / GPU, models load ~85 s once per worker):
   DA3 cameras + depth on keyframes, SAM 3 person / vehicle tracks, SAM 3D Body (metric body mesh),
   Mask2Former ADE labels, RT-DETR (vehicle class), DINOv2 (identity). Then `pack.py` writes the agent's WORK:
   `step_0.blend` (camera, people dolls, moving vehicles, lights; no place, no floor), `points.npz`
   (static labelled points), `summary.json` (measured walls, levels, ceilings), pictures (`look_0/source.jpg`,
   `orbit.jpg`, `maps.jpg`, slices, label maps), `query/people.txt`, `camera.txt`, `ground.txt`.
2. Agent (`agent/run.py` + `TASK.md` + `TOOLS_CARD.md`): 15 min target. Writes `edit_N.py` with helpers
   (`box`, `cylinder`, `wedge`, `ellipsoid`, `move`, `resize`, `delete`, `set_person`, `drop_person`) and runs
   `step.py WORK N`. Ends with `notes.md` (Summary / Checks / Known issues) and `finish.py`.
3. Eval (`code/eval`, MAVEBench, 50 shots): camera (ORE, RRA@15, RTA@15), depth order (1 - WHDR), people
   (HOTA, mask IoU) rendered through the method's own camera.

## Mechanisms worth taking (generic, not per clip)

1. **Scale from people.** `body_scale`: SAM 3D Body gives metric depth of the visible body surface; its ratio to
   DA3 depth inside the mask (30th percentile), median over everyone, sets the metre scale of the whole shot.
2. **One lambda per person.** Each doll stands frame by frame at DA3's depth (outlier keyframes replaced by a
   running median, then smoothed), with one size for the shot. The only free number left is lambda (scale about
   the camera: the picture does not change). `set_person(stand_on=shape)` fits lambda by least squares of the
   soles to that shape's top; refused outside lambda 0.5-2 or height 0.8-2.2 m ("then the shape is wrong, not the
   doll"). Height and support check each other.
3. **Robust gravity.** `solve_gravity`: one Cauchy least squares over ground / ceiling normals, wall normals
   (perpendicular to up), upright people (ankle -> neck), camera up. Where people stand is never used.
4. **Depth order of people.** `separate_people`: torso joints hidden in B's mask but inside A's mask mean A is in
   front; slide both along their rays, smoothed over time.
5. **Measurements the build must answer.** `complete.walls / levels / ceilings` from labelled points;
   `uncovered()` lists every measured wall, level and ceiling no shape stands for. The agent must build it or name
   its key in notes.md with the reason.
6. **One-call step with a report.** `step.py` (~15 s): apply edit, render source / orbit / maps, and print for each
   added or changed shape the share of its pixels in front of what the video saw (ray cast from every keyframe),
   people passing through objects (> 3 cm), feet floating / sinking (> 0.15 m), implausible heights, and
   measurements not built.
7. **A submit gate.** `finish.py` refuses until: >= 2 steps, notes sections, every point label above
   max(100, 0.1 %) named, every flagged shape named, every person-object hit attempted once then named, every
   unbuilt measurement named. Last 60 s: submits anyway and records what was missing.
8. **Global choice instead of thresholds** (`scene_fit.py`): all proposals in one pool, one objective over every
   view (depth agreement weighted by DA3 confidence, penalty for standing in front).
9. **Time budget**: commit a coarse place in the first ~5 min, then refine; stop at the target.

## Compared with this project

- Same shape of pipeline as ours (measure -> floor plan -> LLM builds -> check from other sides), and the same
  rule that people and place share one geometry.
- MAVE stops at grey boxes and one shot. We go further: multi-shot, objects with real shape, knowledge cards,
  appearance, then V2V.
- Our `kuse` gate and MAVE's `finish.py` are the same idea; MAVE's also checks coverage of every label and every
  measurement, which ours does not.
- MAVEBench gives an outside yardstick for camera, depth order and people that we lack.

## Running it

- Needs Linux (bash scripts, `env.sh`), Python 3.11, torch 2.10 cu128, Blender 4.5, about 20 GB of models.
- Harnesses: `dsh` (DeepSeek), `codex` (OpenRouter), `claude` (runs the external `claude -p` CLI: against our
  rule; do not use).
- Model licences: DA3 giant is CC BY-NC (fine for this research). SAM 3 is gated.
