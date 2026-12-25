# Blender 5.2 manual close reading, batch 79

Reviewed on 2026-12-14 JST. Twenty-eight articles and 15 distinct supplied figures complete the Curves (New), Point Cloud, Transform and Volumes sections and cover the Modeling overview and Empties. See the [article findings](feedback_79_readings.json) and [figure manifest](evidence/feedback_79_figures_5_2_0.json).

## Curves and guide objects

- Match the spline to the shape. Poly preserves straight spans and Catmull Rom passes through control points. Bézier gives explicit handle control. NURBS shape depends on weights, knot mode and order.
- Check silhouettes and endpoints after Set Curve Type. Conversion can alter shape and point count, and the article documents truncation for NURBS-to-Bézier input counts that are not multiples of three.
- Surface attachment uses a mesh and named UV map. Repair attachment after UV changes. The supplied figures show the surface-selector controls, changes to NURBS evaluation and a pinch from a zero-radius control point.
- Use an Image Empty as a viewport reference with front, back or normal depth. The supplied constraint and array figures show how other Empty display types can act as targets and offsets.

## Scans, volumes and transforms

- Keep per-point scan attributes separate from object properties and verify identity when duplicating points, since Duplicate inherits attributes. Separate can isolate a selected region as a new point cloud.
- For OpenVDB, confirm grid names before shading and distinguish viewport density from the render shader. For a numbered sequence, record the start, source offset and boundary mode. In Cycles, verify velocity components and units before interpreting motion blur.
- Set Snap Base during a transform when the inferred origin is unsuitable. The multiple-target figure illustrates averaging targets. Adding the same target again weights that point more heavily.

The batch records the manual text and its supplied examples.
