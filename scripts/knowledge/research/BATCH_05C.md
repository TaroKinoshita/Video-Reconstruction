# Batch 05C — Scalar displacement and adaptive geometry

Checkpoint: 2026-12-06 JST. This bounded investigation is complete; overall manual
research and the production knowledge system remain in progress.

Four new entire-text articles were read: Cycles Render Subdivision, Vector
Displacement, Geometry shader input and Render Passes. The first three have every
supplied figure reviewed (four raster figures total). Render Passes retains two
SVG recombination diagrams pending. Three previously read displacement/Subsurf
articles were revisited without increasing article counts. No compositor page is
counted; actual pass-output implementation remains pending.

Five numeric plane controls saved/reloaded linear EXRs with Position-Z emission.
Unit-scale BUMP remained at Z=.3; true/Both reached .4. With owner Z-scale=2,
Object-space true displacement reached .8; World-space reached .7. All RGB values
passed absolute error < .0001. Viewport snapshots retained undisplaced geometry,
confirming they cannot alone certify render-time shader displacement.

Four matched sphere fixtures showed a smooth Bump outline versus actual relief
under true/PIXEL/OBJECT displacement. Adaptive targets were accepted and rendered
in the actual 5.2 API. These are not matched internal tessellation densities or a
memory/speed benchmark. The specimen was deliberately raised; floating is not a
placement failure in this mechanism fixture.

Nine actual renders/PNG presentations, five underlying EXRs: CPU four threads,
480x400, seed 0. Numeric controls use 1 sample/no denoising; appearance uses fixed
32/CPU OIDN/AgX. Adaptive ray sampling stays off. Two comparison sheets and all
new raster source figures were visually inspected. Scalar/vector defaults and
adaptive properties were recorded from actual RNA; `cycles.feature_set` is absent
here, while `dicing_camera` is present. The vector source screenshot's Scale 1
differs from the new runtime node default near .01; set intended values explicitly.

New detailed notes and failures/checks: `DISPLACEMENT_READING.md`,
`DISPLACEMENT_PITFALLS.md`. Two new cards: scalar shader displacement, adaptive
subdivision. Code: `src/vrecon/scene/manual_displacement.py`; four unchanged helpers
from three existing modules were reused. Evidence includes source/manual/image
hashes, graph/settings, numeric readback, comparison hashes and final state.

Pending: actual vector-map/image-precision behavior, deformation/instances,
multi-view/animation/offscreen quality, geometry counts/memory/time, Both's varying
fine detail, EEVEE and actual render-pass/Cryptomatte/AOV workflows. Source pass
restrictions are documented but not runtime-certified. No production LOD/automatic
reconstruction improvement is claimed.

Original Scene, empty filepath, three objects and Linear Rec.709 file working
space were preserved; no owned research scenes/data/images remained.

## Separate MCP delivery research

Per the user's added request, official MCP specifications and Anthropic/OpenAI
guidance were inspected while manual work continued. English deliverables:
`MCP_KNOWLEDGE_DESIGN.md`, `MODEL_USE_GUIDE.md`, `mcp_contract_v1.json`, a static
real-evidence-backed response and local validation record. Initial proposal:
search → complete conditional recipe unit → optional detailed evidence; retain
source/version/engine, numeric origin and claim-level verification at every step.

Six schemas and the response example passed; three intentionally invalid examples
were rejected; evidence JSON pointers, numeric value and card revision were checked.
No knowledge server, actual retrieval ranking, provider integration or model-quality
evaluation has run. The separate Claude comparison remains paused.

Cumulative: **98 full-text articles, 85 complete text/figure reviews, 105 actual
final renders, 111 display PNGs, 31 cards of at most 30 lines**. Initial-priority
text coverage **92/987 (9.32%)**, including all figures **80/987 (8.11%)**. These
page counts do not measure weighted overall completion. Extraction: 2,361/2,361.

Next bounded batch: 06A origins/transforms, parenting, collections and linked
duplicates, with MCP-ready metadata developed alongside reading. No new external
Claude session, paid service, downloaded asset, V2V, commit or push.
