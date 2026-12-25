# Blender 5.2 Sculpt editing, masks, and gesture tools

F97 covers all five Sculpt Editing articles and seven related tool articles. All 13 distinct supplied figures were reviewed. [Article findings](feedback_97_readings.json)

## Choose what changes

| Desired result | Operation |
|---|---|
| Temporarily isolate part of a sculpt | Use Hide, a Face Set visibility shortcut, or an inside/outside Hide gesture. Alt-H reveals hidden geometry. A Ctrl-hide gesture reveals within its scope, and Polyline Hide has no single-click reveal-all action. |
| Protect part of a visible surface | Use a Mask gesture or generate a stored mask from color, cavity or boundaries. Set Front Faces Only when the mask should apply to view-facing surfaces. Clear Mask affects visible vertices. Clear Sculpt-Mask Data removes the mesh data layer in Object or Edit Mode. |
| Reuse a region later | Create a Face Set from a mask, visible faces or an Edit Mode selection. Initialize by loose parts, materials or an edge attribute when the mesh already has suitable boundaries. |
| Copy a region into a new object | Use Mask Extract or Extract Face Set. Mask Extract offers boundary smoothing, projection onto the sculpt, and an optional Solidify modifier. |
| Cut a region out of the original mesh | Use Mask Slice to remove masked vertices, optionally keep them as a new object, and fill resulting holes. Use a Trim gesture for a Boolean cut when that operation suits the base mesh. |

## Shape a patch before changing topology

Use Line Project when the target is a plane defined by the viewing direction and a drawn line. Check the shaded side and enable Limit to Segment when appropriate. The before/after figures show the selected region flattened while its wireframe is retained. Use Fair Positions for a flat patch with preserved vertex IDs, or Fair Tangency for a smooth curved patch. The ear comparison shows the corresponding difference. Delete Geometry in Edit Face Set removes faces and should be treated as a mesh edit.

For blockout, the Trim example combines Lasso Join, symmetrizing and voxel remeshing. Join leaves the intersecting pieces unfused. Difference cuts, Union fuses intersections, and Line Trim supports Difference only. Exact Difference and Union can be slow on meshes above the documented 100,000-vertex guideline. Choose the solver based on overlap and manifold requirements.

## Expand across a surface

Expand Mask by Topology starts with geodesic distance, with alternatives for edge traversal, diagonals and spherical distance. Expand Mask by Normals follows curvature until a numbered falloff shortcut changes its mode. In Transform tools, a confirmed Expand can place the pivot along the mask border, illustrated at the wrist. For patterned masks, the supplied examples use repeated loops, gradients and recursion. Keep the affected geometry visible and use 3D brush texture mapping if texture distortions are required. Expand Active Face Set uses geodesic distance, and Ctrl snaps the growing set to other sets.

The Hide tool's Line and Polyline reference boxes use mismatched labels. The headings and operator descriptions document the hide behavior. The batch is based on the saved English manual and figures, with no live sculpting test.
