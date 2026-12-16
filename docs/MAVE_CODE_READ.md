# MAVE code read and comparison (2026-12-16, second full pass)

Source: github yfChang-cv/MAVE (MIT), shallow clone without files > 1 MB in `runs/ext/MAVE` (git-ignored).
Read in full this time: every Python, shell and Markdown file of `code/` (about 20,900 lines): `pipeline/agent`
(run loop, step, finish, wm helpers, complete, query, views, maps, shapes, detail_eval, cleanup), `pipeline/observe`
(run, pack, worker, empty start, fuse, solve v5, auto, scene_inspect, model, proposer, locate, vehicles, core
whitemodel / people / scene / scene_fit / build_blockout, detectors), harnesses (claude, codex via OpenRouter, dsh),
`shared`, `eval` (MAVEBench), `just_agent` (the "vanilla" baseline). Working notes:
scratchpad `mave_notes.md` (not kept).

Our side read for the comparison: `docs/AUTO_SCENE.md`, `scripts/stage_*`, `src/vrecon/scene/stage_check.py`,
`people_check.py`, `view_check.py`, `object_fit.py`, and our own MAVE rebuild from the paper (`src/vrecon/agent`,
`scripts/v11_*`, `docs/PLAN_v1_1.md` 12-12.24, Nov 26 - Dec 3).

## 1. What MAVE really runs (corrections to the first read)

1. **Observe** (~1.5 min per shot after the models are loaded):
   - video at <= 1280 px wide, cut into shots by HSV histogram jumps (only the longest shot is used);
   - DA3 on <= 64 evenly spaced keyframes (+ the last one): depth, confidence, cameras, focal length;
     the camera between keyframes is **interpolated** (slerp / linear), not measured;
   - SAM 3 tracks every "person" through the shot; SAM 3D Body gives a metric body per mask and frame;
   - Mask2Former (ADE) labels, RT-DETR (vehicle class), DINOv2 (identity across shots).
2. **World solve** (`core/whitemodel.py fit_shot`), in this order:
   - drop tracks shorter than 0.4 s;
   - repair wrong bodies (`drop_stray_bodies`, see 4.2);
   - metre scale from the bodies (`body_scale`: body surface depth / DA3 depth in the mask, median, clip 0.3-3);
   - static mask: DA3 confidence >= 30th percentile, no depth edges, not a person or animal;
   - gravity (Cauchy least squares, see 4.5);
   - people at DA3's depth, frame by frame, one size per shot;
   - floor = a RANSAC plane below the cameras with < 2 % of points under it, else assumed. **People never set the floor**;
   - axes turned onto the walls (`manhattan_yaw`: fourfold vote of horizontal normals);
   - joints smoothed per body part (root sigma 4.5 frames, torso 3.2, head 3.2, limbs 1.0);
   - TSDF solid on the GPU.
3. **The release path starts the agent from an empty place.** `fuse.py --agent-only` stops after the people edits:
   - the system's own scene construction (`scene_fit.py` global choice, `model.py` elements, prune) exists in the code
     but is not used;
   - `step_0.blend` = camera, dolls, moving vehicles, lights; no floor.
4. **Agent** (15 min target, 30 min limit):
   - writes `edit_N.py` with box / cylinder / wedge / ellipsoid, `set_person(lambda or stand_on)`, `drop_person`;
   - each `step.py` call applies the edit, renders, and reports **only on the shapes it added or changed**;
   - `finish.py` is the gate.
5. **Camera score is not the agent's.**
   - In the paper's table all three MAVE agents have the same camera numbers (ORE 0.005, RRA 1.0, RTA 0.844);
   - the camera comes straight from observation;
   - the agent moves only depth order (OrdAcc 0.70-0.78) and people (HOTA / mask IoU).
   - The "+27-41 points over vanilla" is mostly measured camera and people against an LLM guessing them from pictures.
6. **Efficiency.** Sonnet 5.5 + MAVE takes 4 m 36 s with about 21 primitives per shot; GPT 13 min with 116.
   Few large shapes is the norm.

## 2. Our paper-based rebuild (Nov 26 - Dec 3) against the real code

We rebuilt MAVE from the paper alone (`src/vrecon/agent`, `scripts/v11_*`). Results then:
- without the agent: 78.7 on all 50 MAVEBench shots;
- the agent added about +0.5 to +0.7 points, as large as run-to-run spread;
- 10 of 50 runs could not submit.

The real code shows where the rebuild differed from what MAVE actually does:

| Point | Our rebuild (from the paper) | Real MAVE code | Matters because |
|---|---|---|---|
| What the gate demands | Every issue resolved or justified one by one, else no submit | Flags are **not** blockers: every flagged item must be **named** in notes.md (labels, flagged shapes, unbuilt measurements, dropped dolls); a person-object hit needs one attempt in a later step, then naming. In the last 60 s it submits anyway and records what was missing | Our runs deadlocked between "build it" and "do not stand in front of the video". MAVE's gate cannot deadlock |
| Coverage items | Point clusters by surface direction (S044: 100 justifications) | Point **label names** (each Mask2Former label with >= max(100, 0.1 %) points, excluding wall / ceiling / person / sky / floor group) plus the keys of measured walls / levels / ceilings | A few named items instead of hundreds of clusters |
| Front test tolerance | 0.1 m + 5 % of depth, all shapes every time | max(0.15 m, 8 % of depth); a shape is flagged only above 10 % of its pixels **and** >= 200 px; only shapes added / changed in this step | Fewer false alarms; the report stays short |
| Walls and ceilings | Agent builds them, or our pre-build hint boxes | `complete.auto()` proposes walls / ceilings from the measured points and tests each against the video. A failing wall is cut into 1 m pieces and the passing stretches are kept (glass, doorways stay open). The agent only decides | The hard part (openings) is done by code |
| Person height range | 1.45-2.05 m | 0.8-2.2 m (children allowed), adult 1.45-2.0; lambda 0.5-2, refused when the sole rays are nearly level | Same idea, wider range |
| Hidden dolls | Removed segments by the agent | `people_as_video`: a doll is hidden over mask gaps of >= 6 frames automatically | No agent work |
| Gravity weights | camera 30 deg, ground 5 deg | camera 10 deg, ground 3 deg (two planes agree) / 5 deg, walls 3 deg (RANSAC on wall / building / column points), bodies 4 deg (standing only: knees and hips > 155 deg, ankles inside the picture) | Reference values |
| Camera and depth | 4RC on keyframes | DA3 (`use_ray_pose`) on <= 64 keyframes | Tool differs; same structure |
| Wrong bodies | Not handled | `drop_stray_bodies` + `taken_over_bodies` (see 4.2) | We had people jumping onto others |
| People depth order | Not used | `separate_people` exists but is **off** ("a wrongly sized body fakes the evidence") | Do not take it |

Reading:
- Our rebuild had the same parts. It was stricter in the gate and the checks.
- That strictness is what blocked submission and filled scenes with justifications.
- MAVE's agent works because its checks only ask to be named, not to be fixed.
- Our finding stands that the agent adds little to the score once camera and people are measured. MAVE never reports a "no agent" row, so their paper neither confirms nor contradicts it.

## 3. MAVE against our current stage approach (since Dec 5)

| Area | MAVE | Ours now (`scripts/stage_make.py`) |
|---|---|---|
| Goal | Grey blockout: one flat grey material, primitives, dolls | Closed set of solid, editable objects with materials, light, clothes; unseen sides built too |
| Shots | One shot (the longest) | Several cuts in one world (`stage_place`, `stage_place_people`) |
| Camera | DA3 keyframes, interpolated between | DA3 per cut, joint placement, held to the picture frame by frame (`film_lock`), watched for jolts (`stage_watch`) |
| People size and floor | Scale from bodies vs DA3; people at DA3 depth; floor from a scene plane; floating feet are flagged and fixed by the agent through lambda on a chosen support | Bodies scaled about the camera so the lowest point rests on the floor, scale smoothed (one size per cut); airborne marked by hand in place.json |
| People repair | Wrong-person bodies replaced by interpolation; per-part smoothing | Depth jumps rebuilt from neighbours (`stage_jumps`), pops / twitches / loose parts found after the build (`stage_watch`), self-intersection, through-set and sitting-on-air checks (`people_check`) |
| Vehicles | SAM 3 tracks, RT-DETR class; moving ones become animated cars, parked ones a car template | None |
| Who builds the place | LLM from an empty place, with measurement tools | LLM writes `set.py` from the floor plan (`plan.json`, `plan.png`) and the film |
| Check per edit | Ray cast of each changed shape against the measured depth of every keyframe ("in front of what the video saw") | `check_frame` / `check_views` pictures, `stage_check` (missing, floating, bare, plain, overbuilt, open), `object_fit` (outline IoU against film masks), `stage_fit` (dense matches) |
| Coverage | Every point label and measured wall / level / ceiling built or named | `stage_check` "missing" against plan.json |
| Gate | `finish.py`: named or fixed, never deadlocks, submits at the deadline | `kuse` card gate + shot preflight (about knowledge use, not scene coverage) |
| Outside yardstick | MAVEBench (camera, depth order, people) | MAVEBench scoring kept from November (`scripts/exp1_score.sh`), not run on the stage approach |
| Time | 15 min target | No budget |

## 4. What to take into our pipeline (generic mechanisms)

**Status 2026-12-17 (second pass): each mechanism now follows MAVE's code rule for rule** (the list with numbers is in
`docs/AUTO_SCENE.md`). Added in the second pass: the 3D jump test of wrong bodies; vehicle track splitting, footprint
centres, heading that never flips, MAVE's size clamps, parked cars built by code; gravity as MAVE's robust least squares
over camera, standing people (ankles to neck, roll removed), ground planes, ceiling and named walls; MAVE's walls
labels, cell-based levels and ceilings; complete.auto (code adds missing wall stretches, corners and ceilings, tested
against the film, walls cut into 1 m pieces); coverage of kinds of things, front flags and people faults (fixed or
named); the people check in every run with MAVE's 0.15 m feet limit and the adult height question; people hidden only in
the film's view while the film loses them. Deliberate differences, each for a reason found on our clips: a floor found
stays z = 0; no completion right in front of a built wall or in a closed corner; car sizes from 5-95 % spreads.

**Status 2026-12-17: all eight items are in the stage pipeline.** Added on 12-17: the coverage list (item 4: things,
walls, raised levels and ceilings are built or named in the set's `LEFT_OUT`), floor contact as a check (item 6: a
large floor pull or a height outside 0.8-2.2 m prints `CHECK feet`; "airborne" keeps the measured depth), the
reference numbers (item 8: gravity from camera 10, floor 3/5, walls 3, standing bodies 4 degrees in
`analysis/gravity.py`; people hidden over mask gaps over 6 frames). One difference from MAVE: a floor found stays the
floor (z = 0), and the joint up is only recorded (`slope_deg`), since our sets stand on that floor.

**Status 2026-12-16: items 1, 2, 3, 5 and 7 are in the stage pipeline** (procedure in `docs/AUTO_SCENE.md`,
"MAVE のコードから取り入れた仕組み"; tests `tests/test_mave_mechanisms.py`). Item 4 is covered for walls only (a measured
wall not built is a `CHECK missing | wallN`). Items 6 and 8 are not done.
First results:
- F062 front check: 2 of 45 things flagged. The chair stands in front of the dark desk, where the film shows no
  chair; the film's chair is further right. A real fault; pictures in `runs/auto/F062/front/`.
- F062 walls: 8 measured. With the set's origin, 7 match walls the hand-built set already has.
- F062 people: no body was found fitted to someone else (a clean clip). Smoothing per part changes the body by
  14 px on the median sample. On the frames with the largest change, the old and new bodies lie on the film
  about equally well.

Ranked by how much each would help the stage approach. None is a per-clip patch.

1. **Depth front test per object in `stage_check`.**
   - For each set object, the share of its pixels in the film camera that stand in front of the measured film depth by more than max(0.15 m, 8 %).
   - Flag it above 10 % and 200 px. Report only objects changed since the last check.
   - We have the measured points per cut. Today only outline IoU (`object_fit`) and pictures catch a table that hides a wall it should stand in front of.
2. **Wrong-body repair in `stage_prep`.** From `drop_stray_bodies` / `taken_over_bodies`:
   - a body whose neck falls outside its own mask box (+15 %), or that jumps more than max(0.3 m, 10 % of its distance) from its ±3 neighbours, is replaced by interpolation;
   - a frame where the tracker's mask has grown over another person also counts: the box holds the other's box, and its area changes 1.8x or its centre moves half a width;
   - this targets the "person jumps onto someone else" fault before `stage_jumps` has to find it.
3. **Per-body-part smoothing.**
   - Root 4.5 frames, torso and head 3.2 relative to root / neck, limbs 1.0.
   - The upper body is the least reliable in close shots (hips off screen). Compare with our single smoothing in `stage_prep` on a close-up cut before adopting.
4. **A coverage list that must be built or named.**
   - Every segmentation label above max(100 points, 0.1 %), and every measured wall / level / ceiling, appears in the build notes as built, or as not built with a reason.
   - Extends `stage_check` "missing". Keep MAVE's rule that naming is enough, so the gate never deadlocks (lesson from our experiments 6-7).
5. **Walls with openings by test.**
   - Propose measured walls, test each against the film. Cut a failing wall into 1 m pieces and keep the stretches that pass.
   - Doorways and glass come out open without the LLM guessing them.
6. **Floor contact as a check, not a force.**
   - MAVE keeps people at measured depth and flags floating feet. We force the lowest point onto the floor.
   - Worth a switch for jumps and stairs: keep depth, flag contact, let the builder choose the support.
7. **Moving vehicles** as tracked, animated objects (when a clip has cars).
8. **Reference numbers** for gravity weights and person ranges (section 2 table).

Not to take:
- grey-only material and single shot (our goal is further);
- the `claude` harness (it runs an external `claude -p`, against our rule);
- `separate_people` (MAVE turned it off themselves);
- `wm.py` keyframe code (Blender 4.5 `action.fcurves`, breaks on Blender 5);
- the shipped example that builds a fence from dozens of tiny boxes (against its own "few shapes" rule).

## 5. Running MAVE itself

- Linux, Python 3.11, torch 2.10 cu128, Blender 4.5.14, about 20 GB of models (SAM 3 is gated, DA3 giant CC BY-NC).
- On RunPod with the `dsh` (DeepSeek) or `codex` (OpenRouter, any model) harness. Needs approval: paid.
- What it would give us: the same 50 MAVEBench shots run by their exact code, against our November rebuild (78.7 without the agent) and the stage approach. Our own scoring scripts already read MAVEBench GT.
