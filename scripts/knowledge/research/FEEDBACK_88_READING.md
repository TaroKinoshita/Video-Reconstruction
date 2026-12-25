# Blender 5.2 Grease Pencil editing and paint modes

F88 completes the Grease Pencil chapter. The 29 English articles and 21 distinct supplied figures were reviewed against the local manual snapshot. The [article findings](feedback_88_readings.json) retain the source path for retrieval.

## Stroke geometry and animation

- Choose Point, Stroke, or Segment selection before editing. Segment selection follows drawn intersections, Select Linked gets a connected stroke, and Select Fill finds the boundaries that make up a fill. The selection figure illustrates the three domains on the same crossed strokes.
- Use Reproject Strokes to fix inconsistent drawing depth. The front-view image alone conceals the scatter that the oblique image reveals. Compare off-axis after reprojection and use Keep Original if the existing depth might be needed. Outline creates a closed perimeter from a projection; the before/after figures show the centerless perimeter. Trim removes the tails beyond the first loop, and the cap figures distinguish both rounded, both flat, and mixed endpoints.
- The Pen edits Bézier control points and handles. Check whether a tool changes stroke order, point order, or the cyclic starting point before using it on a drawing animated with Build. Check the control count before converting NURBS to Bézier, because the documented conversion can truncate points. Interpolate is available from the Edit toolbar for creating a breakdown.

## Painting and masks

- Sculpt changes existing stroke attributes. Select the affected elements or use auto-masking, then verify the frame scope before using Multiframe. The mask popup shows that stroke and layer masks can be combined. Smooth and Randomize can target position, alpha, thickness, or UV rotation.
- Vertex Paint mixes the painted attribute with the base material. Set the brush to Stroke, Fill, or Stroke & Fill and account for sRGB paint tools versus linear material values when matching a color. Reset Vertex Color may clear every stroke when the selection is empty.
- Weight Paint edits the active vertex group's point weights. Read the colored overlay as a view of that group. Use Normalize All for the per-point sum across groups while respecting locks, or Normalize to scale the active group's maximum. Auto Normalize maintains the former relationship while painting deform groups.

The stroke cap figure and weight inversion examples are clearer than their nearby descriptions. The Weights menu page identifies Edit Mode in its reference boxes. These findings are based on the manual and its illustrations. Blender execution was outside this reading batch.
