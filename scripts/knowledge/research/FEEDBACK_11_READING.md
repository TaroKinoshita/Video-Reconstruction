# Window shadow softness and local practical illumination

Seven shader color articles and all thirteen supplied figures were reviewed.
Combine and Separate Color work in a selected channel model. Invert, RGB
Curves and RGB to BW act on color signals. The RGB Curves examples use
Compositor-only controls in several screenshots. Shader to RGB is EEVEE-only,
and Wavelength uses nanometers. The room comparison uses neither grading
nodes nor Shader to RGB. The existing Light Objects reading defines Sun
Angle as an angular diameter. Its Point Light controls apply to the practical.

The saved curtain room was rendered in a four-case grid with Sun Angle at
0.8° and 9° crossed with the warm Point at 32 W and 0 W. The emissive shade
stayed active. The Sun direction, strength, fill, geometry, curtains and AgX
were held fixed. Cycles CPU ran at 640 × 480 with 32 samples. The broad-angle
setting was chosen to make the change visible and is fixture-specific.

At 0.8° the window divided the light patch into recognizable shapes. At 9°
those shapes merged into a soft pool. For the lit-lamp comparison the
inside/outside floor sample difference fell from about 58 to 36 RGB levels.
At either angle the warm wall-pool sample rose from about 55 to 146–147 with
the Point enabled. The shade stayed near 177 and the far wall changed by
about three levels. These are averages of three display RGB channels in
fixed pixel boxes, expressed on a 0–255 scale. The rendered wall and table
also showed the local change by eye.

The wide-angle lit-lamp variant reopened with the tested Sun Angle and
Point power. Blender reported a thumbnail cache write error and saved the
scene successfully. The shape and locality tests support matching a reference
with independent controls. Subjective mood preference, motion, and transfer
to a glazed room are still untested.
