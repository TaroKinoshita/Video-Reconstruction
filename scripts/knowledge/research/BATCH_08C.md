# Batch 08C — Closed cushion shell, pressure modes and internal springs

Checkpoint: 2026-12-06 JST. This bounded study is complete; overall manual research
and production knowledge/reconstruction systems remain unfinished.

## Reading

Three new entire-text/figure articles: Subdivide, Grid Fill and Fill. Cloth Physical
Properties was reread from 08A without adding an article count; prior ledger record
retained. All 39 image occurrences inspected (34 unique rasters), no SVGs. Subdivide
selection/corner/ngon/smoothing/fractal rules were read; only the all-edge BMesh
cube subdivision path was exercised. Separate Grid Fill/Fill operators were not
executed. Fill's supported interior holes do not imply a watertight pressure shell.

## Checked mechanisms and unexpected results

The fixture starts as a .8 x .6 x .12 m closed cube-derived quad shell with 386
vertices/384 faces, zero boundary/nonmanifold edges and positive signed volume
.057600002 m³. Its 32 equatorial vertices are pinned. Zero gravity, no object/self
collisions, 24 fps and sequential frames 1..24 isolate shape response. No actual
stuffing, foam/fluid, contact load or calibrated material properties are present.

Eight settings plus a repeated regular run were measured. Pressure off left every
vertex unchanged. Regular pressure changed raw bounding height from .12 to .18425 m;
signed volume changed -2.09%. Stronger uniform pressure=3 yielded height .19584 m
and signed-volume change +15.55%. These transient snapshots do not establish
equilibrium, conservation or a universal monotonic displacement rule.

Enabling internal springs with .2 m maximum creation length/diversion 0/opposite-
normal check/stiffness 100 reduced raw height to .12577 m. Changing creation limit
to .04 m instead exactly matched no-spring geometry. Connection eligibility matters;
actual spring count/connectivity was not inspected. All seam pins remained fixed,
and the regular repeated run matched every vertex exactly in this runtime.

Automatic initial-volume mode ignored a changed stored target (twice the initial
BMesh volume), with exact final vertex equality. Return mode and target together.
Custom target zero changed the response and did not conserve initial volume.
Custom target equal to the measured initial BMesh volume did not exactly reproduce
automatic geometry: about .04268 m maximum corresponding-vertex difference despite
very similar signed volumes. Internal solver/reference-volume causes were not
isolated; neither similar volume nor the same displayed parameter is proof of shape
equivalence. No solver SI pressure equation was independently derived.
A separate ordered-coordinate probe matched the starting mesh exactly across all
eight freshly built controls; vertex comparisons are not based on names or bounds alone.

## Visuals and artifact boundary

Seven final Cycles CPU renders: five oblique controls and regular/internal-spring
side views. Four comparison sheets and all manual figures inspected. No discarded
render trial in this batch. Custom-initial/short-spring/inactive-target cases are
numeric only. Static evaluated meshes were copied before display Subsurf level 1;
no Solidify is needed for the closed shell. Raw topology/volume/height metrics
precede display smoothing. Separate recorded presentation offsets put raw lower
bounds near the visual floor; floor contact was not simulated.

Renderer controls: 480x400, four CPU threads, 32 fixed samples, seed 0, CPU OIDN/AgX.
Physics fixture: quality 8, mass=.01 per vertex, Angular bending, surface
tension/compression 15, shear 5, bending .3. Regular uniform pressure=.5,
Pressure Scale=.05, Fluid Density=0. These are native fixture values, not real
foam/fabric/liquid presets. The source labels Pressure Scale kPa and density kg/l;
RNA units are NONE, so no automatic display-unit conversion/calibrated force
equation is assumed.

Source: `src/vrecon/scene/manual_cushion.py`, reusing unchanged ownership/sampling/
sequential evaluation/static extraction helpers. The `evidence/cushion_*_5_2_0.json`
files retain actual RNA, settings/geometry/time samples, initial coordinate-order
checks, source/image/figure hashes,
compact numeric summaries and final state. Full vertex arrays are referenced on
demand rather than duplicated in render records.

Pending: holes/leaks/pressure masks, negative pressure/density, hydrostatic gradients,
weighted/diversion/normal spring sweeps, actual spring counts, long-run convergence,
material calibration, load/contact/full-intersection checks and performance. Positive
signed volume and manifold edge counts are not universal solid-validity certificates.
No finished sofa/cushion generator, stuffing simulation or pressure optimizer claimed.

Original Scene, empty filepath, three Objects and Linear Rec.709 working space
were preserved. No owned research scene/collection/object/data/image/node group
remained. No external model session, paid service, downloaded asset, V2V, commit or push.

## Deliverables and separate MCP preparation

English details: `CUSHION_READING.md`, `CUSHION_PITFALLS.md`.
Two cards: pressure-shaped cushion and internal Cloth springs, with numeric
provenance, three importance levels, failures/checks and evidence limits.

`cushion_recipe_metadata_v1.json` adds two local records/seven claims/fifteen
resolved references. It prefers compact metric/settings evidence before raw
vertex arrays. Thirteen of 44 cards now have metadata across five registries.
No knowledge server, retrieval ranking, provider integration or model-quality
evaluation has run; the separate plain-Claude comparison remains paused.

Cumulative: **137 full-text articles, 124 complete text/figure reviews, 139 final
diagnostic renders, 145 final display PNGs and 44 cards** (each ≤30 lines).
Priority text **128/987 (12.97%)**, every figure **116/987 (11.75%)**. These are
page-count proxies, not weighted overall work completion. Extraction: 2,361/2,361.
Earlier initial framing/context/wood trials remain separately disclosed/excluded.

Next bounded batch: 09A asset/library reuse prerequisites: marking/metadata,
Append versus Link, overrides and editable dependencies, using original tiny local
fixtures. Retain advanced Cloth/disk/animated/GN/Cycles/SVG work explicitly pending.
