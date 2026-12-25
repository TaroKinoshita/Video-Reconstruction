# Cushion pressure and topology failures

Batch 08C. Closed seam-pinned zero-gravity shell, Blender 5.2.0.

| Trigger / symptom | Inspect | Repair | Scope |
|---|---|---|---|
| Cube-like surface cannot bulge locally | Simulation sampling/topology versus display smoothing | Supply actual surface vertices before Cloth; keep display detail separate | 386-vertex closed grid shell |
| Target value appears ineffective | Custom/automatic volume mode | Inspect `use_pressure_volume` with `target_volume`; do not change inactive values blindly | Inactive target doubled with exact same result |
| Similar volume but different shape | Scalar volume does not encode geometry | Compare outline/bounds/vertices/render, not only volume | Custom vs automatic: similar volume, .04268 m vertex difference |
| Pressure assumed to conserve volume | Ambient/target/force/shape and transient response | Measure chosen pose; decide explicit volume requirements | -10.78% to +15.55% fixture changes |
| Internal springs on but no apparent effect | Eligible creation length/normal/diversion and source mesh | Check possible connections before raising stiffness | .04 limit matched no-spring; .2 changed response |
| Normals/closure ambiguous | Boundary/nonmanifold edges, winding and intersections | Build a known closed shell and inspect more than a positive volume number | Known cube-derived shell only; no universal solid validator |
| Filled boundary assumed watertight | Fill can preserve interior holes | Audit complete boundary topology; use appropriate patch construction | Fill/Grid Fill source reading, not cap-operator testing |
| Rendered volume confused with simulation volume | Display subdivision and presentation transform | Keep raw metrics, smoothing and placement offset separate | Frozen display pose, no floor physics |

Questions with repair for “no”:

1. Is the base shell closed with intended surface sampling and orientation? If
   no, repair topology/normals before interpreting pressure-volume measurements.
2. Is the volume mode consistent with the intended target? If no, set/read both
   mode and value, clear/rebuild the relevant simulation and evaluate from start.
3. Does the chosen pose have the intended outline and bulge? If no, compare raw
   geometry/pressure/internal constraints rather than only adding display smoothing.
4. Do internal springs have a measured effect in this topology? If no, inspect
   connection eligibility, normal rules and material settings; enable alone is insufficient.
5. Are apparent floor gap and physical contact being distinguished? If no,
   separate rigid presentation offset from a separately validated contact simulation.

No negative-pressure, leaks, pressure masks, nonzero fluid density, real filling,
all-triangle intersections or material-calibration results are available here.

Proposals, **not implemented**: a cushion builder with explicit closed mesh/seam
regions; mode-aware parameter validation; measured outline/volume comparisons;
importance-specific simulation/display meshes; static pose reuse with separate
decorative piping/cloth details. No calibrated foam/liquid/cushion generator or
automatic volume-conservation/pressure optimizer is claimed.
