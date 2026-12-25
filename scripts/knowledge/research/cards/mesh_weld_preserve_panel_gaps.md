# Join intended mesh seams and preserve small panel gaps

- Measure the separation of vertices that should connect and the smallest intentional gap in the operation's coordinate space. Limit the vertex selection to the area that should weld.
- In Blender 5.2 Edit Mode, `bpy.ops.mesh.remove_doubles(threshold=...)` is Merge by Distance. It can connect originally disconnected boundaries. Degenerate Dissolve collapses short existing edges and left the disconnected panels unchanged here.
- Start below the intended gap and check for the expected shared edge. The test distances were 0.002 and 0.010 local units. Threshold 0.001 joined neither, 0.003 joined only the intended boundary, and 0.012 closed both.
- Check object scale before using world-space measurements. With unapplied X scale 10, threshold 0.003 still joined the boundary that appeared 0.020 units apart in world space.
- Inspect connectivity and loop UVs separately. Both sides of the new shared edge kept their separate face-corner UV coordinates in the fixture. The three original faces survived even when the intentional geometry gap was lost.
- Scope. Blender 5.2.0 LTS Edit Mode, all vertices selected on three planar quads. Custom split normals, seam marks, other attributes and nonmanifold meshes need their own checks.
- See `../FEEDBACK_19_READING.md` for five saved cases and measured topology.
