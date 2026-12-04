# Paused 2026-12-05 (user's request, second pause): how to go on

Task: perfect the dance room F062 with generic mechanisms learned from the sample .blend files. After that R224 and R089 (ask first).
Nothing is running. `runs/auto/F062/scene.blend` is still the old finished scene (before the new clothes and materials).

**Done**
- Clothes cut on a neutral pose (`analysis/tailor.py`), lips, shirt collar and tie, no skin through the skirt.
- Materials by kind (`scene/materials.py`); props `scatter` (small things on tables), `pediment`, `carved_chair`, folds in curtains (`scene/set_props.py`).
- Automatic check (`scene/stage_check.py`): missing, floating, bare, plain. Run it with
  `blender -b runs/auto/F062/room.blend -P src/vrecon/scene/stage_check.py -- runs/auto/F062/plan.json`. 13 findings left, see below.
- Lamps no longer burn patches into the ceiling (light linking), clear glass without grain.
- Tone against the film (`scripts/stage_tone.py F062`, 2 min; delete `set.tone.json` before running it again). New: the film stock's contrast
  goes into the view gamma. `set.tone.json` is from this version and complete; contrast 1.4. The look is much closer to the film.

**Just rendered, only partly looked at:** `runs/look/room_all.jpg` (frame 200) has the new tone. `f062_cmp.jpg` and `heads.jpg` are older.

**Go on** (Git Bash, repo root)
1. `cp runs/look/tools/* "$TEMP"; export PYTHONUTF8=1`
2. `bash $TEMP/cmp.sh` (film | scene), `bash $TEMP/heads.sh`. Look at skin, hair and walls.
3. Small things seen: walls slightly purple and a little darker than the film; grain on the garden room's left wall; shirt collar points a little jagged;
   dark dots at the left edge of the skirt at frame 200; the man's shoulders too round and wide.
   Check findings: wall lights "floating" is false (mounted on plates), `signboard_1` above the glass doors = the dark porch beam (built, not visible yet
   from the film camera), bare desk flap of the secretary and terrace wall, plain terrace.
4. Final build `.venv/Scripts/python.exe scripts/stage_make.py x F062` (scene.blend, compare.mp4). Put the tone step and the check into `stage_make.py`.
5. Tests for `tailor.py` and the tone solver, pytest; `AUTO_SCENE.md`, `PLAN_v1_1.md` 12.34, `STATUS.md`, commit, push, show the user.
   Delete `runs/auto/F062/room.blend*`, this file and the pause line in `STATUS.md`.

`runs/look/tools/t.py` + `tone_passes.npz`: try the tone solver without Blender (`t.py tone_passes.npz` -> `runs/look/t.jpg`).
The Blender manual (docs.blender.org) refuses automated reading (403); not bypassed. Use the setting descriptions inside Blender instead (`bl_rna`).
Samples: `%LOCALAPPDATA%/vrecon/samples` (3.9 GB), delete when done.
