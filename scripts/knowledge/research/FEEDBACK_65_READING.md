# Interface and window-system fundamentals

The batch covers 21 Blender 5.2 articles and 66 supplied figures. The
[page notes](feedback_65_readings.json) preserve menu behavior, selection
and data ownership by source. The [figure audit](evidence/feedback_65_figures_5_2_0.json)
records the inspected source assets.

When checking a property, confirm the editor, region, mode and keymap
before interpreting shortcuts. Property decorators distinguish a key
on the current frame, a key elsewhere and a driver. The relative RNA
path is useful when the data owner is already known. The full path
provides additional context for tracking down the owner.

Before editing a shared material, inspect its users and create a
single-user copy if the edit should affect only the selected object.
Record whether a color transfer uses linear components, perceptual
components or hexadecimal notation. A rendered color sample can also
depend on the view transform and on how the preview is drawn.

The window pages distinguish the active scene and view layer, separate
Sequencer rendering, and the different lifecycles of linked, appended
and packed data. The work in this batch was documentation review.
