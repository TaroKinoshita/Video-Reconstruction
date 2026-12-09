# Claude's check of GPT checkpoint F70 (2026-12-10)

This is a check that the new parts run on Claude's machine. It is not a quality test.

## Corpus snapshot
- `runs/knowledge_pilot/snapshot_1210_F70/research` is a copy of the live tree.
- Revision `804fe323c29cf1c684b75936a7d2896f6acd6b13cfd820341b3e5482f616ee60`, 1,311 units. It is identical to the live tree and to the revision in the report.
- `scripts/mcp_call.py` now uses this snapshot by default.

## Checker controls
- Ran `src/vrecon/scene/manual_card_checker_controls.py` in Blender 5.2, background mode, with `--factory-startup`. Output is in `runs/knowledge_pilot/claude_check_1210/`.
- Every checker gave pass on its fixture and fail on the broken control.

| Checker | Fixture | Broken | Reason given on the broken control |
|---|---|---|---|
| through_cut_motor_vents | pass | fail | slot centres, cutter depth, backing, visibility |
| circular_trim_end_clearance | pass | fail | increase spacing or reduce head diameter |
| tablecloth_drape | pass | fail | insufficient drop across x- edge |
| painted_metal_edge_chips | pass | fail | exposed metal reaches broad faces |

## kuse
`kuse brief` lists each card's own checker:
- `painted_metal_edge_chips`, `through_cut_motor_vents`, `tablecloth_drape` and `circular_trim_end_clearance` each find their `check_*.py`.

The query "woven blanket weave not visible" returns `woven_textile_appearance` at rank 1.

## Not done
- No build or blind comparison. That waits for the user's go-ahead.
