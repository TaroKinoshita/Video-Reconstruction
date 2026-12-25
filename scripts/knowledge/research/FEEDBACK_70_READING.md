# Compositing color, masks, filtering and tracked integration

The batch covers 81 Blender 5.2 articles and 154 supplied figures,
including both frames of each anti-aliasing comparison GIF.
[Page findings](feedback_70_readings.json) ·
[Figure audit](evidence/feedback_70_figures_5_2_0.json)

- Match the alpha representation before grading or layering. For
  Cryptomatte, verify pass and view-layer selection and inspect coverage
  separately from beauty RGB. Preserve the intended image domain.
- For a tracked insert, evaluate the clip at the matching frame,
  compare warped Image against the separate Plane mask, and verify lens
  space, frame edges and continuity. Use the scene's UV pass only where a
  post-composite texture is appropriate for the lighting result.
- For depth and motion effects, verify source passes explicitly. Vector
  Blur and Defocus have limited information near occlusion boundaries.
  Keep master data available when evaluating denoise, glare and other
  finishing effects.

The Rotate and Transform articles describe opposing positive-angle
directions. The notes flag this for installed-version verification.
The Double Edge Mask article also links to an example video outside the
supplied-figure count. No compositor scenes or renders were made.
