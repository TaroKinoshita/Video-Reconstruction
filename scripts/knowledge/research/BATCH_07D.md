# Batch 07D: curve primitives and corner fillets

Completed 2026-12-06 JST; saved research is in English.

## Reading and actual checks

Four new entire articles: Arc, Fillet Curve, Bezier Segment, Quadratic Bezier.
All six supplied raster figures inspected. Twenty-one final numeric cases in
Blender 5.2.0 LTS via MCP. Five final Cycles CPU renders, three paired/triple sheets
inspected; four threads/32 fixed samples/seed 0/CPU OIDN/AgX/480x400.
No renderer failures or excluded render trials this batch.

## Findings and a checked repair

| Check | Actual observation |
|---|---|
| Arc resolution 4/16 | Four/16 vertices, three/15 open edges; differs from source's edge-count wording |
| Same quarter sweep, radius 1/2 | Doubled polygonal path length; sweep is an angle in radians |
| Connect Center | Added radial closure and cyclic sector path, not tube caps |
| Invert Arc | Complementary route with same endpoints, distinct from Reverse |
| Cubic Position/Offset equivalent handles | Sample positions exactly matched |
| Wrong Offset handle convention | Same endpoints but x overshoot to 1.279053 m |
| Tested cubic with 3D handles | Nonplanar, despite source's introductory 2D wording; matched cubic formula |
| Quadratic Middle | Shaping control, not interpolated point; samples matched quadratic formula |
| Fillet Poly Count 1/8 | Four/11 vertices; higher count visibly rounded the corner silhouette |
| Bezier Fillet mode on POLY input | Stayed four-point POLY, no response to spline evaluation resolution |
| Actual Bezier input, evaluation 2/16 | Four controls, five/19 evaluated vertices |
| Close .3 m fillets on .4 m shared interval | Limit off backtracked and visibly folded; Limit on removed backtracking but left zero edge/seam |
| Smaller .18 m fillet | No backtracking/zero edge; selected visible fold/seam absent |

The fifth render was added after the initial four revealed the unresolved Limit
Radius seam; all five remain final diagnostics. The coincident edge and residual
artifact were recorded together; no universal internal-shading cause is asserted.
Limit Radius is overlap control, not a clean-mesh certificate. The tested smaller
radius provides clearance in this fixture, not a manufacturing or arbitrary
self-intersection guarantee. Path bend radius and section radius are separate:
presentation sweeps used a fixed .035 m profile with 16 vertices.

Poly sampled corner vertices matched the ideal .25 m circle within about 1e-8 m;
the high-resolution Bezier representation deviated by about .000066711 m. Source
circular intent is not an exact analytic-circle guarantee for every representation.
Arc/Bezier/quadratic and Bezier-input fillet controls are numeric-only, no render
claims. Profile/curvature/corner budgets remain distinct.

## Artifacts and integrity

`CURVE_BENDS_READING.md`, `CURVE_BENDS_PITFALLS.md`, two cards (rounded
centerline; controlled Bezier path), source probe, checkpoint/metadata builders,
raw node/geometry evidence and compact derived summary. Two metadata entries,
six claims, nineteen resolved references. Eleven local registries now cover
26 of 57 cards with 134 references. No knowledge server, retrieval ranking/provider
integration or model-quality evaluation implemented.

The initial POLY-input/Bezier-mode study is retained as a named source-type control;
genuine Bezier and radius-two cases were added before final evidence. Subsequent
repair responded to an observed render defect. Existing recorded geometry parameters
exactly match the final probe; all original images retained without paint repair.

Sweeps were evaluated/copied to independent Mesh Objects and translated up .06 m
for presentation. They are capped solid-sided sweeps, not hollow manufactured
pipes or botanical stems. No arbitrary/closed/nonplanar/NURBS fillet, per-point
fields, degenerate/animated primitives, join/branch continuity or performance claim.
Proposed LOD/bend-generation mechanisms remain inference, not production systems.

Original Scene `Scene`, empty filepath, three Objects and Linear Rec.709 working
space preserved. Latest state matched the recorded final state after the fifth
render; no research-named data remained. No original save/open, downloads, external
model sessions, commits or pushes. The plain-Claude comparison remains paused.

## Cumulative checkpoint and next work

166 entire-text articles; 153 with every supplied figure. Initial-priority text
154/987 (15.60%); text plus figures 142/987 (14.39%). Twelve text-read articles
are outside initial-priority prefixes; thirteen earlier articles retain pending
SVGs. Extraction 2,361/2,361; final render invocations 158; display PNGs 164;
cards 57. Page counters are not weighted overall work completion.

Next 07E: joining curves and handle-control prerequisites for editable multi-
segment paths. General branch/join/frame, materials/Cloth/libraries, production
synthesis/retrieval and SVG work remain attached to sources in the reading ledger.
