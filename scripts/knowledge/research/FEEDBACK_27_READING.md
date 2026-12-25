# Evaluating matrix nodes on a position and a direction

Twelve Rotation Utilities pages and their eleven supplied figures were
reviewed. The family covers axis alignment, rotation composition,
interpolation and conversion among Euler, axis-angle and quaternion values.
The runtime comparison uses the preceding Matrix Utilities source review
and an Euler to Rotation node for a known angle.

A Geometry Nodes modifier on one point stored named output attributes.
It fed the same components (1, 2, -1) to Transform Point and Transform
Direction. One branch combined translation (10, 20, 30), a 90° Z rotation
and scale (2, 3, 4). The point output was approximately (4, 22, 26), the
direction was (-6, 2, -4), and the inverse returned the original position
within floating-point tolerance. This direction includes nonuniform scale.

With zero Y scale the determinant became zero and Invertible returned
false. Applying the output matrix left the forward-transformed point
unchanged, consistent with the documented identity fallback. A separate
Project Point control used a matrix preserving XYZ and producing W = -2.
The evaluated result (0.5, 1, -0.5) confirms the absolute-W division for
this input. W equal to zero was not tested.

Both editable node graphs reopened with matching output attributes.
Blender reported thumbnail and extension cache write warnings. No renderer,
camera projection convention or normal-transform behavior was tested.
