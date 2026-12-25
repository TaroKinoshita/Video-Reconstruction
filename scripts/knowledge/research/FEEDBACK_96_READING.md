# Blender 5.2 mesh Sculpting foundations and tool settings

F96 covers 18 English articles and 20 distinct supplied figures. The batch includes the entire Sculpting Introduction and Tool Settings sections, plus the chapter index and Auto-Masking controls. [Article findings](feedback_96_readings.json)

## Choose a topology strategy before sculpting

| Need | Documented approach and trade-off |
|---|---|
| Merge overlapping forms and even out density during blockout | Use **Voxel Remesh** on an enclosed volume. The voxel-grid figure shows how to preview object-space resolution. Smaller voxels cost more geometry. The operator rebuilds the original mesh, and Preserve can reproject masks, Face Sets and color attributes. Inspect UV and rig-related data before using it on a prepared asset. |
| Add resolution only where the brush needs it | Use **Dyntopo**. Relative Detail depends on viewport zoom, Constant Detail is set in object units, Brush Detail follows radius, and Manual applies changes only through Flood Fill. Test the tool scope before using it on a mesh with existing UVs, color attributes or Face Sets. |
| Preserve a clean base and move between broad edits and high-resolution detail | Use **Multiresolution** on stable quad topology. Lower levels support proportion changes and higher levels support surface detail. Preserve base topology after subdivision. Voxel Remesh is unavailable on an object with Multiresolution. |

R previews the current resolution control, and Ctrl-R has different effects depending on whether Dyntopo is active. The Dyntopo settings page documents Detail Flood Fill for Constant and Manual modes. The adaptive-resolution figures illustrate a remeshed merge, the voxel grid, local Dyntopo detail, and a quad Multires base.

## Protect a region and control the operation

- **Hide** removes faces from sculptable geometry. A vertex **Mask** protects the surface in proportion to mask strength. **Face Sets** group faces and give repeatable regions to isolate or use for auto-masking. The mask and Face Set figures show their separate overlays and controls.
- **Auto-Masking** is recalculated when a stroke starts. Combine Topology, Face Sets, boundary or normal options for the required scope. View Normal tests the viewing direction; Area Normal uses the surface where the stroke starts. Convert a boundary or cavity auto-mask to a stored mask to inspect it.
- **Filters** affect visible, unmasked vertices across the mesh. Use the right auto-masking scope if the filter should touch only one region. **Gestures** immediately affect a drawn region. A Line gesture extends beyond its endpoints unless Limit to Segment is enabled.
- **Sculpt cloth** is useful for broad drapes and folds. The even topology sets the practical fold scale, masked vertices act as pins, and the mode's gravity applies. The supplied drape figure documents the tool's intended use; it does not demonstrate a full cloth simulation setup.
- **Sculpt transforms** use their own movable pivot. Alt-Q switches between separate Sculpt targets under the cursor. If using a joined mesh, verify Face Set assignments before relying on them to isolate parts.

These findings are based on the saved English manual and figures. No geometry, cloth, or rendering test was performed.
