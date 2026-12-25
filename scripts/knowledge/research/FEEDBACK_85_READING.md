# Blender 5.2 manual close reading, batch 85

Reviewed on 2026-12-14 JST. All 32 Grease Pencil modifier articles and 60 distinct supplied figures complete the modifier section. See the [article findings](feedback_85_readings.json) and [figure manifest](evidence/feedback_85_figures_5_2_0.json).

## Generate lines for a shot

- Set the Line Art source, camera, output layer and material. A source limited to one object or collection can still use the surrounding scene for occlusion. Inspect Contour, Silhouette, crease and intersection selections separately. Level zero selects directly visible lines. The supplied mask figures show how occluding materials, intersection collection pairs and marked faces affect different parts of the result.
- Add overscan when a stroke ends abruptly at the camera edge, and use Image Boundary Trimming if the final stroke must end exactly at the border. Depth Offset requires In Front disabled. Several Line Art modifiers can repeat the occlusion calculation, and later modifiers in the same stack can reuse some cached data.
- The manual warns that clearing a Line Art bake can delete manual strokes in the affected frame range. Keep this condition attached to any handoff about rebaking.

## Preserve stroke shape and scope

- Put Hook before point-generating modifiers when indexing must refer to the original drawing. Use the supported influence filters to limit edits to an intended layer, material or vertex group. Applying a lower modifier can change the result because the operation treats it as first in the stack.
- Use Shrinkwrap Project when the projection direction matters. Its axis, culling and distance limit can leave individual points unchanged. Use Above Surface when the offset should follow the target's smooth normal.
- Dot Dash uses point counts. Set spacing with consistent point sampling if stroke densities vary. For simplification, compare the fine details before and after the operation. The Adaptive captions and figure filenames disagree on some factor values, so the sequence serves as qualitative evidence.
- Tint changes color and can also change alpha above strength one. Opacity separates uniform replacement from adjustment of existing values. Check the corresponding stroke, fill or hardness mode before interpreting the result.

Evidence comes from the manual and its supplied examples.
