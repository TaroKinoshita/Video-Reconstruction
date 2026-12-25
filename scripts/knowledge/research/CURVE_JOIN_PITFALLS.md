# Curve join and handle pitfalls

Evidence: `CURVE_JOIN_READING.md`, raw `evidence/join_probe_5_2_0.json`, compact
`evidence/join_summary_5_2_0.json`, four renders in the join manifest.

| Failure | Check / specific repair |
|---|---|
| Coincident segments remain separate | Join Geometry does not weld; inspect spline/component counts and actual endpoint connectivity |
| Merge applied to curves has no effect | Tested direct curve pass-through remained separate; use an intentional representation-specific workflow |
| Connected merge fails to join loose pieces | Connected mode excludes cross-component welds; All/selection/tolerance are separate choices |
| Selected points do not attach to unselected anchors | Both must be eligible; false points are fully excluded from merging |
| Weld changes desired coordinates/attributes | Joint moved/averaged in the small-gap fixture; inspect conflict policy, not just vertex count |
| Welded mesh branch expected to be one spline | Degree-three mesh became three separate splines; design junction topology deliberately |
| Muted node emits unexpected source | Inspect multi-input sort IDs; Python insertion order did not determine muted branch here |
| Left edit changes right handle | Auto->Aligned coupling can move the other side; use intentional Free behavior and read back both sides |
| Vector edit unexpectedly rounds part of curve | Moved side became Free while the other stayed Vector; inspect post-edit types |
| Position default assignment seems ignored | Hidden implicit Position used its field; explicitly link intended constant/vector field |
| Global/world and control-relative positions mixed | Read Relative mode and owner transform; tested nodes used local geometry coordinates |

## Yes/no questions and repairs

- Is the intended connection free of the selected internal seam? If no, inspect
  separate splines/caps and actual connectivity. The two-source render pair checked;
  a good image still does not prove welded topology or surface validity.
- Is the curve shape sharp/smooth where intended? If no, inspect handle types
  and required path geometry. Vector/Auto pair rendered; no automatic clearance proof.
- After a one-sided handle edit, does the opposite segment retain intended shape?
  If no, inspect coupling and readback. Numeric-only, no offset render claim.
- Does a branch look like a modeled junction from alternate views? If no, model
  the junction explicitly rather than assuming Mesh to Curve provides a union.
  Proposed check only; no branch-junction render or implementation here.

Do not collapse unrelated editable props to obtain a path weld. The tested mesh
bridge produces POLY geometry; retain source controls where future Bezier editing
is needed. Volume, general curved joins, NURBS conversions, animation, masks and
attribute semantics require more validation.
