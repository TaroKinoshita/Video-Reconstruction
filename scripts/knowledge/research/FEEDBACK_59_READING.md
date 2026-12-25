# Animation foundations and shape keys

This batch reviewed 14 articles and 38 distinct raster figures. The SVG
source labels in the two Action Slot diagrams were read. Both drawings
remain pending for visual inspection.

## What to verify on an animated reconstruction

- **Motion timing.** Inspect the outgoing F-Curve segment on the key that
  starts it. Check intermediate frames and extrapolation outside the
  keyed interval. A smooth-looking handle can still overshoot. Check
  render bounds independently from the playback preview range.
- **Animation ownership.** A moving camera and its animated focal length
  have different data-block owners, even if they share one Action. Check
  each owner's slot and curves when copying or linking the motion.
  Keep Manual Frame Range and Cyclic Animation intent separate from
  the actual curve evaluation.
- **Shot cuts and motion diagnostics.** A camera-bound marker changes
  which camera is active at a whole frame. A camera-space motion path
  follows the single camera selected for its bake, so inspect each shot
  independently across marker-driven cuts.
- **Facial and corrective deformation.** Relative shapes combine
  differences from their references. Absolute shapes evaluate timed
  snapshots. Verify the topology, reference key and active blend state
  before copying a shape from the current mix.

The notes report the Blender 5.2 documentation. API checks belong to
separate runtime evidence. [Article notes](feedback_59_readings.json) ·
[Figure audit](evidence/feedback_59_figures_5_2_0.json)
