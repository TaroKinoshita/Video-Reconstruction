# Blender 5.2 transform controls and viewport tools

F102 reviews the final 20 3D Viewport articles and 50 distinct supplied figures. [Article findings](feedback_102_readings.json)

## Set the axis, pivot, and snap independently

| Question | Control |
|---|---|
| Which direction should the movement follow? | Use Global for world axes, Local for the object's axes, or Normal in Edit Mode to align Z to selected normals. Cursor uses the cursor's rotation. Parent follows the parent's axes. The rotated-object figures show why the same axis key can have different results. |
| Where should rotation or scaling be centered? | Use 3D Cursor for a placed hinge or wheel center, Active Element for a chosen origin or center, and Individual Origins for separate pieces. Bounding Box Center uses extents; Median averages origins or vertices and can shift toward dense geometry. |
| Which point should touch the target? | Snap Base chooses a corner/vertex, transform center, median, or active element. Set the center to the 3D Cursor when a manually chosen snap base is needed. Snap Target selects where the base goes. |
| Should each element conform separately? | Face Project uses viewing direction. Face Nearest uses nearby surfaces and can reach occluded geometry. Use Same Target when maintaining the original nearest object matters, and check target filters and the affected transform types. |

The cursor's location and rotation can be entered in the Sidebar. The Cursor tool offers view, surface and transform alignment. The orthographic pair in the manual shows how to verify placement in depth from a second view.

## Control influence and dimensions

- Use Proportional Editing for nearby unselected elements and adjust radius during the transform. Connected Only follows topology in Edit Mode and helps avoid shifting a nearby disconnected or topologically distant feature. Projected from View ignores depth. Both the illustrated falloff profile and radius influence the shape.
- Interactive primitives use a base drag followed by a height setting. Choose placement depth separately from orientation and confirm Edge or Center placement and fixed or free proportions. The cone and cylinder offer cap topology settings. An icosphere's face count quadruples with each subdivision level.
- Use Measure with Ctrl for vertex or edge snaps, and Shift for thickness between parallel faces. Check scene units before comparing dimensions. Direct rulers and the automatic Edit Mode measurement overlay serve different inspection tasks.

These findings are based on the saved English manual and figures. No transforms, measurements, or animation were executed in Blender.
