# Weighted bevel beside a narrow panel strip

Seven mesh transformation pages and all twelve supplied figures were
reviewed. The source notes cover transform navigation, Push/Pull, Randomize,
circle fitting, spherizing and Warp. This runtime study uses the previously
reviewed Bevel documentation and the Bevel modifier.

A closed 1 m long panel fixture carried full edge weight on one long front
edge. Each modifier used Offset and three segments. The compared profiles
had no adjacent strip constraint, a 6 mm strip, or a 40 mm strip. The
evaluated bevel faces supplied the top setback, and the original strip's
assigned material slot identified its evaluated face for an area check.

At a requested 20 mm width, the plain panel reached an actual 20 mm setback.
With a 6 mm strip the actual setback reached 6 mm and the strip became one
zero-area face. This occurred with Clamp Overlap enabled and disabled in
this profile. Reducing the request to 4 mm left a strip area of 0.002 m².
Widening the strip to 40 mm retained the 20 mm setback and 0.020 m² of
strip area. All five modifier settings and geometry measurements survived
saving and reopening the editable scene.

This establishes an evaluated-geometry check for this weighted edge setup.
Rendering, custom normals, alternative bevel profiles and the visual quality
of furniture highlights were outside the comparison. Blender's thumbnail
and extension cache writes reported warnings while the project save succeeded.
