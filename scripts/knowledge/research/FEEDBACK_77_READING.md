# Blender 5.2 manual close reading, batch 77

Reviewed on 2026-12-14 JST. Thirteen articles and 20 distinct supplied figures complete the View Layers & Passes and Render Output sections. See the [article findings](feedback_77_readings.json) and [figure manifest](evidence/feedback_77_figures_5_2_0.json).

## Isolate layers for plate matching

- Set collection participation per view layer and enable the required passes on that layer. The supplied diagram shows several layers sharing collections. An override can use a neutral material or a different world without changing the main scene.
- Separate a layer's Use for Rendering setting from the editor's Render Single Layer setting. The manual says command-line rendering ignores Render Single Layer. The layer sample override depends on the chosen engine and the Cycles Layer Samples policy.

## Export and verify the result

- Choose which scene or Sequencer metadata identifies an output. A visible stamp is baked into the image when Burn into Image is enabled, while embedded metadata depends on the file format. The supplied panel image and prose show different controls for choosing the source.
- In stereo output, distinguish eye spacing and convergence from display and file packing. The anaglyph and side-by-side examples show different delivery layouts. Separate lossless images and multi-view OpenEXR preserve per-view data under the documented conditions.
- The current scene determines which views the compositor produces. Use Switch View when the eye images need separate node processing. The supplied node example shows individual previews alongside their combined output.
- Audio rendering allows separate channel files. The Speaker article uses an NLA sound strip to place the start time and plays the length of the source file.

Evidence comes from the manual and its supplied examples.
