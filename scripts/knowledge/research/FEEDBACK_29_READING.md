# Camera screen and depth round-trip checks in Geometry Nodes

Ten pages in Geometry Nodes sampling and selection and all eleven supplied
figures were reviewed. Sample Index was already reviewed. The camera test
uses the earlier Vector Utilities pages. In the installed binary, the two
camera functions are Geometry Node Group assets in the bundled Essentials
library. The test appended those groups and stored their evaluated fields.

A camera at (0, 0, 5) viewed six known points. With a perspective camera,
depth unclamped and an identity modifier owner, all five forward points
reconstructed within 0.00002 local units, including a point outside the
image whose normalized X was about 2.17. Depth is separate from view bounds.
Setting Clamp Depth moved depths of 0.05 and 17 to the clip limits 0.1 and
10. Screen coordinates stayed fixed, and the reconstructed positions changed.
The behind-camera point had signed view depth -1 in the Python control
but returned +1 from the asset and reconstructed in front of the camera.

Feeding raw Position on a translated probe gave the original screen
coordinate instead of the shifted world coordinate. Applying the known
object translation before projection matched the world-coordinate Python
reference and recovered the original local position. This directly tested
translation only, with no owner rotation or nonuniform scale.

The orthographic forward coordinates of the center matched the Python
reference and depth was 5. The bundled inverse returned Z near -4.9 rather
than the original Z of 0 in this fixture. A separate orthographic control
interpolated the camera frame's local X and Y from the normalized values,
used local Z = minus signed view depth, then applied the camera world
matrix. It recovered all six known coordinates within 0.000001 units.
Visibility and behind-camera rejection remain application checks.

The saved probes reopened with matching output attributes. No
renderer, camera tracking, calibration or distortion was tested.
