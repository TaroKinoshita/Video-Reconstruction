# Space round trim along an open circular arc

**Use when** brass nailheads overlap on a curved rail or one end of the row has an odd gap.

1. Measure the circular centerline radius (r), usable arc length (L), and the head diameter (D) in the plane of the arc.
2. Reserve an equal center margin (m) at both cut ends. Include room for the head radius and any bevel or edge reveal.
3. For minimum head gap (g), compute the minimum arc interval `s_min = 2*r*asin((D+g)/(2*r))`. The inverse sine uses radians and the result is a length. A chord cannot exceed the circle diameter.
4. Fit `floor((L-2*m)/s_min)` intervals and place one more head than intervals, spaced uniformly between the two reserved positions. If no interval fits, use one centered head only if it meets the end margins.
5. Verify the smallest actual center-to-center chord minus head diameter and check both ends in the render. Keep the prototype linked for later edits.

- **Required before final render.** Run the [trim checker and command example](../../../../docs/CHECK_CIRCULAR_TRIM_END_CLEARANCE.md). An apparently even row can still have overlapping footprints along the curve.

**Scope** Uses equal round footprints on an open circular arc. For irregular paths or elongated parts, measure actual world-space clearance between the relevant parts.

[Matched renders and editable rail](../FEEDBACK_49_READING.md)
