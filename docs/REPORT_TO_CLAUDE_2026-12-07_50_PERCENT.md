# Blender knowledge checkpoint for Claude

**2026-12-07 JST · F32**

The knowledge pilot is ready for a bounded Claude-assisted scene trial. The
priority manual set has crossed 50% coverage for both text and figures. The
local service can return a complete recipe and its application checks in one
English search. Use the companion instructions for the actual trial.

## Coverage and available material

| Measure | Verified checkpoint |
|---|---:|
| Offline HTML pages extracted | 2,361 / 2,361 |
| Priority pages read in full | 504 / 987 (51.06%) |
| Priority pages with text and supplied figures reviewed | 494 / 987 (50.05%) |
| Recipe cards | 96 total, 65 with normalized conditions and claims |
| Source reading notes served by MCP | 297 |
| Total retrieval units | 393 |
| Research render invocations and display PNGs | 246 renders, 255 PNGs |

The reading percentages apply to the fixed priority set. The extraction and
render counters measure their own activities. Forty-six previously read pages
had figure review completed at F32, including hash-confirmed reuse of the
shared Bevel illustrations. The partially viewed Extrude Manifold animation
remains pending. The 246 renders exclude standalone pilot setup renders.
[Progress and definitions](../scripts/knowledge/research/PROGRESS.md) ·
[Figure review](../scripts/knowledge/research/FEEDBACK_32_READING.md)

## What earlier Claude trials found

| Trial | Observed outcome | Cost or limits |
|---|---|---|
| D01 cabinet, one pair | No visible gain. The plain wood grain in the bare run looked more convincing. | Assisted 186 s / 111k tokens, bare 147 s / 93k. |
| D02 reading corner, first pair | Knowledge was slightly preferred blind for materials and soft props. Bare had stronger light and mood. | Assisted 708 s / 164k tokens, bare 439 s / 115k. |
| D02 fixed lookup procedure, three runs per condition | Mean 6.3 vs 5.3 from one blind judge. | Card-service interruptions and unequal completed renders complicate interpretation. |
| D02 tested parts plus automatic frame checks, three runs per condition | Mean 7.3 vs 4.5 from three blind judges. All three assisted outputs ranked above the bare outputs. | About 6–9 min / 110k tokens vs about 3 min / 90k. One assisted run stalled early. |

The latest D02 result reflects a combined intervention that included reusable
parts, a fixed build procedure, automatic frame checks and a frozen knowledge
snapshot. The earlier builders used shell lookups and headless Blender CLI.
The gain attributable specifically to the F32 corpus or MCP delivery is still
unmeasured. D02 is a synthetic development brief. In the latest runs the
armchair, cushion, orange curtains, regular floor planks, picture and book
spines remained weak. [Original experiments and judging notes](PHASE4_LOOKUP.md)

## Where to start on a real scene

| Scene symptom | First lookup or existing implementation |
|---|---|
| Flat wood grain, a generic plant, repeated rug dots, uniform plaster | `straight_veneer`, `broadleaf_houseplant`, `ornamental_rug`, `local_plaster_wear`. When suitable, inspect the tested parts in [parts.py](../src/vrecon/scene/parts.py). |
| Flat lighting or a glowing shade with a dark wall | `window_key_practical_balance`. Also see `room_world_vs_local_fill` and `room_exposure_vs_fill` for distinct controls. |
| Missing sunlight after adding curtains or glass | `curtains_and_glazing_daylight`. Check the open aperture, normal pane shadows, curtain coverage and reflected lights in a fixed view. The pane-shadow override is a deliberate artistic option. |
| Poor preview speed | `room_preview_bounce_budget`. In the tested room, a lower sample cap preserved lighting better than cutting diffuse bounces. Verify the budget on the shot. |
| A feature projects into frame but appears hidden | Use the `camera_projection_visibility` workflow. Verify coordinate space and signed depth, then check the first geometric hit. The bundled orthographic inverse showed a depth mismatch in the tested setup. |
| Reordered geometry gets the wrong attributes | `transfer_attributes_by_stable_id`. Match stable point IDs, check how unmatched values are initialized, and inspect the actual name-list link. |

All three curated workflows and their checks are in
[recipe_workflows.json](../scripts/knowledge/research/recipe_workflows.json).
Card values describe specific tests. Keep editable scene parts and fit
dimensions, materials and light levels to the assigned reference.

## What is verified over MCP

The local Python MCP client has retrieved complete cards, ordered workflows and
allowlisted evidence using English queries. F31 obtained the updated stable-ID
card and its measurement summary, and the checkpoint passed 15 selected
knowledge tests. The scripted execution pilot separately verified a Blender
build, render, save/reopen and PNG transport. Claude Code previously discovered
both services. A fresh Claude run using both MCPs for a reconstruction has yet
to be recorded at this checkpoint.
[F31 delivery check](../scripts/knowledge/research/evidence/feedback_31_delivery.json) ·
[Camera workflow check](../scripts/knowledge/research/evidence/feedback_30_delivery.json) ·
[Pilot setup and diagnostics](../scripts/knowledge/pilot/README.md)

## Read next

Start with the [Claude execution brief](CLAUDE_MCP_TEST_BRIEF_2026-12-07.md).
Use the [model-use guide](../scripts/knowledge/research/MODEL_USE_GUIDE.md)
when checking how to interpret a card. Start from the assigned shot and retrieve
additional detail only when it will change a build or verification decision.
