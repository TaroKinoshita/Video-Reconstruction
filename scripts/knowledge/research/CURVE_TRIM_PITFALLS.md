# Trim, direction and interval pitfalls

Evidence: `CURVE_TRIM_READING.md`, raw `evidence/trim_probe_5_2_0.json`, compact
`evidence/trim_summary_5_2_0.json`, four renders in the trim manifest.

| Failure | Check / specific repair |
|---|---|
| Factor .25 confused with .25 m | Check Trim mode and active Start/End inputs; measured endpoints differ |
| Assigned interval has no effect | Inspect available sockets, linked status and identifier; explicit inactive assignments were ignored |
| Start > End mistaken for reversed interval | Actual/documented result is one point at Start; use Reverse deliberately if needed |
| Same settings cut from the other end | Reverse changes directed start; do not reorder Reverse/Trim blindly |
| Multiple splines get wrong spacing | Use per-spline length, not global Curve Length, for per-spline counts |
| Length target assumed exact | Tested trim-to-integer-multiple + explicit Count left the remainder and achieved straight local distances within tolerance |
| Closed source opened as a “neutral” workaround | Removing closure changes total length and factor meaning; inspect intended seam and resulting geometry |
| Endpoint Selection treated as open topology | It selected first/last controls on the cyclic square too; inspect cyclic state separately |
| Same profile positions assumed same normals | Profile reversal flipped signed volume while positions/connectivity counts matched |
| Built-in cyclic overwritten for diagnostics | Use a separate diagnostic attribute and correct domain; inspect transfer after conversion |

## Yes/no questions and repairs

- Do repeated fittings show the intended spacing and remainder gap? If no, inspect
  per-spline count/trim length rather than only the Length target. Rendered straight
  control checked; exact arc intervals and collision safety remain pending.
- Is the intended portion retained at the intended seam? If no, inspect cyclic
  state, directed start and Open/Trim/Reverse order. Cyclic-order pair rendered.
- Are end pieces attached only to physical open ends? If no, check cyclic state
  as well as Endpoint Selection. Proposed production check; no fitting system built.
- Does a reversed profile retain the intended visible side? If no, inspect winding
  and normal orientation. Numeric signed-volume control only; no reversal render.

A correct-looking image cannot prove winding, exact arc distance or persistent
instance identity under count changes. The tested interval recipe uses straight
positive-length POLY geometry at unit Object scale. Wrapped ranges, arbitrary
curvature, Bezier/NURBS trim types, animated frames and floating-point thresholds
at exact integer multiples require additional validation.
