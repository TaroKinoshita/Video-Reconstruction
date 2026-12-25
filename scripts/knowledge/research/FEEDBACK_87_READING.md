# Blender 5.2 manual close reading, batch 87

Reviewed on 2026-12-14 JST. Fifteen articles and 68 distinct supplied figures complete the Grease Pencil Draw and Object Mode sections. See the [article findings](feedback_87_readings.json) and [figure manifest](evidence/feedback_87_figures_5_2_0.json).

## Repair and fill line art

- Check the active layer and boundary-layer filter first if fill reaches the wrong region. Delaunay detects geometric boundaries. Pixel flood fills a rasterized boundary and exposes precision, expansion and stroke-thickness controls.
- The balloon figures show a manual guide closing a gap. The heart comparisons show how temporary Radius connections and Extend guides produce slightly different closure shapes. Use the visual aids to check which gap is being closed.
- Dissolve changes stroke appearance as it erases, Point removes individual points, and Stroke removes whole strokes. Trim uses intersections to bound how far removal continues. The before-and-after examples show these scopes directly.

## Draw, trace and interpolate

- Line, Polyline, Arc and Curve support profile-based thickness and point density. The arc examples have one shape control and curves have two by default. Box and Circle can constrain proportions or draw outward from the center.
- Trace a simplified black-and-white reference from an Image Empty. The source size and threshold affect geometry density and silhouette. Keep the empty through the New Object option if it should remain available for comparison.
- Use the single Interpolate tool to inspect a breakdown between two drawings. Verify flip direction, expected curve type and the effect of smoothing on silhouette. The [animation references](FEEDBACK_84_READING.md) cover Interpolate Sequence separately.

Evidence comes from the manual and supplied figures.
