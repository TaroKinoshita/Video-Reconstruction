# Paused 2026-12-05 (user's request): how to go on

Task: perfect the dance room F062 with generic mechanisms learned from the sample .blend files. After that R224 and R089 (ask first).
Nothing is running. `runs/auto/F062/scene.blend` is the last finished scene (before the new clothes).

**Where it stands**
- New clothes: `src/vrecon/analysis/tailor.py`. A suit with collar and lapels and a striped dress, each made once on a neutral pose and carried by the body.
  `scripts/stage_prep.py` uses it. Pictures of the last tested version: `runs/look/f062_cmp.jpg`, `runs/look/heads.jpg`.
- **Last edits never ran**: neckline and collar along a fixed neck direction, smooth armholes, jacket always outside the trousers, woman's `top_hem` .27.
  They should fix: her left shoulder bare, torn armpit, dark dash on the skirt, the jacket's hem sinking into the trousers.
- `runs/auto/F062/stage.npz` is complete, but from before those edits.

**Go on** (Git Bash, repo root; the scripts call each other through $TEMP)
1. `cp runs/look/tools/* "$TEMP"; export PYTHONUTF8=1`
2. `bash $TEMP/prep.sh` (people, 1 min; log `$TEMP/prep.log`), `bash $TEMP/cmp.sh` (film | scene), `bash $TEMP/heads.sh` (close views). Look and fix.
3. Material library for `stage_blend.py` / `set_props.py` (wood, lacquer, fabric, plaster, metal, ceramic, leaf: noise -> 2-3 near colours, roughness from the same
   pattern, small bump); numbers of the samples: `runs/look/study/*.txt`, made by `scripts/blend_study.py`.
4. Checks for any scene: things of `plan.json` that are missing, floating or intersecting things, bare shelves, colours against the film.
5. Use both on `evaluation/recipes/F062/set.py`, look from camera, side, back, above; final build `stage_make.py x F062`.
6. Tests for tailor.py, `AUTO_SCENE.md`, `PLAN_v1_1.md` 12.34, `STATUS.md`, commit, push, show the user. Delete `runs/auto/F062/room.blend*` and this file.

The Blender manual (docs.blender.org) refuses automated reading (403); not bypassed. Use the setting descriptions inside Blender instead (`bl_rna`).
Samples: `%LOCALAPPDATA%/vrecon/samples` (3.9 GB), delete when done.
