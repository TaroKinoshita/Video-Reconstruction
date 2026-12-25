# Keep deep-green velvet while masking rubbed nap

- Use when velvet looks pale mint across the seat or an edge loses its nap without a corresponding change in dye color.
- Establish the intended Principled Base Color first, under the intended light and display transform. Give Sheen Tint its own color input and compare against an intact swatch of the same fabric.
- Author a soft point-domain Float attribute for the rubbed region. Geometry Attribute Fac reads the named layer. Verify it through subdivision and show it on an emission diagnostic if placement is uncertain.
- Use the mask only on Sheen Weight. The checked graph computed clamp(0.90 − 0.80 × mask, 0, 1). The front lip lost some directional brightness while the undamaged patch retained its color.
- The diagnostic used scene-linear RGB (0.022, 0.095, 0.032) for green Base Color, sheen tint (0.26, 0.42, 0.28), base roughness 0.70 and sheen roughness 0.45. Match both colors to the shot.
- Render intact and worn with the same camera, geometry, exposure and lighting. Inspect the mask region and an untouched control region before adding wrinkles, piping or color variation.
- Scope. Blender 5.2.0 LTS and Cycles CPU at 640 × 480. The rubbed effect is subtle in this view. This models localized loss of sheen on one cushion. Actual pile direction, stains and fading need separate controls.
- See `../FEEDBACK_36_READING.md` for the four renders and editable scene.
