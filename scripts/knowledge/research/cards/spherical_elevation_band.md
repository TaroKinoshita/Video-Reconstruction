# Put a spherical band at the intended elevation

**Use when** a spherical band climbs toward the pole, a latitude stripe is too high, or a spherical angle is off by 90 degrees.

1. In Blender 5.2, load Separate Spherical and Combine Spherical as Essentials node groups for the current editor.
2. With the direction centered on the sphere and Z as local up, check that +X yields Theta = 0°, +Z yields +90°, and −Z yields −90°.
3. If the design measures downward from +Z, convert before wiring the shader. Use elevation = 90° − colatitude. Pass radians when setting angle sockets in Python.
4. For a latitude stripe, compare Theta to the intended elevation with an angular tolerance. Use centered Object coordinates or an equivalent centered vector.
5. Test the stripe at the shot camera. For a tilted asset, use the asset's local frame and check that the coordinate reference follows the sphere.

**Check** that +X is on the equator and the band appears at the design elevation. For example, 70° from +Z is 20° above the equator.

[Runtime values and matched renders](../FEEDBACK_47_READING.md)
