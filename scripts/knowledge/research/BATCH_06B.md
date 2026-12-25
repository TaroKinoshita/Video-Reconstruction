# Batch 06B — Fields, repeatable scatter and editable output

Checkpoint: 2026-12-06 JST. This bounded local/static investigation is complete.
Overall manual research and production knowledge/reconstruction systems remain open.

## Reading and reuse

Fifteen whole-text articles and all 20 raster figures inspected. Thirteen are new:
Fields, Distribute Points on Faces, Random Value, Set ID, ID, Index, Rotate Instances,
Scale Instances, Geometry Object Info, Store Named Attribute, Named Attribute,
Delete Geometry and Compare. Instance on Points and Realize Instances were
revisited from 03A without increasing article counts; exact earlier ledger records
are retained in their new records. No SVGs or downloaded examples/assets here.

## Verified mechanisms

1. Six-point Random Value control: repeat graph/input/seed gave identical values.
   Setting ID before deleting the first point preserved all five survivor values
   exactly. Without ID, all five changed through Index fallback. Storing values
   before deletion also preserved survivors. Constant connected ID produced one
   value for all points; changing Seed changed the values.
2. The same field node does not mean a cached value: its consumer determines the
   evaluation geometry/domain. Tested Store Named Attribute makes stage explicit.
3. Flat 5.2-square-unit Random scatter at Density=18/Seed=7 produced 94 points,
   repeated exactly; Seed=8 changed positions. Closest centers were .00672 apart.
   Poisson max=18/factor=1/min=.34 produced 24 points, minimum .34145. Max=72
   produced 31 points while keeping that minimum. These are fixture outcomes, not
   exact-count, saturation or collision-solving guarantees.
4. Actual Poisson socket is Density Factor; Random uses Density. Select mode first
   and inspect active sockets instead of copying the manual's generic label blindly.
5. Instance-only owner had no evaluated mesh vertices but 24 generated instances.
   GN Realize produced one mesh Object with 192 vertices/144 faces, not 24 props.
6. Make Instances Real created 24 Objects sharing source mesh, while GN remained
   enabled and kept generating 24 instances. Explicitly disabling retained modifier
   output, hiding the emitter from rendering and copying required meshes left zero
   generated instances, 24 unique prop meshes and source mesh users=1. Maximum
   world-matrix element difference was below 1.5e-7. Materials remain shared by design.
7. Visual controls retain layout through node realization and separate-Object
   conversion. Compared to the instance PNG, each conversion differed by at most
   one display-byte value; 105/111 RGB components differed respectively. This is
   a fixed-seed denoised image comparison, not proof of data independence.

The Fields text appears to reverse the invalid-link direction; its figure shows
a field feeding a single-value-only input in red. Constants can feed field-capable
inputs, as independently checked by the constant-ID control. Rotation sockets are
typed NodeSocketRotation in this runtime; accepted default Euler triples use
radians. Broad generic RNA enum lists do not certify every advertised data type.

## Evidence, limits and preserved state

Seven actual Cycles CPU renders, 480x400, four threads, fixed 32 samples, seed 0,
CPU OIDN/AgX; three comparison sheets and all source figures inspected. New original
code `src/vrecon/scene/manual_scatter.py` reuses unchanged owned-scene/collection/
instance-enumeration helpers. Four `evidence/scatter_*_5_2_0.json` files retain
actual schema, numerical arrays/settings, counts/matrices, source/image/figure
hashes, appearance comparisons and final state.

Pending: topology/deformation/density survivor identity and semantic persistent
IDs; non-FLOAT random modes/statistics; transformed owners/physical unit scale,
slopes/normals/twist, nonlocal pivots/scales; arbitrary attribute/domain/type
conflicts, nested/depth/volume/selection cases, libraries/animation and performance.
Capture/Sample/Statistic nodes were referenced, not independently certified.
No complete clutter/plant/book generator, collision optimizer, automatic LOD or
general reconstruction-quality improvement is claimed.

Original Scene, empty filepath, three Objects and Linear Rec.709 file working
space remain. No owned research scene/collection/object/data/image/node group
remained. No external model session, paid service, downloaded asset, V2V, commit or push.

## Deliverables and separate MCP preparation

Detailed English notes: `SCATTER_READING.md`, `SCATTER_PITFALLS.md`.
Three cards: surface scatter, stable variation and GN editable output. Each keeps
numeric provenance, three importance levels, failures/checks and evidence limits.

`scatter_recipe_metadata_v1.json` adds three local retrieval metadata records:
tags/Japanese aliases, mandatory conditions, exact tested scope, source/card hashes,
seven claims and eight resolved evidence references. Existing metadata validation
was reused and extended to resolve supporting references. Six of 37 cards now
have metadata across the 06A/06B registries. No retrieval ranking, knowledge MCP
server, host integration or model-quality evaluation has run. The separate
plain-Claude comparison remains paused.

Cumulative: **118 full-text articles, 105 complete text/figure reviews, 118 actual
final renders, 124 display PNGs and 37 cards** (each at most 30 lines).
Initial-priority text **112/987 (11.35%)**, with all figures **100/987 (10.13%)**.
These are page-count proxies, not weighted overall completion. Extraction: 2,361/2,361.

Next bounded batch: 08A Cloth setup, collision/self-collision and cache prerequisites,
with small reproducible fixtures. Part of planned geometry-node stage 7 was covered
in 06B; advanced curves/GN remain explicitly pending alongside libraries/Cycles/SVG work.
