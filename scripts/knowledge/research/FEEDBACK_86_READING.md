# Blender 5.2 manual close reading, batch 86

Reviewed on 2026-12-14 JST. Twenty-four Grease Pencil articles and 61 distinct supplied figures cover the complete Visual Effects section and Draw Mode setup. See the [article findings](feedback_86_readings.json) and [figure manifest](evidence/feedback_86_figures_5_2_0.json).

## Place strokes in the reconstruction

- Stroke Placement sets the origin, depth or projection target for new marks. Drawing Plane sets their orientation. Use the Canvas overlay to check the plane, and use Surface with a small offset and selected-only projection when a mark should lie on a particular mesh.
- Use Stroke placement for marks that follow existing drawings. All Points, End Points and First Point constrain different parts of a new stroke. AutoMerge connects new and existing endpoints on the active layer, and Draw on Back puts new marks underneath its existing content.
- Pin a material and paint mode when brush behavior needs to remain consistent across drawings. Check stroke versus fill scope and distinguish brush pressure, stabilization and post-processing. Tint writes color attributes and can remove them from points while preserving the original material reference.

## Evaluate image-space effects

- A visual effect receives the whole Grease Pencil object as an image. Use the compositor or separate objects when individual drawing components need distinct image processing.
- Compare edge softness using Blur and choose camera depth-of-field coupling only where that behavior matches the shot. Glow Under places the glow in alpha areas, while Rim offsets a contour mask. Shadow moves a silhouette behind the object, with its own pivot, scale and blur.
- Check pixel dimensions at intended output resolution. The examples show increasing blur and block size, the difference between wave directions, and variation of swirl angle. The Rim and Shadow illustrations and prose disagree on some axis labels. Verify the controls in the target runtime before transferring values. The Draw Brush article and figure also use different size presentations, so verify the brush unit in use.

Evidence comes from the manual and its supplied examples.
