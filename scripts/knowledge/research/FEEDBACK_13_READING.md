# Exterior brightness and interior fill in an enclosed reading room

Seven lighting and Cycles entries were read in full, including five index
or overview entries, the IES Texture article and the Cycles shader-node
optimization article. All three supplied figures were reviewed. The IES
figure demonstrates directional profile shapes. The optimization notes
document constant folding and branch elimination. The room test uses no
IES profile and makes no shader performance comparison.

The saved curtain room from F11 was rendered with the initial World and
Area controls, then with higher World Strength alone and higher interior
Area power alone. The room, facade, curtains, camera, AgX and exposure were
fixed. The Sun stayed at 9° angular diameter and the practical stayed at
32 W. All three images used Cycles CPU, 32 samples and 640 × 480 pixels.

Raising World Strength from 0.30 to 1.50 moved the facade sample from 61 to
119 while the chair stayed near 44. Raising the Area from 42 W to 105 W with
the World back at baseline lifted the chair from 44 to 70 and the shelf
sample from 40 to 70. The lamp-wall minus far-wall contrast fell from 80
to 49. The visible exterior also brightened from 61 to 71. Floor edge
contrast for baseline, brighter World and stronger Area was about 36, 32
and 29 respectively. Values are display-referred RGB channel means on a
0–255 scale for fixed image regions. Different units and chosen control
ranges prevent an equal-output comparison. The point is to diagnose the
visible change produced by each control in this room.

The stronger interior fill variant reopened with the baseline World and
105 W Area. A thumbnail-cache write error appeared during the successful
save and reopen. A wider aperture, glazing, a different exterior and
subjective quality preferences still require separate testing.
