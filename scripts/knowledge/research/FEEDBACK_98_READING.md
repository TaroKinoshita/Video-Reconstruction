# Blender 5.2 Sculpting tools and deformation brushes

F98 covers 15 English articles and ten distinct supplied figures. The batch completes the Sculpting toolbar and associated Tools pages, with eight additional deformation and cloth brush references. [Article findings](feedback_98_readings.json)

## Choose the deformation that matches the target

| Need | Documented controls |
|---|---|
| Move a local volume or adjust proportions | **Grab** captures vertices when the stroke starts. Grab Active Vertex adds a base-cage overlay and gives the active vertex full influence. Grab Silhouette works on the side identified from the view and stroke start. Projected falloff can reach farther in depth, including overlapping geometry. Use **Thumb** for motion along the surface's area plane. |
| Pull a long shape | **Snake Hook** picks up and releases geometry during the stroke. Rake rotates it along the path and Magnify can counter volume loss. **Elastic Deform** is useful for soft response, with more localized Grab variants and a Volume Preservation setting that can increase bulging. |
| Bend or twist a sleeve or hem | **Boundary** targets the nearest open edge. Edges adjacent to hidden faces also count. Check the highlighted edge before dragging. Bend and Expand favor evenly distributed quads. Constant, radius-limited and periodic falloffs give different coverage along the edge. |
| Pose a mesh without building a rig | **Pose** locates its rotation origins from topology or Face Sets. Face Sets mode can allocate a segment per group, while Face Sets FK uses the set under the cursor. Set the origin offset, segment count and anchor before posing. Disabling Connected Only can include loose parts, with Max Element Distance controlling their search. |
| Transform an isolated region | **Move**, **Rotate**, **Scale** and **Transform** act on unmasked geometry. All Vertices uses the whole eligible region, while Elastic uses the cursor radius. The sculpt pivot is set separately and moves with the result. |

## Separate local cloth strokes from area-wide filters

- **Cloth Brush** offers a stationary local simulation, a brush-following Dynamic region or Global simulation. Smaller radii reduce work. Use Simulation Falloff and Pin Simulation Boundary to control the transition. Persistent reuses the base between strokes; Set Persistent Base lets another layer of deformation start from the revised shape.
- For contact with another object, the Cloth Brush and the previously reviewed Cloth Filter both require **Use Collisions** and **Collision physics** on the collider. For broad cloth operations, Cloth Filter exposes gravity, inflate, expand, pinch and scale, with a choice of force axes and Local, World or View orientation. Masks can pin vertices, and Use Face Sets limits the applied force to the set under the cursor.
- **Mesh Filter** smooths or deforms the visible unmasked area. Use Surface Smooth and its Shape Preservation setting when volume matters, Relax for uneven quad distribution, and Relax Face Sets for jagged boundaries. Confirm the local/world/view reference for axis-limited deformation.
- **Color Filter** changes the active Color Attribute. Fill uses the active or unified paint color, and Ctrl-LMB uses the secondary color. Its broader corrections cover hue, saturation, value, brightness, contrast and per-channel adjustments. Check the active attribute and mask before a fill.

The four Grab images illustrate ordinary sculpting, active vertex cage, silhouette restriction and projected falloff. The six toolbar images locate the controls across their tool groups. The manual also notes that the interactive primitive tools are unavailable with Dyntopo or an active Multiresolution modifier.

These are documentation findings. No cloth simulation or mesh deformation was performed.
