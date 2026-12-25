# Cloth values for a changed simulation mesh

Measure the undeformed single-layer area in consistent world units and count
vertices entering the Cloth modifier. For a roughly uniform grid, choose one
effective areal mass and set `mass_per_vertex = areal_mass * rest_area / vertex_count`.
To transfer a successful setup, compute its effective areal mass as
`reference_mass * reference_count / reference_area`. If starting with measured
fabric weight in g/m², convert it to kg/m² first and judge the resulting solve.
The historical fixtures use effective solver masses for visual diagnostics.
Inspect very uneven grids separately because one scalar gives each vertex
the same mass. Count the simulation mesh before display subdivision or thickness.

Record a representative rest edge length `h`. For a **first local sweep**
around the tablecloth reference, try `tension = tension_ref * h/h_ref` and
`angular_bending = bending_ref * (h/h_ref)^2`. These expressions describe the
tested seed values below. The calibration applies to this fixture and is not
a mesh-invariant law for Blender Cloth. Reset the cache for every trial.
Keep the starting clearance, pins, collision thickness, step budget and
settled time fixed when comparing trials. Judge sag and fold size on the
evaluated mesh before display smoothing.

| Tablecloth quads per side | Rest edge (m) | Mass per vertex | Tension and compression | Angular bending |
|---:|---:|---:|---:|---:|
| 16 | 0.1125 | 0.030000 | 15 | 0.080000 |
| 24 | 0.0750 | 0.013872 | 10 | 0.035556 |
| 32 | 0.05625 | 0.007961 | 7.5 | 0.020000 |

These settings passed the side-drop and table-interior vertex checks at frame
60, 24 fps. The cloth was a 1.8 × 1.8 m grid over a 0.9 × 0.9 × 0.7 m table,
starting at Z 0.73 m with a full-weight central square up to 0.28 m from the
centre along X and Y. Cloth and table each used a 4 mm collision distance.
The anchor keeps the sheet centred during simulation. Keep it only on the
simulation source if the final render uses a frozen mesh. The original
tablecloth card's 0.3 bending and unpinned drop from Z 1.2 m are an earlier
fixture configuration. [Measured controls](../scripts/knowledge/research/evidence/feedback_63_checker_controls.json)

The rounded-arm throw's single verified baseline is 28 × 28 quads over
approximately 0.78 × 0.74 m, with about 27 mm rest edges, mass 0.012 per vertex,
tension 15 and angular bending 0.08. Derive a mass seed for the new mesh
from this baseline, then separately bracket bend and tension around the new
rest edge length. The tabletop sweep is a starting hypothesis for round-arm
transfers. Recheck inside and outside drop, crest clearance and nearby
furniture penetration. [Rounded-arm fixture](../scripts/knowledge/research/FEEDBACK_33_READING.md)

- Board-like float or wide rigid folds. Confirm the mesh starts clear and
  the collision margin is small relative to the fold. Then lower bend in
  a short bracket and compare the side drop.
- Tight crumpled wrinkles. Raise bend in a short bracket. If measured
  edge lengths stretch excessively, adjust tension separately before
  judging fold size.
- Internal springs and pressure. Calibrate these separately on a closed
  shell. The surface sheet sweep does not establish their values.
