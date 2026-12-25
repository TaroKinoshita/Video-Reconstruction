# Blender 5.2 manual close reading, batch 78

Reviewed on 2026-12-14 JST. All 59 Freestyle articles and 46 distinct supplied figures complete the Freestyle section. The 44 modifier pages contain 28 distinct text bodies. Shared bodies were read once after checking their equality. The [article findings](feedback_78_readings.json) retain a record for each property and source page. See the [figure manifest](evidence/feedback_78_figures_5_2_0.json).

## Control which edges become lines

- Enable Freestyle, configure the view map on the view layer and use a Line Set for selection. Use Border for open mesh edges and Crease for sharp adjoining faces. The cube examples show the difference between individual object outlines and the outline around a group.
- Use visibility and quantitative invisibility to separate visible edge strokes from edges hidden behind a specified number of surfaces. The marked sphere and cube figures show how manual edge marks and face conditions further refine the selection.
- Use As Render Pass for separate compositing. Freestyle's stroke output has no Z depth. View Map Cache helps repeated stylization on static camera-space geometry and is shared between layers.

## Keep style settings tied to the image

- Relative thickness scales with frame height. Absolute thickness uses fixed pixels. Inside and outside placement are limited to silhouette and border strokes.
- Size an absolute 2D Transform pivot against the actual scaled render dimensions. Distance modifiers instead use scene units. Curvature 3D requires both Face Smoothness and smooth-shaded geometry.
- The modifier figures illustrate contrasting operations, including Bézier fitting, straight guiding segments, vertex simplification, periodic displacement and asymmetric thickness noise. Sampling controls the resolution passed to later geometry modifiers and very fine spacing raises cost.
- The brush figure shows a stroke-specific UV controlling texture alpha while preserving the original style color. Its tip layout uses the lower quarters for the two ends of the stroke.

## Python style modules

A style module selects and chains feature edges, can split and sort the chains, and creates shaded strokes as its final operation. The chapter describes this pipeline, though the text uses inconsistent split-method spellings and 1D versus 0D terminology for selection. Verify the exact API signatures against the target runtime before implementing a module.

Evidence comes from the manual and its supplied examples.
