# Blender 5.2 UV Editor, Image Editor, and Outliner

F100 reviews 20 English articles and 15 distinct supplied figures, completing the unread articles in all three editor sections. [Article findings](feedback_100_readings.json)

## Diagnose UV layout before editing the texture

- Confirm the active UV map and check whether Sync Selection is on. With Sync off, only UVs of mesh-selected faces are shown. Sticky Shared Location selects corners at the same mesh vertex and UV coordinates. Shared Vertex can also pick corners across a UV split. Select Split alters the selection without splitting the mesh.
- Use Select Overlap to locate shared UV area before baking, Winding to find mirrored regions, and Tile to select faces in the tile under the 2D cursor. To inspect distortion, use a checker grid, then compare Angle and Area stretch overlays. The dome figure illustrates unequal checker sizes on the surface.
- Use Grid for absolute grid points, Increment for grid-sized moves relative to the starting position, and Vertex for another UV vertex. Check Pixel Coordinates and the lower-left origin when positioning the cursor numerically.

## Inspect and persist image data

- Use the Render Result slot, view layer and pass selectors to compare renders. Use the Viewer Node image for compositor intermediates. Open Cached Render requires Cache Result to have been enabled before the original render.
- Inspect Color & Alpha, Alpha or an individual channel. The sampler reports source RGBA and color-managed RGB separately. The histogram summarizes the image, the waveform preserves horizontal position, and the vectorscope separates hue from saturation.
- Save still renders explicitly. Save All Images saves edits and repacks packed images. For an external edit, use Reload when the source has been saved. Check Detect Sequences and Detect UDIMs before opening a file with a numbered name.

## Trace Outliner visibility and data ownership

| Symptom or goal | Check |
|---|---|
| Visible in the viewport and missing in the render | Check the render camera toggle and active view-layer collection membership. Holdout cuts transparency, and Cycles Indirect Only keeps indirect contributions. |
| Hidden after using Alt-H | Check the monitor toggle and collection exclusion. The eye is a current-view-layer viewport hide. The monitor disables evaluation in the viewport and carries over when linked or appended. |
| Remove one use or change all uses of data | Unlink removes the current use. Delete removes all usages. Remap Users substitutes all references to the selected data-block. |
| Duplicate an object independently or share its mesh | A viewport drop of the object row creates a duplicate with independent object data. Dropping its data row makes a linked duplicate. In the Outliner, Ctrl-drag adds collection membership. |
| Reorder or copy modifiers | Drag an individual item to reorder or copy it. Dropping the whole stack on another object replaces its existing stack. |

This review covers the supplied manual and figures. The editor operations were not exercised in Blender.
