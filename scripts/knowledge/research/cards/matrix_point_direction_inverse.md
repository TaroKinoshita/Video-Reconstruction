# Transform points and directions and check matrix inversion

- Confirm whether the input is a position, direction or projected point. Use Transform Point for positions and Transform Direction when translation should have no effect. Direction still inherits scale, so normalize separately when a unit vector is required.
- In Blender 5.2, a Z rotation of 90°, scale `(2,3,4)` and translation `(10,20,30)` changed `(1,2,-1)` to point `(4,22,26)` and direction `(-6,2,-4)`.
- Inspect Invert Matrix's Invertible output before using the matrix for a world-to-local conversion. The regular case recovered the starting point. Zero Y scale gave determinant zero and Invertible false. The fallback left the transformed point unchanged because the returned matrix was identity.
- For an intended projective divide, use Project Point. A control matrix yielding W = -2 returned half the XYZ coordinates with their signs preserved, consistent with division by absolute W.
- Store or inspect diagnostic values at the intended geometry domain. Recheck the transform order, scale and space before using the result in placement or projection.
- Scope. Blender 5.2.0 LTS, Geometry Nodes, one point, two TRS cases and one projective control. Near-singular accuracy, W = 0, normal transforms, and camera conventions require separate checks.
- See `../FEEDBACK_27_READING.md` for the editable node fixture and measured attributes.
