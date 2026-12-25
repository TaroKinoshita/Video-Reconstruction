# Batch 07E: connected paths and explicit handle control

Completed 2026-12-06 JST; saved research is in English.

## Reading and actual checks

Eight entire new articles: Join Geometry, Merge by Distance, Mesh to Curve,
Set Spline Type, Set Handle Type/Positions, Curve Handle Positions, Handle Type
Selection. Ten supplied figures inspected. Previously reviewed Curve Structure
was consulted only for Handle Types/one figure: no new full-page count. Eleven
unique source figures inspected in this batch.

Twenty-one final numeric cases in Blender 5.2.0 LTS via MCP. Four final Cycles
CPU renders, two paired sheets inspected; four threads/32 fixed samples/seed 0/
CPU OIDN/AgX/480x400. No excluded render trials or renderer failures.

## Useful findings

| Check | Actual observation |
|---|---|
| Join coincident curves | Four vertices/two components, not welded |
| Direct curve Merge by Distance | Same separate curves in the fixture |
| Mesh bridge with All merge | Three vertices/one component, one POLY spline |
| Connected mode / one-side selection | Separate loose components did not join |
| .0005 m vs .01 m gap, tolerance .001 m | Small gap merged/moved joint to midpoint; larger gap stayed separate |
| Degree-three welded mesh -> Mesh to Curve | One mesh component became three splines; no branch union |
| Material/attribute joining | Two mesh materials preserved; Boolean/Vector promoted to Vector; weld averaged selected values |
| Muted Join | B passed despite A being linked first; swapping multi-input sort IDs changed output to A |
| Auto left-handle offset | Both handles became ALIGN and opposite handle moved |
| Vector left-handle offset | Left became FREE, right stayed VECTOR/unchanged |
| Free left-handle offset | Opposite handle unchanged |
| Linked constant Position + original relative Offset | Correct old-context sum |
| Unlinked hidden Position default assignment | Did not replace implicit field with the intended constant |
| Owner translation | Local edit unchanged; world control positions shifted as expected |

Geometry grouping, endpoint welding and surface junctions are different contracts.
The tested mesh bridge yields POLY chains; preserve source Bezier controls and
separate editable props when needed. A branching welded mesh is not one branching
spline. No arbitrary curved/closed join, hollow-wall junction or smooth branch
modeling policy is implemented.

Exact handle/type data was stored on controls before a diagnostic POLY branch,
not inferred from interpolated sampled flags. Set Handle Type/Selection use side
flag sets; Set Handle Positions updates a single side per node. A mixed Free-left/
Vector-right control confirmed either-side semantics for the both-side selector.
Auto/Vector appearance was rendered; offsets/defaults/flags/translation were
numeric-only. Auto smoothing is not a clearance guarantee.

## Artifacts and integrity

`CURVE_JOIN_READING.md`, `CURVE_JOIN_PITFALLS.md`, two cards (connected path;
Bezier handles), source probe, checkpoint/metadata builders, raw API/geometry/
attribute/order evidence and compact summaries. Two metadata entries, six claims,
nineteen resolved evidence references. Twelve registries now cover 28 of 59 cards
with 153 references. No knowledge server, retrieval ranking/provider integration
or model-quality evaluation implemented.

One early scope-labeling attempt accessed a Curve-only property on a Mesh control
and was fixed before renders. Additional explicit Position-link and input-order
controls resolved observations; every rendered geometry record matches the final
probe. Source Structure's earlier full review is retained, with a section follow-up
and saved prior record, rather than overwritten/recounted as a new article.

Original Scene `Scene`, empty filepath, three Objects and Linear Rec.709 working
space preserved. No research-named data remained. No original save/open, downloaded
assets, external model sessions, commits or pushes. The plain-Claude comparison
remains paused. Proposed welding/attribute/junction mechanisms are not production
systems. NURBS conversion, volume/vertex-group edge cases, general scale/rotation/
stack behavior, continuity, animation and performance remain pending.

## Cumulative checkpoint and next work

174 entire-text articles; 161 with every supplied figure. Initial-priority text
162/987 (16.41%); text plus figures 150/987 (15.20%). Twelve text-read articles
are outside initial-priority prefixes; thirteen earlier articles retain pending
SVGs. Extraction 2,361/2,361; final render invocations 162; display PNGs 168;
cards 59. Page counters are not weighted overall work completion.

Next 07F: Points to Curves, sorting/grouping and editable branch/leaf path assembly
prerequisites. General topology, materials/Cloth/libraries, production synthesis/
retrieval and pending SVG work remain attached to sources in the reading ledger.
