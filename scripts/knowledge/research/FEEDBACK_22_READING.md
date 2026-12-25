# Hook controls and vertex-parent attachments

Seven deform modifier pages and all 33 supplied figures were reviewed. The
set covers the index, Armature, Hook, Laplacian Deform, Volume Displace,
Warp and Wave. The runtime study combines the new Hook modifier reading
with the earlier Make Vertex Parent source.

A four-vertex mesh has a triangular face and an unbound control vertex.
A Hook on the first three original indices follows a separate Empty.
Three new Empty children have zero local offsets and use Object, one-vertex
and three-vertex parenting respectively. The controller translated by
(0.25, -0.10, 0.20) and rotated 45° about Z between the two recorded poses.

The evaluated triangle moved while the mesh's base vertices and unbound
vertex stayed fixed. The ordinary Object child stayed at its rest pose.
The one-vertex child matched the first evaluated vertex, with no change
to orientation. The three-vertex child matched the triangle centroid and
rotated 45°. Its new center was approximately (0.25, 0.3714, 0.20).

The moved pose, parent modes and vertex bindings survived reopening the
editable file. Thumbnail and extension cache write warnings appeared
during the successful save. This measures a pair of poses in a simple
fixture. It leaves continuous animation, existing child offsets and
topology-changing modifier stacks outside the comparison.
