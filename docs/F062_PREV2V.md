# F062 before V2V (2026-12-10)

Start: `runs/object_fit/F062_sam2/fitted.blend`. This file already had the people fix, the pose fix and the object fit.

Result: `runs/f062_final/scene_d2.blend`.

Picture: `docs/media/f062_prev2v_2026-12-10.png`. Each row puts three images side by side: film, start, result.

## New mechanism: colour against the film
- `scripts/color_check.py` + `src/vrecon/scene/color_hits.py`: compare each object's colour with the film.
  - **How.** A camera ray per pixel finds which object the render shows there. Each object is compared only where the film's own Mask2Former label (`parts.npz`) shows the same kind of thing.
  - **What is compared.** Two measures:
    - the median colour;
    - the light part (top quarter by lightness), which is the ground of a print.
  - **People.** Compared only for parts with at least 3000 pixels. Small parts of the body do not line up between the film and the render.
- `src/vrecon/scene/color_fix.py`: corrects the colours the check found wrong.
  - It adds one multiply node, `vrecon_color_gain`, per material that is off. The node can be edited, and deleting it undoes the change.
  - Each round moves half a step, weighted by pixels.
  - A shared material is changed only when most of its objects are off.
  - Glass, light sources and locked objects are left alone.
- Build MCP: `check_colors` (with `fix=True`), also in the `plan_scene` procedure.

## What changed on F062
- **Three rounds of colour gain.** 27 of 48 objects were off before, 16 after.
  - Fixed: chair seat, plant pot, the paper of the pictures, garden floor tiles, the skin and skirt tone.
  - Still off: the secretary pieces and `wall_corner`. They share materials with objects that are right, so the difference comes from light and shape, not the material.
- **Dress, by hand in the material.** The stripes were too thick and too dark.
  - Stripe share 0.2 → 0.11.
  - Stripe period 3.4 → 3.0 cm.
  - Stripe colour lighter.
- **Curtain, by hand in the material.** The print ground was cyan; the film shows pale grey.
  - The ground colour ramp was desaturated and lightened.
  - Its gain was reset, because the cause was fixed at the source.

## Checked and not a problem
- **Width of the people.** In the 3 frames checked, the torso width of each person's outline is within ±5 % of the film's on 5 of 6, and the man is 15 % narrower on the last. The suit looks "puffy" because of round shoulders and no folds, not because it is too wide.

## Left
These are mostly for V2V to settle:
- faces do not look like the actors;
- the man's hair style;
- suit folds;
- the room is a little grey.

The cut-joining problem (scale between cuts with no shared object) does not apply to F062, which is one shot.

## Second pass (same day): checks again from the start, V2V inputs
The result is now `runs/f062_final/scene_t2.blend`. It replaces `scene_d2`.

### Steps lost along the chain, done again
The object fit had been run on a scene built before the people fix and before the trim of unseen sides. Both were lost and are done again here:
- **People.** `fix_people` and `fix_poses` were run again.
  - Before: feet sunk up to 17 cm, and the bodies crossed in 2 poses.
  - After: no sunk feet and no crossings. Two frames still float, and both are dance kicks.
- **Unseen sides.** `unseen_trim` was run again, on the user's earlier choice "trim to natural". Bookcases, armchairs, the mirror and the doors on the never-seen sides were removed.

### Bugs found by looking at the pictures, and the fixes
- **`view_check` rendered the film view four times.** A timeline marker bound to the film camera switched the camera back at render time. The markers are now unbound during the check and restored afterwards.
- **A removed door left a hole to the outside.**
  - `unseen_trim` now fills it with a thin plate of the nearest wall's material, in the wall's own plane and axes.
  - Curtains are skipped, because removing one leaves no hole.
  - Picture: `docs/media/f062_back_closed_2026-12-10.png`.
- **Remaining `view_check` findings.** None can be seen:
  - pilaster in cornice (same trim);
  - console top 1.5 cm into the dado;
  - garden floor 5 cm into the garden.

### Mouths are closed
- Face close-ups at 6 frames: both mouths are closed in all of them, while the film shows them singing.
- The body model (SAM 3D Body) gives no usable mouth motion. Its 70 keypoints have no lips.
- `scripts/mouth_measure.py` tries to measure mouth opening from the film without a face model. It looks for dark pixels between the nose and the chin. Its picture shows that it fails:
  - teeth read as closed;
  - faces turned away read as open.
- A face landmark model is needed, for example MediaPipe Face Landmarker. That is a download and waits for the user's approval. Not solved.

### V2V inputs (no GPU needed)
Files are in `runs/f062_final/v2v_in/`:
- `clay_turn0.mp4` and `clay_turn30.mp4`: clay renders from `stage_control.py`. The first uses the film camera; the second swings the camera path 30° about the people. 277 frames (17n+5), 1024 × 736, 24 fps.
- `film_1024x736.mp4`: the film at the same size.
- `film_clay_turn30_side.mp4`: the three side by side.

People and set line up with the film. Picture: `docs/media/f062_film_clay_turn30_2026-12-10.png`.

## Clay coloured by category (correction, same day)
- The first V2V inputs above were grey clay, taken from the early tennis setting. That was a mistake: the latest V2V stage (PLAN v2 P5) used clay coloured by category, and that is the setting carried forward here.
- **`stage_control.py` takes an optional CATEGORIES.json** (things = children of SetRoot).
  - It colours the clay with the P5 palette: people orange, held things cyan, ground green, structure blue-grey, furniture brown, props yellow, nature green.
  - Shading stays.
- **Categories.** `scripts/categorize_blend.py` calls an external `claude -p`, which the project rules forbid. So `runs/f062_final/categories.json` was written in this session from the object names, in the same format.
- **Prompt.** `stage_v2v_prep.py --semantic` adds the colour legend sentence used in P5.
- **Job folder `runs/f062_final/v2v_job/`.**
  - Now holds `control_semantic_source.mp4` and `control_semantic_turn30.mp4`.
  - Dry run: 2 runs, both pass the H3 checks.

## One colour per thing, bold camera move (user request, same day)
The user found the category colours too alike, for example several yellows. They asked for one clear colour per object and a much bigger camera move.

**Colours: `scripts/stage_colours.py`.**
- Things the film camera sees (from `color_hits` hits.npz) are coloured biggest first. Each gets the candidate colour (Lab) furthest from every colour already given.
- People get fixed colours first: orange, then magenta.
- No other colour may lie within dE 45 of a person's colour.
- Parts of one thing share its colour.
- F062: 42 things are seen. The closest pair among them is dE 22.6; the nearest to a person is dE 46.5.

**`stage_control.py`.**
- It reads `{"colours": ...}`.
- TURN may be a ramp `A:B:RISE`, eased over the clip.
- A moved camera is pulled in front of a wall when the wall would hide the people.
- After the first third of the clip, the moved camera turns towards the people's current middle.
- `STAGE_ONLY=i,j` renders only those frames, for previews.

**Choosing the move.**
- +90° ended squeezed against a wall, looking at the floor.
- -90° and -60° faced the doors at close range.
- **+60° with a 0.8 m rise kept both people in the picture and showed the room**, so the job uses it.

**Prompt.** `stage_v2v_prep.py --colours` uses the idclay sentence and names each person's colour ("the orange figure is the man, the pink figure is the woman").

**Job.**
- `runs/f062_final/v2v_job` has the jobs `source__idclay` and `orbit60__idclay`.
- The dry run passes: 2 runs.

## Camera move no longer follows the people (user request, same day)
The user found the up-and-down motion that followed the people unpleasant. It came from turning the camera towards the people's middle in every frame.

Now the moved camera looks at **one fixed point**: the people's middle averaged over the whole clip. It turns towards that point gradually over the move. The orbit60 clay and the job were rebuilt, and the dry run passes.

## Is per-thing colour the best coding for V2V? (search, 2026-12-10)
- No public study compares per-object, per-category and palette colours for a reference-video model like H3 r2v.
- Segmentation ControlNets are trained on the ADE20K palette, and colours that do not match it reportedly hurt (one small, unreviewed test). That applies only to models trained on that palette. H3 r2v was not trained on any of these palettes.
- In this project, only P5 (semantic) was run, with no side-by-side test. So the choice is a reasoned one, not a measured one.

## Moved camera keeps the people centred (user request, same day)
The user found the people off-centre in the moved view. Looking at a single clip-average point left them off-centre because they walk around during the clip.

Now:
- **Orbit centre:** the camera orbits around the same point it looks at.
- **Aim, sideways:** the camera aims at the people's middle, smoothed over about two seconds (Gaussian, sigma 48 frames).
- **Aim, height:** fixed. This keeps the people centred, and the camera does not move with their steps or bob up and down.
- **Start of the clip:** the camera goes from the film's framing to centred within the first third.

The job was rebuilt and the dry run passes.
