# Compare view exposure with local fill in the same room

Seven shader-closure entries and all 31 supplied figures were reviewed. The
set covers the shader index, Hair, Principled Hair, Metallic, Subsurface
Scattering, Toon and Principled Volume. The room comparison does not use
these closures as changing variables. Its exposure control is described in
the previously reviewed Displays and Views entry, which scales before
display conversion.

The F11 room was rendered once at 42 W Area fill. The same Render Result
was exported at 0, +0.75, +1 and +1.25 stops with AgX, no look and gamma 1.
The existing F13 105 W fill render was reused at zero stops. The zero-stop
export differed from the matching F13 baseline by one code level in two
channel samples across the image. All settings that affect the render were
common to those comparisons except Area power.

The closest exported chair sample to the fill comparison was +1 stop. The
chair, facade and shade means were about 68, 90 and 202, compared to 70, 71
and 185 in the stronger-fill case. The lamp-wall minus far-wall contrast
was about 81 under +1 and 49 under stronger fill. Those are display RGB
channel means in fixed image regions on a 0–255 scale. The chair values
are within three levels of each other and remain an approximate match.
Both comparisons brightened the room by eye. The full-frame exposure change
lifted the visible exterior and shade more in this fixture.

This verifies a workflow for inspecting a still shot with one render per
light setup. Highlight clipping thresholds, color accuracy, animation and
quality preference were not measured. The script exports PNGs and leaves
the source project unchanged.
