# Batch 08B — Connected-fold self-contact and physics vertex groups

Checkpoint: 2026-12-06 JST. This bounded study is complete; overall manual research,
general contact validation and the production knowledge/reconstruction system remain open.

## Reading

Four new entire-text/figure articles: Vertex Groups Introduction, Panel, Assigning
a Group and Vertex Weights. Cloth Collisions was revisited from 08A without adding
an article count; its exact prior ledger entry is retained. Eighteen image
occurrences/16 unique rasters inspected, no SVGs. No linked regression blend,
character or asset downloaded. UI lock/normalization and direct Python behavior
are explicitly separated; internally ambiguous locked-group operator prose remains
unresolved beyond the actual data-API tests.

## Actual self-contact controls

One connected 333-vertex/288-quad strip folds back over its pinned lower panel.
No external collider; object collision participation is false. Lower Z=.6 m,
upper rest Z=.84 m, fold radius=.12 m, unit transforms/METRIC scale=1, 24 fps and
sequential frames 1..36. Numeric diagnostics combine conditional upper-point
signed vertical gaps with upper-edge intersections of the known lower plane.
They are not general all-triangle, closest-surface or continuous-time certification.

At frame 36, regular self-contact (8 steps/8 iterations, .015 m distance) had
0 below-plane samples among 82. Off had 93/93 below. Full-weight whole-mesh
exclusion exactly matched Off final vertex positions. The regular On repeat also
matched all vertices exactly. All lower pinned vertices stayed fixed.

Increasing only self distance to .06 m strongly lifted/crumpled the fold, reducing
the footprint sample count to 23. Conditional minimum/mean gaps are retained but
not treated as matched-population clearances. The overview image pair uses matched
camera/light settings and shows the complete shape change.

Joint low budgets (2 steps/1 iteration) had 4 below-plane samples and 13 specific
upper-edge/lower-panel intersections. Isolated 2/8 and 8/1 controls had no sampled
failures at that frame. These two are numeric only; no universal safe minimum or
monotonic optimization rule follows. A plausible image can conceal small crossings.
Zero final edge hits alone is also insufficient: Off's flap ends below the plane
and has no crossing edge at the final frame.

## Vertex-group data-API findings

Two unrelated groups accepted weights 1 on one vertex (sum 2). A stored zero
membership read back as 0; removed membership raised a lookup error. Group deletion
left all three vertices intact. Direct Python add changed a locked group's weight
to .25. The tested Cloth pin string followed group rename automatically, followed
by explicit assignment/readback. These are consumer-specific/data-API findings,
not guarantees about every UI/operator/modifier or zero-weight exclusions.

## Images, evidence and limits

Eight final Cycles CPU renders: four ordinary oblique controls, two side views,
two matched regular/wide overviews. Four comparison sheets and all source rasters
inspected. Simulated poses were extracted into static meshes before rendering,
with .003 m display Solidify, no display Subsurf and explicit scene/View Layer
context. Renderer: four threads, fixed 32 samples, seed 0, CPU OIDN/AgX, 480x400.
This is raw contact mechanism evidence, not a finished garment/material asset.

The first wide oblique framing clipped the lifted fold. That single image/source
trial was retained separately and excluded; matched overviews replaced it.
**Nine physical renderer invocations, eight final diagnostics** this batch.

Source: `src/vrecon/scene/manual_selfcontact.py`, reusing unchanged owned-scene,
Cloth sampling/sequential evaluation/static-extraction helpers. Evidence:
`evidence/selfcontact_rna_5_2_0.json`, `selfcontact_probe_5_2_0.json`,
`selfcontact_renders_5_2_0.json`, `selfcontact_final_state_5_2_0.json`, and the
initial-framing issue record. Source/figure/image hashes and raw final geometry
are retained; renderer records reference probe geometry instead of duplicating it.

Pending: other geometry/topology, animated/character/high-speed/full-surface contact,
partial/zero-weight exclusions, friction/clamp/scale sweeps, material calibration,
convergence/performance and cross-version behavior. No general self-intersection
validator, contact optimizer or automatic physics-mask enforcement was implemented.

Original Scene, empty filepath, three Objects and Linear Rec.709 working space
were preserved. No owned research scene/collection/object/data/image/node group
remained. No external model session, paid service, downloaded asset, V2V, commit or push.

## Deliverables and separate MCP preparation

English details: `SELF_CONTACT_READING.md`, `SELF_CONTACT_PITFALLS.md`.
Two new cards: folded Cloth self-contact and physics vertex groups. Both retain
scope/units, three importance levels, failures/checks and evidence references.

`selfcontact_recipe_metadata_v1.json` adds two local records, eight claims and
fourteen resolved evidence references. The shared validator now accepts the
declared record count and retains existing three-record behavior. Eleven of 42
cards have metadata across four registries. No knowledge server, retrieval ranking,
provider integration or model-quality evaluation has run. The separate
plain-Claude comparison remains paused.

Cumulative: **134 full-text articles, 121 complete text/figure reviews, 132 final
diagnostic renders, 138 final display PNGs and 42 cards** (each ≤30 lines).
Priority text **125/987 (12.66%)**, with every figure **113/987 (11.45%)**.
These are page-count proxies, not weighted overall work completion. Extraction
remains 2,361/2,361. Initial retained framing/context/wood trials are excluded from
final diagnostic counts and disclosed separately.

Next bounded batch: 08C closed cushion/pressure/internal-spring prerequisites,
retaining animated pins/characters, disk persistence, asset libraries and advanced
GN/Cycles/SVG work explicitly pending.
