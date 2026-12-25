# Check camera visibility using the first modeled surface

- First check normalized image bounds and signed depth. A projected point inside the frame may still be hidden or missing from the target geometry.
- For a perspective fixture, connect the camera position explicitly to Raycast Source Position. Feed normalized candidate-minus-camera direction. Put camera, candidate and target mesh in a common space. Without the link, the tested node used the field's Position, yielding misleading self-hits at distance zero.
- Set ray length to the Euclidean camera-to-candidate distance plus a small tested tolerance. Keep axial view depth separate from ray length. Use `Is Hit` before reading the sampled surface ID, position or distance.
- A first hit before the intended distance means a nearer modeled surface blocked the ray. A hit at the expected point is consistent with geometric visibility. A miss returned Ray Length as Hit Distance, so distance alone did not identify success.
- The in-frame control gave foreground ID 22 at distance 3 for a target at distance 5; visible ID 11 at distance about 5.099; and a miss with the default ID. Confirm acceptable hit precision and intended mesh components before applying.
- Scope. Blender 5.2.0 LTS, identity probe and target transforms, two opaque planar surfaces and one fixed perspective camera. Render transparency, occlusion by unmodeled content and orthographic ray origins are outside this result.
- See `../FEEDBACK_30_READING.md` for the node fixture and measured positions.
