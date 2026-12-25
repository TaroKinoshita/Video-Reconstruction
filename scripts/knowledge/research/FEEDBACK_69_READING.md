# Compositing fundamentals, input and output, and keying

The batch covers 32 Blender 5.2 articles and 40 supplied figures. The
[page findings](feedback_69_readings.json) and
[figure audit](evidence/feedback_69_figures_5_2_0.json) record the review.

- If the composite crops unexpectedly, inspect the input that determines
  the operation domain and check transformation and resolution separately.
  The manual illustrates Alpha Over clipping a larger foreground to the
  background, and a Mix-based arrangement with a different domain input.
- Distinguish the active Group Output used for the rendered composite,
  Viewer used for inspection, and File Output used for writing named
  images or EXR layers. Check output paths before evaluating a long range.
- For an uneven key screen, sample background colors on tracks separate
  from the camera solve. Inspect the matte and detected edges, then check
  the despilled foreground colors against the source before compositing.

The review uses the offline manual and its supplied figures. It does not
include a compositor scene or render test.
