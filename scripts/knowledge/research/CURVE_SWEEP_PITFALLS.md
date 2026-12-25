# Curve sweep pitfalls and visual checks

Evidence: `CURVE_SWEEP_READING.md`, `evidence/curves_probe_5_2_0.json` and six
renders in `evidence/curves_renders_5_2_0.json`.

| Failure | Check and specific repair |
|---|---|
| Tube twice intended diameter | `bevel_depth` is radius excluding Extrude; check point radii, Object scale and sampled section |
| Round tube becomes oval | Inspect nonuniform Object scale; build intended physical section in local data or apply deliberate transforms |
| Higher curve resolution does not smooth the section | Path `resolution_u` and `bevel_resolution` are separate budgets |
| Fill Caps looks sealed but topology is open | Inspect evaluated boundary/nonmanifold edges and coincident rims; weld only intended same-surface vertices in a copy with scale-aware tolerance |
| Taper stays constant | Check graph order and actual endpoint radii; tested ascending worked, descending did not despite source instruction |
| Stem unexpectedly thick/thin | Record OVERRIDE/MULTIPLY/ADD along with point radius and graph scale; mode alone is incomplete |
| GN Set Curve Radius seems ineffective | With Curve to Mesh Scale=1, explicitly connect Radius or desired field to Scale |
| Curve to Mesh has no visible surface | Check Profile Curve; no profile generated a loose edge, not a tube |
| Fill Caps does not close an open GN profile | Profile must be cyclic; verify boundary count rather than the checkbox alone |
| Modified bevel profile has no effect | Legacy bevel uses original profile; use an intentionally evaluated GN profile workflow if needed |
| Trim section rotates unexpectedly | Check local XY profile, point tilt and 3D twist frame; general twist handling remains pending |

## Yes/no questions and repairs

- Is the visible end capped when it should be? If no, enable the relevant cap
  setting and verify cyclic GN profile. Open/capped appearance was rendered; a yes
  still does not certify welding, thickness or a valid closed solid.
- Does the stem/tube taper toward the intended end? If no, check graph direction,
  endpoint response and taper mode. Two mode controls were rendered; reverse-tip
  plants, animated taper and arbitrary graphs were not tested.
- Does a GN radius edit visibly change diameter? If no, inspect the actual Scale
  connection. The explicit Radius-field control rendered thinner than Scale=1.
- Does the section have the intended orientation at a corner? If no, inspect
  profile XY, tilt and frame. Numeric rectangular tilt control only; no trim render.
- Is silhouette faceting acceptable at the target camera? If no, increase the
  relevant path/section budget and recheck. Proposed LOD question, not tested timing.

Do not treat boundary_edges=0 as enough: a loose edge can also have zero boundary
face edges. Inspect faces, loose/nonmanifold edges, connectivity and intersections
as required. Snapshot conversion trades path editability for mesh editability;
retain procedural source data when future path edits are required.
