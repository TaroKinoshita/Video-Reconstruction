# Primitive and bend pitfalls

Evidence: `CURVE_BENDS_READING.md`, raw `evidence/bends_probe_5_2_0.json`, compact
`evidence/bends_summary_5_2_0.json`, five PNG records in the bends manifest.

| Failure | Check / specific repair |
|---|---|
| Bend radius changed but pipe thickness wrong | Record path Fillet/Arc radius separately from circular profile radius |
| “Rounded” corner still visibly angular | Increase path Fillet Count or actual Bezier evaluation; smooth shading cannot repair silhouette |
| Bezier mode has no resolution response | Inspect source spline type; tested POLY remained POLY in Bezier mode |
| Limit Radius leaves a seam | Check duplicate samples/zero-length edges and actual clearance; .18 m instead of .3 m removed the selected defect |
| Large fillets reverse local path traversal | Inspect neighboring corner radius consumption; reduce radius or redesign spacing |
| Correct endpoints but wrong Bezier bulge | Check Position vs Offset handles; subtract the corresponding endpoint when converting |
| Quadratic curve misses Middle | Middle is a shaping control, not an interpolation point |
| Arc resolution treated like every primitive | Tested Arc counted vertices, whereas quadratic/cubic resolution counted edges |
| Connect Center mistaken for end caps | It adds radial path edges and makes a closed sector path; it is not swept tube capping |
| Invert Arc mistaken for reverse direction | It chose the complementary route with the same endpoints; Reverse is a different operation |

## Yes/no questions and repairs

- Is the visible bend silhouette smooth enough? If no, increase the appropriate
  path sample budget. Poly Count pair rendered; no calibrated pixel-error threshold.
- Are close bends free of the selected fold/seam? If no, inspect backtracking and
  zero-length edges, reduce to a feasible radius and re-render. Three-control repair
  comparison checked; no arbitrary self-intersection or manufacturing certificate.
- Does the Bezier bulge stay inside intended clearance, not just hit endpoints?
  If no, inspect handle coordinate convention. Numeric-only, no Bezier render.
- Is Arc routed along the intended short/long path without unintended center edges?
  If no, inspect Invert/Connect Center separately. Numeric-only control.

World transforms, multi-piece joins, physical hollow walls, branch junctions,
all corner angles/field masks, NURBS and animation remain pending. A good-looking
surface cannot establish an exact circle, valid welding or safe physical clearance.
