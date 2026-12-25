# Fit circular trim with even end margins and physical clearance

## Manual review

Read 37 priority articles and inspected 49 distinct figures. The articles
cover mesh primitive construction, point clouds and volume conversion,
mesh selection, curve editing, scattering and angle-based smoothing.
The selection notes include how to inspect a Boolean edge attribute in
Edit Mode, which is useful when applying the preceding cloth recipe.
[Per-page notes](feedback_49_readings.json) · [Inset cloth study](FEEDBACK_48_READING.md)

The Mesh Line documentation distinguishes resolution from an endpoint
contract. The Resample Curve documentation likewise describes Length as
an approximate spacing. This fixture uses analytic circular positions
and checks the actual distance between the placed heads.
[Mesh Line offline extract](../../../runs/manual_5_2/pages/modeling/geometry_nodes/mesh/primitives/mesh_line.json) ·
[Blender 5.2 Resample Curve](https://docs.blender.org/manual/en/5.2/modeling/geometry_nodes/curve/operations/resample_curve.html)

## Matched renders at 640 × 480

Every case uses the same 310 mm radius walnut rail and round 34 mm brass
heads. The head count and positions are the only differences.

| Placement | Heads | Neighbor pairs with negative clearance | Minimum gap | End center margins |
|---|---:|---:|---:|---:|
| Crowded | 24 | 23 | −3.43 mm | 0 / 0 mm |
| One end anchored | 16 | 0 | 9.96 mm | 0 / 43.37 mm |
| Fitted | 15 | 0 | 10.49 mm | 40 / 40 mm |

Center margins are measured along the arc. Neighbor clearance is the
straight-line center distance minus the common head diameter in the
plane. The fitted case reserves equal end margins and exceeds the
8 mm design minimum. All 15 heads shared one editable mesh datablock
and preserved their measured positions after reopening.

[Crowded](../../../runs/knowledge_pilot/feedback_49/crowded.png) ·
[One end anchored](../../../runs/knowledge_pilot/feedback_49/one_end_anchored.png) ·
[Fitted](../../../runs/knowledge_pilot/feedback_49/fitted.png) ·
[Editable rail](../../../runs/knowledge_pilot/feedback_49/arc_trim_clearance.blend) ·
[Technique](cards/circular_trim_end_clearance.md)

The local MCP server returned the technique first for both `brass
nailheads overlap on a curved rail` and `one end of the nailhead row
has an odd gap`. Direct fetch matched the search result and all three
evidence sections resolved. [MCP verification](evidence/feedback_49_delivery.json)
