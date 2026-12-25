# Blender 5.2 manual close reading, batch 82

Reviewed on 2026-12-14 JST. All 20 Fluid articles and 31 distinct supplied figures complete the Fluid section. See the [article findings](feedback_82_readings.json) and [figure manifest](evidence/feedback_82_figures_5_2_0.json).

## Preserve scale and continuous motion

- Match voxel pitch when resizing the domain. Resolution Divisions count along the longest dimension of the bounding box. The manual's one-meter and two-meter example doubles divisions to retain the same pitch.
- Diagnose emission or collision gaps using both solver time steps and source or effector sampling substeps. The moving-source comparison shows gaps in the zero-substep case. Surface Emission is measured in voxels, so changing the base grid can change the physical emission depth.
- Check domain type and all collection filters. A Flow object feeds or drains the simulation. A Collision effector deflects it. A Guide supplies movement velocities. A force field contributes according to Field Weights.

## Separate the solve from its appearance

- In Modular cache mode, bake base Data before Noise, Mesh or Secondary Particles. Bake moving-effector guides before the base. Replay depends on Play Every Frame. Cache Offset affects reading, rather than the bake's frame range.
- The gas comparisons show that refining noise at a given upres factor and changing the base solver grid affect the result differently. Check the original gas path before tuning visible vortices.
- For liquids, check which base solver is driving the motion and then compare smoothing, radius and concavity on the mesh. The splash figures show both detail loss under stronger smoothing and a granular surface when concavity bounds match. Add secondary particles separately where the reference actually contains spray, foam or bubbles.
- Store viscosity in Blender's kinematic units. The supplied high-viscosity illustrations show different frames, so use them as qualitative examples.

## Documentation wording to verify when operating Blender

The Cache article labels the single-operation mode All and also calls it Final in its button description. The Settings article places an apparent Bake All resume reference under Bake Data, while the Cache article says Bake All cannot resume. Verify the current panel label and resume behavior before using those passages as operating instructions.

Evidence is from the manual and supplied figures.
