# Merge by Distance on close panel boundaries

Seven pages and all 37 supplied figures were reviewed. They cover Clean Up,
Convex Hull, the mesh and vertex indexes, Knife Project, the Weights pointer
and Bevel. The runtime study exercises the two native Clean Up operations
covered by the manual. The remaining tools were reviewed from documentation.

The original mesh has three disconnected quads, distinct face-corner UV
ranges, and two gaps along the local X axis. One gap is 0.002 local units
and should join. The other is 0.010 and should remain a deliberate opening.
All vertices were selected. The Merge by Distance thresholds 0.001, 0.003
and 0.012 produced zero, one and two shared edges respectively. Vertex counts
went from 12 to 12, 10 and 8. The face count stayed at three and the loop UV
coordinates were identical before and after each operation.

At unapplied X scale 10 the same 0.003 threshold still joined the first
boundary, whose world-space gap was 0.020. Degenerate Dissolve at 0.012
left the disconnected edges alone. These observations distinguish lost
geometric clearance from UV continuity and confirm the local-distance
behavior for the tested axis and transforms.

All five cases reopened with the same topology, UVs and scale as before
saving. Blender reported thumbnail and extension cache write warnings.
Only mesh data was measured. Edge seam flags, custom normals, material
boundaries, nonmanifold input and image quality were outside this study.
