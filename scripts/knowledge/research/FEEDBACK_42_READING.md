# Cut vents into the plate so the slots read as openings

The expanded Claude probe found that fan vent slots stuck out from the
housing. This study isolates that construction error on an original green
equipment case. Part placement, light and camera are fixed across three
conditions.
[Claude report](../../../docs/REPORT_TO_GPT_2026-12-08.md)

## Manual review

Twenty priority pages and 26 supplied illustrations were reviewed. The
mesh-operation pages cover Boolean, extrusion and propagation diagrams,
dual topology, traversing paths, edge splits and conversion to several
types of grid. The curve, write and text entries cover authoring guides,
named part workflows and eventual typography. These source reviews are
independent of execution. This fixture uses the ordinary Boolean modifier.
[Per-page notes](feedback_42_readings.json)

Mesh Boolean Difference subtracts the second operand. The manual
distinguishes solver feasibility and available checks. This test uses
closed non-intersecting cutter components and verifies the evaluated
plate instead of assuming success from the solver choice.
[Blender 5.2 Mesh Boolean](https://docs.blender.org/manual/en/5.2/modeling/geometry_nodes/mesh/operations/mesh_boolean.html)

## Matched renders at 640 × 480

| Case | Slot-center rays hitting the front plate | Rays hitting the raised bars | Result |
|---|---:|---:|---|
| Plain | 7 of 7 | 0 of 7 | Solid painted surface |
| Raised | 7 of 7 | 7 of 7 | Visible protruding bars |
| Cut | 0 of 7 | 0 of 7 | Open slot centers with a visible rim and dark backing |

Target-only rays along the local face direction separately confirmed seven
hits on the baffle. The final plate has zero evaluated non-manifold edges,
and all seven centers still tested open after reopening. This is a sample
of each center and a topology check, not an exhaustive cross-section or
ventilation test. Nominal plate thickness was 34 mm for the diagnostic.
The cabinet uses a separate front, separate interior backing, adjustable
cutters and a post-cut bevel modifier.

[Plain](../../../runs/knowledge_pilot/feedback_42/plain_panel.png) ·
[Raised](../../../runs/knowledge_pilot/feedback_42/raised_slots.png) ·
[Through-cut](../../../runs/knowledge_pilot/feedback_42/cut_slots.png) ·
[Editable scene](../../../runs/knowledge_pilot/feedback_42/recessed_vents.blend)

The English symptom `vent slots stick out` returned this card first via
local MCP stdio. A separate get returned the same revision, and all three
evidence pointers resolved.
[MCP delivery check](evidence/feedback_42_delivery.json)
