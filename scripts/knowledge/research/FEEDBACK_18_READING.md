# Snap to Symmetry and Symmetrize on an asymmetric mesh

Seven vertex-editing pages and all 22 unique supplied figures were reviewed.
Rip Vertices and Rip Vertices and Fill share a before image. The source
notes track path and pair selection, cursor extrusion, isolated vertex
extrusion, and rip, extend and fill topology. The runtime study applies
the previously reviewed Snap to Symmetry and Symmetrize documentation.

Four translated and rotated objects shared identical starting mesh data:
seven vertices, a negative-X quad, a positive-X pentagon, a center edge
and deliberately different loop UVs on each side. The two off-plane
pairs had small offsets and the positive side had one unpaired vertex.
Blender RNA exposes the Snap to Symmetry command as `mesh.symmetry_snap`.

Positional matching at threshold 0.12 repaired two pairs and left the
unpaired vertex. Factor 1 used the negative side as source. Factor 0.5
moved both sides to mirrored averages. Threshold 0.01 preserved the
previous offsets. All three invocations returned `FINISHED`, so inspect
positions instead of treating status as a count of repaired pairs. Edges,
faces and all loop UVs stayed unchanged in these tests.

Symmetrize from negative X produced six vertices and two quads, replacing
the pentagon and its UV values. The object transforms remained intact.
All four cases reopened with the same mesh data as before save. The
Blender thumbnail and extension cache write warnings did not prevent the
`.blend` file from saving. No rendered or engine-specific claim is made.
