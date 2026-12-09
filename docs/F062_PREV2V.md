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
