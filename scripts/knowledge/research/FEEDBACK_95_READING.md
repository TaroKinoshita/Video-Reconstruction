# Blender 5.2 Curves Sculpting and shared brush controls

F95 covers all 15 Curves Sculpting articles, eight shared Brush articles, and four Sculpting & Painting overview, navigation and selection articles. All 23 distinct supplied figures were reviewed. Those figures illustrate the shared brush and selection articles. The Curves Sculpting articles supplied no figures. [Article findings](feedback_95_readings.json)

## Grooming workflow

1. **Check the surface before shaping.** Assign the surface object used by Add and Slide. The sculpt brushes use its original mesh. If roots detach after deformation and the topology still matches, the documented operation is Snap to Deformed Surface. After a topology change, Snap to Nearest Surface finds a new position for each root. Inspect the base cage with Cage Opacity when procedural children obscure the edited strands.
2. **Choose the selection scope.** Select whole curves for strand-level edits or control points for local work. Endpoints requires Control Points selection. Selection Paint normally starts a new selection, Shift extends it and Ctrl subtracts from it.
3. **Choose the brush by what should change.** Add creates a specified number of strands and can inherit length, radius, shape and point count from nearby curves. Density changes spacing between roots, with Count Max limiting sample attempts. Delete removes a whole strand if a segment is in range. Comb preserves segment lengths; Grow/Shrink changes length at the same point count; Snake Hook extends only the tips. Slide moves roots along the surface and turns strands with the surface normal. Puff stands strands up, Pinch gathers them, and Smooth makes nearby segments more parallel.

## Shared controls

- **Asset persistence**. Duplicate an Essentials brush into an editable asset library. Use Save Changes to Asset to keep edits after closing Blender. The manual also shows manual curation from the Blender File Outliner. Unified settings affect the current mode across brushes while preserving individual brush values.
- **Stroke buildup**. Dots follows input events, Space follows distance and Airbrush continues while held. Adjust Strength for Spacing can stabilize the result for Space, Line and Curve. The stroke panel illustrates spacing, jitter, input samples and smoothing controls. The 3D scene spacing option is documented for Sculpt.
- **Falloff and masking**. Sphere uses world-space distance while Projected uses screen distance. Texture Paint uses Projected. The supplied plots range from sharply peaked profiles to a flat-top Constant profile. Face masking restricts Texture, Vertex and Weight Paint to selected faces. Vertex masking restricts Vertex and Weight Paint to selected vertices. View clipping with Alt-B also affects brush strokes and box selection.
- **Texture placement**. Choose Area Plane to project along local normals, View Plane to project from the viewport, and Stencil for a bounded screen-space projection. Texture and Texture Mask have separate roles. The textured stroke example illustrates Tiled mode. Verify the projection before treating an apparent texture stretch as a UV problem.

This review covers documentation and figures. The listed surface and brush behaviors were not exercised in Blender.
