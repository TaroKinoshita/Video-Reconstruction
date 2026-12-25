# Batch 06A — Editable parts, meaningful origins and collection assemblies

Checkpoint: 2026-12-06 JST. This bounded local/static study is complete; overall
manual research and production knowledge/reconstruction systems remain unfinished.

## Reading and reuse

Ten whole-text articles and all 20 supplied raster figures were inspected.
Seven articles are new: Transform properties, Duplicate, Parenting Objects,
Collections Introduction, Collections, Collection Instancing and Make Single User.
Object Origin, Duplicate Linked and Apply were already reviewed in earlier
construction/modifier research; their revisits add no article count. No SVGs here.
An overprinted Venn-diagram label defect was confirmed in the original PNG;
multiple-membership semantics are supported by readable source text and our probe.
No external demonstration blend or linked asset was downloaded.

## Checked behaviors that matter for generated scenes

1. Two separately transformed Objects shared one mesh; an original vertex edit
   propagated to both. An explicit mesh copy stayed unchanged. Mesh copy alone
   still retained the shared Material reference until separately copied.
2. Ordinary Object parenting with the tested world/inverse strategy preserved
   every child vertex (error 0); a .5-unit parent movement propagated with error
   below 1.2e-7. Clearing only Parent Inverse moved the child while retaining parent.
3. Nonuniform parent scale plus child rotation introduced shear. Unparenting and
   restoring world matrix lost exact shape (maximum vertex displacement .16455
   Blender unit). Do not promise this recipe for arbitrary hierarchies.
4. Rebasing a unique unparented mesh origin while compensating its world matrix
   preserved vertices within 6e-8 Blender unit. Door renders show a hinge-attached
   leaf versus the displaced center-pivot control at the same pi/4 opening angle.
5. One Object belonged to two collections. Removing one membership kept it in
   the scene; removing the last removed it from the scene while retaining the
   datablock. Existence, membership, visibility and duplication are different checks.
6. Unique-mesh Apply Scale with explicit flags preserved world vertices exactly
   and reset scale to (1,1,1). This supports the source's summary and contradicts
   the later Scale paragraph's erroneous zero wording, already noted previously.
7. A local collection instance produced two generated mesh instances. Make
   Instances Real with both hierarchy flags enabled created two actual Objects
   at identical matrices with the tested hierarchy. Meshes remained shared with
   source Objects; realization does not establish independent mesh editability.
8. The matched instance/realized RGB renders were pixel identical at fixed seed/
   settings. Appearance equality cannot establish Object/data independence.
9. Python changed a locked location channel. `users_collection` is a working
   Python property outside this runtime's RNA-property list; the initial read-only
   schema lookup was corrected rather than treating the property as unavailable.

## Evidence and limits

Six actual Cycles CPU renders, four threads, fixed 32 samples, seed 0, CPU OIDN,
AgX, 480x400. Three comparison sheets and all source raster figures inspected.
Code: `src/vrecon/scene/manual_layout.py`, reusing the unchanged ResearchScene
ownership helper. An added scoped owner tracks collections and operator-created
Objects/meshes. RNA, numeric identity/transform/hierarchy probes, image/source
hashes and final scene state are retained in four `evidence/layout_*_5_2_0.json`
files. Source/figure hashes link the exact reviewed/used artifacts.

Pending: actual duplicate/single-user/parent operator mode sweeps; bone/vertex/
relative/Action/constraint/singular-transform cases; origin shape keys/parenting;
negative/multi-user apply; View Layer/visibility combinations; external libraries,
recursive/animated realization, visual-geometry conversion and performance.
Potential bake-to-mesh shear repair was not tested. No complete door/room/furniture
reconstruction or automatic LOD/reuse system is claimed.

Original Scene, empty filepath, three Objects and Linear Rec.709 working space
were preserved. No owned research scene/collection/object/data/image remained.
No paid service, external model session, downloaded asset, V2V, commit or push.

## Deliverables and separate MCP preparation

Detailed English notes: `LAYOUT_READING.md`, `LAYOUT_PITFALLS.md`.
Three cards: hinged door, repeated linked parts, collection assembly. Each has
three importance levels, numeric-origin caveats, failures and visual checks.
All 34 cumulative cards remain at most 30 lines.

`layout_recipe_metadata_v1.json` normalizes these three cards only: tags, Japanese
aliases, mandatory conditions, exact tested scope, source/card hashes and seven
claim-level evidence references. Local schema/reference/hash validation passed.
It is a data-preparation step, not a deployed retrieval service or model-quality
evaluation. No knowledge MCP server or Claude/GPT integration is implemented.
The separate plain-Claude comparison remains paused.

Cumulative: **105 full-text articles, 92 complete text/figure reviews, 111 actual
final renders, 117 display PNGs and 34 cards**. Initial-priority text coverage:
**99/987 (10.03%)**; with every figure: **87/987 (8.81%)**. These are page-count
proxies, not weighted overall completion. Extraction remains 2,361/2,361.

Next bounded batch: 06B geometry-node point distribution, deterministic random
variation and realization prerequisites. Continue retrieval metadata alongside
reading, retaining advanced/library/Cloth/Cycles/SVG tasks explicitly pending.
