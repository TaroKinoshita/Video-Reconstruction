# Blender 5.2 manual close reading, batch 75

Reviewed on 2026-12-13 JST. This batch completes the 24-article Video Sequencer editor section. Evidence includes 13 standalone raster figures and five SVG diagrams, reviewed through their labels, layout and seven distinct embedded screenshots. See the [article findings](feedback_75_readings.json) and [figure manifest](evidence/feedback_75_figures_5_2_0.json).

## Compare an edit to a reference

- Use the Frame Overlay to place part of a reference frame on the current frame. Overlay Lock follows the same reference frame while the playhead moves. Two Preview areas can independently show Reference and Current.
- Luma Waveform keeps the horizontal image position, so it can distinguish a bright sky or window from the darker object underneath or beside it. Use RGB Parade for channels individually and Vectorscope for hue and saturation. Sample reports both color-managed values and the reported RGBA for an individual pixel.
- Use Scene Size to inspect original media resolution without proxies. Keep track of Scene Strip Display shading when using a Sequence Render command, since that output can use the preview shading.

## Adjust placement and timing

- Choose a 2D Cursor pivot when the point needs to be explicit. Use the preview snap targets for borders, center lines or other strips. Move Origin changes the transformation reference without moving the content.
- Use the timeline Preview Range to review a repeated span. An existing range also limits Sequence Render Animation. Box Blade can ripple later strips within the channels it intersects.
- Inspect cache overlays to distinguish raw and final cached frames. Build lower-resolution proxies for playback and return to Scene Size for texture or edge comparisons. The proxy figure documents the independent resolution and overwrite controls.

The [Video Editing chapter reading](FEEDBACK_74_READING.md) covers media setup, strip properties and effects. The evidence in this batch is documentation and figures.
