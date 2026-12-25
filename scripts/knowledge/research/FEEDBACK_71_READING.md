# Blender 5.2 manual close reading, batch 71

Reviewed on 2026-12-13 JST. The batch covers 30 compositor articles and 92 distinct supplied figures from the local English Blender 5.2 manual. The per-article notes are in [feedback_71_readings.json](feedback_71_readings.json). The [figure manifest](evidence/feedback_71_figures_5_2_0.json) records the source figures.

## Compositor input nodes

- Blank Image establishes a pixel domain. Bokeh Image generates an aperture kernel to use with Bokeh Blur. The example node graph shows how the aperture branch feeds the blur.
- The constant nodes expose typed values. The unconnected Menu example shows why the connected socket matters: its label is undefined until Blender has a menu definition.
- Use Active Camera as an object source, Camera Info for projection and lens settings, and Object Info for world transforms. Sequencer Strip Info reports timeline and 2D transform data in the compositor modifier evaluation context. The separate sockets are shown in the node figures.
- String to Image makes a grayscale text image with pixel sizing, alignment and word wrapping. Font provides a shared data-block for repeated labels.

## Compositor texture nodes

- Gabor's comparison figures show the tighter bands produced by higher Frequency, the interaction between phase and intensity, and how isotropic output changes the directional pattern. The source also illustrates reconstructing Value from Phase and Intensity.
- The Noise figures compare octave-combination modes and show a regular sample lattice yielding a constant value. Offset, rescale or change the dimensionality for lattice coincidences. Rotation is the documented workaround for the illustrated banding case.
- The Voronoi figure sequences distinguish distance and color smoothing, distance metrics, and the alignment that appears as Randomness approaches zero. Distance to Edge followed by a threshold yields a boundary mask. The source illustrates beveled cells and hammered metal as different uses of related outputs.
- Wave examples compare directional bands, rings and distortion. White Noise examples show visible changes from removing an input component, shifting the input or eliminating negative zero. Evaluate hard boundaries on the intended compositor output grid.

Evidence comes from the manual text and its supplied examples. This batch was a documentation review.
