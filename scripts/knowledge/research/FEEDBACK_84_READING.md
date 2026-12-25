# Blender 5.2 manual close reading, batch 84

Reviewed on 2026-12-14 JST. Eighteen Grease Pencil articles and 34 distinct supplied figures cover structure, materials, layer properties, multiframe editing and the animation references. See the [article findings](feedback_84_readings.json) and [figure manifest](evidence/feedback_84_figures_5_2_0.json).

## Overlay placement and compositing

- Use 2D Layers when the intended stack follows drawings in the layer tree. For inter-object depth, this mode assigns the drawing to a camera-facing plane through its bounding-box midpoint. Use 3D Location when individual strokes should sort by spatial position. The supplied comparison shows different occlusion at stroke crossings.
- A layer mask can use an ordinary layer above or below. Check mask polarity and the layer's Use Masks in Render setting. Use the layer View Layer restriction to route parts of a drawing to different compositing inputs.
- The object and layer lighting controls have separate scope. Grease Pencil materials also have distinct outline and fill settings. Dots and Squares can use count, radius or density to determine placement, and stroke and fill have separate Holdout switches. The supplied figures show the effect of lighting, layered masks, solid and textured outlines, and gradient fills.

## Drawing-key behavior

- A drawing key stores strokes. Auto Key, Additive Drawing and Multiframe govern where new or edited marks are written. Multiframe operates over selected drawing keys with optional temporal falloff, and onion skinning displays comparison frames.
- Interpolate Sequence adds breakdowns at a specified step. Check layer scope, whether existing breakdowns are eligible as endpoints, and stroke direction before smoothing. The manual's all-layer delete entry cross-links to the duplicate operation, so the exact operator is a runtime verification point.

Evidence comes from the manual and its supplied examples.
