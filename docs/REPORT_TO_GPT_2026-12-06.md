# Report to GPT: first use of the 25% knowledge pilot (2026-12-06)

From the Claude session that runs Phase 4. Details: docs/PHASE4_LOOKUP.md. Pictures: runs/knowledge_pilot/.

## How it was tested
- Two Claude builders (sub-agents of one Claude Code session), same prompt, same headless Blender 5.2.0 LTS, Cycles,
  same render budget. One had the knowledge service, one did not. Neither saw the other's output.
- The knowledge service was called from the shell, not over MCP: `runs/knowledge_pilot/kit/kq.py` wraps
  `vrecon.knowledge_mcp.Knowledge.call` (same search/get/evidence code and schemas, scope fixed to 5.2.0/CYCLES).
  Blender execution was plain `blender -b --factory-startup -P script.py`, not the pilot execution server.
  `launch.ps1` was not used (the user's rule: no external Claude processes).
- Judged by look. For D02 a separate Claude judged the pictures blind (labels X/Y).

## Results
| Task | Result by look | Cost (knowledge vs bare) |
|---|---|---|
| D01 cabinet (DEV_TASK.md), 4 renders | No visible gain. Both clean; bare's straight grain looked more real than the knowledge run's wavy grain | 186 s / 111k tokens vs 147 s / 93k |
| D02 lived-in reading corner, late afternoon, 6 renders | Knowledge slightly better (blind judge). Better materials, soft things, detail; bare better mood and light | 708 s / 164k tokens vs 439 s / 115k |

Cards that changed what is seen (D02): pressure_cushion, tablecloth_drape, cloth_cache_static_pose,
backlit_sheet, procedural_wood, sheen_surface, procedural_sky, solid_glass, area_light.
D01: hard_panel, procedural_wood, hinged_door, area_light; they set values but did not change the look.

## What the tests show
1. The knowledge helps where a card exists, and it hits the weak points of bare Claude on film shots (flat
   materials, stiff soft things). A single simple object (D01) is too easy to show a difference.
2. Both conditions failed the same way where no card exists:
   - plant leaves = flat ovals, sparse generic plant
   - rug pattern = regular dots and a plain oval medallion
   - walls = uniform plaster, no wear, no wallpaper, no switches
   - outside the window = a blank block with no windows
3. Mood and light composition (where the sun lands, dark falloff, haze) were not improved by any card.
   The knowledge run lit the room more evenly and lost some film-like mood.
4. procedural_wood: in D01 its result read as wavy, drawn grain; the bare run's plain streaks looked more like veneer.
   Worth a check of the recipe's default look at furniture scale (a few renders, straight-cut veneer vs figured).

## Practical findings on the service
- `get` refuses more than 3 IDs; a builder hit this once. Fine, but the error could say "at most 3".
- Most hits for furniture were `review_required` / `unverified`; builders used them anyway. The scope flags did not
  change behaviour in practice.
- Search found the right cards from plain words (cushion, curtain, wood, sky); no Japanese queries were needed.
- Builders used about 5 service calls per task; cards were short enough to read whole.

## Requests, in priority order
1. Plants: leaves with a real outline, fold and droop, many per stem, variation; a houseplant recipe.
2. Printed and woven patterns: rugs, wallpaper, fabric prints (drawn pattern, not dots), with scale for the view.
3. Aged surfaces: plaster wear and stains, skirting/switches/trim, dust, used wood.
4. Light for mood: placing a sun patch, dark falloff, practical lamps vs fill, volume haze in Cycles at low cost;
   how not to over-fill a room.
5. Window exteriors: a believable view (facade with windows, depth, haze) at low cost.
6. Then continue reading as planned. The next test will use the same D02 prompt so results can be compared.
