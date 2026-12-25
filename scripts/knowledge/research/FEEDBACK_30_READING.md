# Checking first-surface visibility for in-frame points

Seventeen Geometry Nodes pages and all eighteen figures were reviewed.
They cover attribute operations, material assignment and geometry input
and instancing. Store Named Attribute was already reviewed. The camera
probe uses the previous Raycast source review and the camera-projection
reference procedure from the screen/depth investigation.

A fixed perspective camera formed rays to three candidates. The target
included an opaque foreground quad at Z = 2 and a receiver at Z = 0, with
face IDs 22 and 11. All candidates were in frame with positive axial depth.
Ray length was the camera-to-candidate distance plus 0.001 scene units.
An explicit source link set each ray's start to the camera location.

The occluded center candidate hit ID 22 after 3 units, before the receiver
at 5. The visible candidate hit ID 11 at its expected point and distance
of about 5.099 units. The third ray missed. Its reported distance equaled
the ray limit, and the sampled ID was zero. In a separate unlinked-origin
check, the first two rays started at their candidate field positions and
reported zero-distance hits on the receiver, even with a default vector
assigned in Python. Linking the camera origin corrected the test.

The linked graph reopened with the same evaluated fields. It establishes
first-surface checks against the supplied geometry and does not model
transparent shading, another camera type or tracking uncertainty.

One English MCP search with `include_workflow=true` returned the complete
projection/depth and first-surface cards in that order. Both evidence
references resolved on demand. Fifteen existing tests passed.
