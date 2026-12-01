# Video-Reconstruction

Turn a short reference video into an **editable 3D scene in Blender**, edit it (camera, objects, timing), and use
the scene to steer a video generator (V2V) for the final look. Research, non-commercial.

The idea: a measured, editable 3D scene gives a generator structure it can follow (where the camera is, where people
and objects are, how they move), and edits made in the scene survive generation. In one tennis case study, the
generated video followed the measured serve motion more closely than with a bare LLM draft of the scene. On six
held-out synthetic clips, starting from measurement showed no consistent advantage in novel-view accuracy
(`evaluation/RESULTS.md`); whether edits survive generation on film clips is not measured yet.

## Results: tennis case study

Each GIF shows the input video, the 3D scene built from it (rendered in Blender), and the video generated from that
scene. **Videos labelled "AI-generated" are machine-generated** (MiniMax-H3, reference-to-video: the clay render
gives camera, layout and motion, crops of the input give the look; 1024×896, 30 steps, seed 43).

### Camera edits: the scene is edited, the generator follows

The scene stays the same; only the Blender camera changes. The generated video keeps the player's motion and the
court from the new viewpoint.

**Source camera**

![input, 3D scene, generated: source camera](docs/media/tennis_v2v_source.gif)

**Dolly + crane**

![input, 3D scene, generated: dolly and crane](docs/media/tennis_v2v_dolly.gif)

**Orbit 90°**

![input, 3D scene, generated: orbit 90](docs/media/tennis_v2v_orbit90.gif)

### Measured scene vs. a bare LLM draft

Same clip, same new camera path (orbit 45°), same references, prompt and seed. "bare LLM" is the scene an LLM built
from the video alone; "pipeline" is the scene this project builds (measured camera, court and body motion; the
racket fitted to the observed racket in every frame). Colours in the 3D renders are labels (people orange, held
objects cyan).

![input, bare LLM 3D and generated, pipeline 3D and generated](docs/media/tennis_v2v_bare_vs_pipeline_orbit45.gif)

Overlap of the 3D render (before generation) with the observed masks in the original camera view (median over 6
checked frames, `runs/p5/tennis/*/qc.json`):

| | bare LLM draft | pipeline |
|---|---|---|
| people | 0.50 | **0.67** |
| racket | 0.00 | **0.49** |
| ball | 0.00 | **0.21** |

Both generated videos look like real footage: the generator fills the empty space the bare draft leaves when the
camera turns. The difference that survives generation is **motion**: with the measured body, the toss, the swing
and the step follow the input. The bare draft's mannequin pulls the generated player into a different motion
(stooping, running forward).

## How it works

```
video ─► observe ─────────────────────────► build scene ─► edit in Blender ─► render controls ─► V2V generation
         cuts, SAM 3.1 masks, 4RC camera      Blender .blend   camera, objects,   clay / depth /      MiniMax-H3 (r2v,
         and depth, GVHMR body motion,        (one world in    timing             labels (24 fps,     rented GPU)
         court/floor, props from masks        metres, Z up)                       /32 sizes)
```

- **Observe**: shot cuts, SAM 3.1 masks for people and objects, 4RC for camera and depth, GVHMR (and FAB for
  close-ups) for body motion, a floor/venue fit, held objects fitted to the observed masks.
- **Scene**: one Blender world per clip. The scene is the editable source; human edits and locked fields are never
  overwritten when the pipeline re-runs.
- **Checks**: renders are compared with the observed masks (people, objects, depth conflicts, floating or
  teleporting things), plus an optional image-reading judge.
- **Generation**: a clay render of the scene is the video input, crops of the source give the look.

## Status (2026-11-28)

- **v1.0 done (2026-11-19)**: the tennis case study above, and a 2×3 study on synthetic clips (`evaluation/RESULTS.md`).
- **In progress: multi-cut film clips.** One world for all cuts, close-ups placed against the same person, an AI
  agent that builds the set from measured evidence (`docs/DESIGN_v3.md`). Quality is not there yet (people's body
  proportions differ between cuts, set and props are rough); a design review is under way. No results from film
  clips are published.
- Details: [`docs/STATUS.md`](docs/STATUS.md). Plans: [`docs/PLAN_v2.md`](docs/PLAN_v2.md) (Japanese),
  [`docs/DESIGN_v3.md`](docs/DESIGN_v3.md) (Japanese), [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Direction since 2026-11-28: reproduce MAVE, then go beyond it

MAVE (arXiv 2611.22464) builds an editable Blender blockout of a single film shot. It does this in three stages:
measure the camera, people and geometry; let an LLM agent place primitives; then check the result against the
evidence. It is scored on MAVEBench. Its code is not public yet: the README said "coming soon" on 2026-11-28.

The plan:
1. **Reproduce MAVE from the paper with our own tools**, one part at a time, so that each part can be swapped
   for MAVE's own once it is released. Each reproduced part is scored against our own version on the same clip.
2. **Keep our own improvements** where they score better, as separate versions.
3. **Go beyond MAVE** where it stops: it covers one shot only, so the plan adds several cuts in one world and
   imagined surroundings outside the view (`docs/PLAN_v1_1.md` section 12).

Mapping of every MAVE part to this project, and all measurements: `docs/PLAN_v1_1.md` sections 11-12 (Japanese).

### Done so far (MAVEBench clip F002, a forest staff fight; MAVE's own score on it: 76.5)

| Step | What | MAVEBench total |
|---|---|---|
| Measure (own pipeline) | 4RC camera and depth, SAM 3.1 people, SAM 3D Body motion with fit-weighted smoothing, ground, trunks, posts and beams as parts, held staffs | 86.8 (v11) |
| People placement, own variant | One body size per person, kept in the picture by scaling about the camera centre | **87.1** (v12) |
| People placement as in MAVE eq. 4-5 and 10 | Neck on the camera ray, one multiplier per person, foot-support scale | 85.8 / 85.7 (v13) |
| Agent stage and checks as in MAVE 3.2-3.3 | LLM agent (Claude Sonnet 5.5 via `claude -p`) builds the set from an empty scene with query / edit / verify tools. Four checks: primitives in front of observed depth (eq. 12), uncovered support or wall surfaces, feet / height / penetration, floating or duplicated parts. The agent must submit; issues are resolved or justified | 80.3 (system parts as primitives: 85.3) |
| All of MAVE together (our implementation from the paper) | People as in eq. 4-5, up direction from ground, wall, camera and body cues (eq. 3), semantic labels (SAM 3.1 text prompts in place of Mask2Former), agent from an empty scene; only recognised structure and the near ground must be built, everything else may be justified | **78.5** (paper's MAVE on F002: 76.5) |

Findings so far:
- The reproduction of MAVE as a whole scores 78.5 on F002, close to the paper's MAVE (76.5); a later run with the
  rebuilt pipeline scored 73.9 (upstream measurement also changed). It tracks the people best of the versions in
  this table; its depth order is lower than our own scene parts, because the agent places few trees.
- The faithful MAVE people placement scores lower than our own variant on this clip. Both are kept.
- How strict the submit check is matters a lot. When any issue could be justified, the agent built 4 primitives and
  explained the rest away (80.3). When it had to build every nearby vertical structure, it covered the fighters
  with boxes (61.7), because many of those "structures" were blurred limbs and staffs. Only what a segmenter
  recognises (trunk, wall, ceiling) and the near ground must now be built.
- 4RC is not deterministic: two runs on the same frames differed by up to 13 % in depth. Scene parts and check
  evidence must come from the same run.
- Five shots (F002, R204, R237, R259, R270), mean MAVEBench total: our scene parts without the agent 80.8 (DA3
  depth) / 78.6 (4RC); MAVE reproduced as a whole 79.5 (4RC) / 77.8 (DA3, as MAVE); the paper's MAVE with the same
  agent model averages 72.7 over all 50 shots. Letting the agent correct our parts does not raise the mean.
  An added check (not in MAVE) refuses any primitive in front of a person the film shows. One agent run per shot,
  so small differences are not settled. Details: `docs/PLAN_v1_1.md` 12.5.
- Experiment 1, ten further shots x 3 agent runs, rules unchanged from F002. MAVEBench totals as the evaluator
  aggregates them (each metric over the shots where it exists): our scene parts without the agent 77.9; the agent
  correcting our parts 77.0; MAVE reproduced from an empty scene 73.4. Averaging the per-shot totals instead gives
  80.6 / 79.6 / 76.1 (camera rotation and translation accuracy exist on only 2 of the 10 shots, which moves the
  totals). Paired per-shot differences: agent on our parts -0.9 (95 % -2.2 to +0.1); empty start -4.5 (95 % -6.3
  to -2.6, worse on 9 of 10 shots). The empty start also uses MAVE's people placement, so the gap belongs to the two
  complete setups, not to the starting scene alone. A control without the agent (the agents' starting scenes
  exported unedited through the same path) shows that the export path changes nothing (-0.0), the agent's edits on
  our parts raise the people metric slightly and lower the depth order, and the people placement alone accounts for
  about 0.4 of the empty-start gap; most of it comes from the depth order of the set the agent builds. 10 of 60 runs did not submit; the agents reported that
  covering a surface would hide a person. Ten shots show a trend only; a claim of parity with MAVE needs all 50.
  Details: `docs/PLAN_v1_1.md` 12.7.
- Experiment 2, the same ten shots after rule changes (sky check, hide-a-person exemption, furniture props); a
  regression check, not generalisation. Evaluator totals: our parts 76.4, agent on our parts 76.3, empty start 71.1
  (per-shot: 79.1 / 78.9 / 73.7). The furniture props lowered our parts on the shots that have them; the agent gap
  shrank (-0.2, 95 % -2.0 to +1.2); empty start -5.3 (95 % -9.7 to -1.4). 37 of 60 runs submitted. Details:
  `docs/PLAN_v1_1.md` 12.8.
- One entry point, video to .blend: `scripts/mave_pipeline.py`. Rebuilt from scratch with it, F002 scores 85.5
  with our scene parts and no agent, and 86.1 when the agent corrects those parts (it removed ten "beams" that were
  the fighters' staffs). The MAVE reproduction varies between runs: 73.9 and 78.5 on the same clip.

Code: `src/vrecon/agent/` (primitives, evidence, checks, gravity, tools, MCP server), `scripts/agent_run.py` (evidence,
run, verify, blend), `scripts/v11_*.py` (measurement steps), `src/vrecon/scene/mave_blend.py` (scene to .blend).

## Setup

Main machine: Windows 11, RTX 4060 Laptop (8 GB). Generation runs on a rented GPU.

```powershell
winget install --id=astral-sh.uv -e
winget install --id=Gyan.FFmpeg -e
uv venv --python 3.13 .venv
uv pip install --python .venv\Scripts\python.exe -e ".[blender,control,mcp,dev]"
.venv\Scripts\python.exe -m pytest -q
```

Linux: `bash scripts/setup.sh` (creates `.venv` with Python 3.13 and `bpy` 5.2.3, runs a render smoke test).
On Windows, bash scripts need Git Bash (plain `bash` in PowerShell starts WSL). The observation models (SAM 3.1,
4RC, GVHMR in WSL, FAB) live in separate environments under `%LOCALAPPDATA%/vrecon`.

Cycles uses the GPU when there is one (`VRECON_RENDER_DEVICE` = `auto`, `cpu`, `optix`, `cuda`).

## Usage

```bash
vrecon pipeline-scene evaluation/recipes/tennis/scene.json --check   # tennis: observation -> scene
vrecon pipeline-v2v   evaluation/recipes/tennis/v2v.json --server URL # controls, prompts, generation (ComfyUI)
python scripts/multishot_pipeline.py VIDEO OUT_DIR TAG                # multi-cut clip -> one Blender world
```

Lower-level commands: `vrecon new | build | handoff | ingest | control | score | score-blend`
(`src/vrecon/cli.py`). `handoff` writes a .blend to edit in Blender; `ingest` reads the edits back as human edits.

## Data and licences

Licences of the tools, weights and clips: [`docs/LICENSES.md`](docs/LICENSES.md). The tennis clip is the demo
video shipped with GVHMR, shown here for non-commercial research only. Generated videos are machine-generated
(MiniMax-H3 Community License; outputs are disclosed as such and not used to train other models). Body models (SMPL,
SMPL-X) and several tools are non-commercial research licences.
