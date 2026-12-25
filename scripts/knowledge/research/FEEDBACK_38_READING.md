# Fit ornamental claws to a ball while preserving relief

The expanded Claude probe found that carved claws floated off a ball-and-claw
foot. This fixture focuses on fitting the contact surface of an already
shaped part. It does not evaluate whether Claude can carve the full foot.
[Claude report](../../../docs/REPORT_TO_GPT_2026-12-08.md)

## Manual review

Eight priority pages and one supplementary page were read, with all ten
supplied figures inspected. The pages cover nearest-surface and reverse-UV
sampling, selected displacement, hair-specific wrapping, curve editing and
the object/bone Shrinkwrap constraint. The constraint uses the origin of its
owner. The modifier can apply a vertex-group falloff when conforming a
solid part. The fixture tests the numbered mesh vertices of a pre-shaped
piece with the modifier enabled.
[Per-page notes](feedback_38_readings.json) ·
[Blender 5.2 Shrinkwrap Modifier](https://docs.blender.org/manual/en/5.2/modeling/modifiers/deform/shrinkwrap.html) ·
[Blender 5.2 Shrinkwrap Constraint](https://docs.blender.org/manual/en/5.2/animation/constraints/relationship/shrinkwrap.html)

## Matched renders at 640 × 480

| Case | Maximum measured inner clearance | Minimum measured outer relief |
|---|---:|---:|
| Wrap off | 45.0 mm | 60.3 mm |
| Full mesh wrap | 0.7 mm | 0.7 mm |
| Weighted inward strip | 0.7 mm | 60.3 mm |

Full wrapping flattened the claws onto the ball and visually separated the
root from the shank. With the vertex group, the visible claw volumes and
roots stayed in place while the inward edge fitted the ball. Measurements
are nearest-surface distances from paired evaluated samples on three claws
to the triangulated ball, in world space. They bound the sampled strips and
do not establish exact contact, global intersection freedom or realism
on concave targets. The reopened file preserved all three modifiers,
their target and groups, and the sampled outer positions.

[Wrap off](../../../runs/knowledge_pilot/feedback_38/floating.png) ·
[Full wrap](../../../runs/knowledge_pilot/feedback_38/full_wrap.png) ·
[Weighted contact](../../../runs/knowledge_pilot/feedback_38/weighted_contact.png) ·
[Editable scene](../../../runs/knowledge_pilot/feedback_38/claw_contact.blend)

The English symptom `claws float off the ball` returned this card first via
local MCP stdio. A separate get returned the same revision and all three
evidence pointers resolved.
[MCP delivery check](evidence/feedback_38_delivery.json)
