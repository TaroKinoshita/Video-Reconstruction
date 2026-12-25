# Timeline playback and multi-scene output

The review covers four Blender 5.2 articles and their four supplied figures.
The [source notes](feedback_62_readings.json) preserve the findings by page.
The [figure audit](evidence/feedback_62_figures_5_2_0.json) records the source image hashes.

When checking a shot, identify the window's active scene and the scene
containing the edit. The editor that starts playback determines which
scene plays. Sync Scene Time can update the active scene while scrubbing
over a Scene Strip. Check the strip's Camera or Sequencer input before
interpreting the preview.

Verify the render scene, start/end frames and step after any time
stretch. Time Stretching changes when motion is sampled while the
output boundaries stay fixed. For missing keys, check the Timeline's
selection filter and, for materials, the Shader Editor node selection.
