# Blender 5.2 manual close reading, batch 72

Reviewed on 2026-12-13 JST. The remaining 69 compositor articles and 110 distinct supplied figures complete the 212-article chapter. See the [per-article findings](feedback_72_readings.json) and [figure manifest](evidence/feedback_72_figures_5_2_0.json).

## Comparing and matching images

- Levels provides image-wide luminance and channel statistics. Split compares the original and the grade on either side of a boundary. The Split screenshot and text show different controls, so resolve the runtime UI before giving setup instructions.
- Normalize derives its bounds from the current input. Map Range accepts explicit source and target bounds, useful when two depth passes must be inspected at the same scale.
- Kuwahara's supplied size, sharpness, eccentricity and iteration comparisons show the trade-off between fine detail and a painterly finish. The documentation gives a lower-resolution processing path for costly large neighborhoods.

## Projection and coordinates

- The camera-based screen-space pair passes normalized coordinates and depth. The matrix-based nodes expose the transform, projection and relevant clipping explicitly. Preserve the camera and matching depth convention when reconstructing a point. Use the Invertible output before using an inverse.
- Separate and Combine Spherical disagree on the reference direction for Theta, so retain that discrepancy in any handoff. The source does not resolve it.
- Radial Tiling's heart examples show clipping in a fractional sector and recovery after scaling by segment width. The pavement examples show seam reduction with normalization and shape changes with roundness.

## Selection, text and time

- Use Index Switch for numerical selection and Menu Switch for named choices. The two menu conflict figures show how instances of one shared node group can expose the same menu.
- Format String accepts named placeholders and selected format specifiers. String to Value provides parsed Length so downstream logic can distinguish a valid zero from failed parsing.
- Relative To Pixel uses the connected image dimensions. Retime produces a frame number from offset, step, speed and loop settings for a downstream frame socket.

This is source evidence from the manual and its supplied examples.
