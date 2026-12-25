# Preserve scallop shell relief at the shot camera

The expanded Claude probe reported a faint cabriole profile and an almost
invisible shell on the knee. The previous checkpoint isolated how to fix
claw contact. This checkpoint isolates the scallop's rib depth.
[Claude report](../../../docs/REPORT_TO_GPT_2026-12-08.md) ·
[Previous weighted contact study](FEEDBACK_38_READING.md)

## Manual review

Ten new priority pages and ten supplied illustrations were reviewed.
Curve basics cover spline control polygons and profile paths. Mesh tools
distinguish simple subdivision, Catmull-Clark smoothing and creases,
winding, scaling of connected elements and triangulation. The illustrated
Scale Elements setup scales the top faces of individual extrusions. The
fixture directly authors its mesh and varies depth through a shape key.
[Per-page notes](feedback_39_readings.json)

The Blender material manual distinguishes geometric displacement from
shading-only Bump. Here the rib-depth control specifically changes vertex
positions. The comparison does not rank these two material methods.
[Blender 5.2 material displacement](https://docs.blender.org/manual/en/5.2/render/materials/components/displacement.html)

## Matched renders at 640 × 480

The seven-cycle fan profile follows the leg's curved front, with raised
crests and tapered height. The outline, walnut shader, camera, fixed side
light and mesh connectivity are shared across cases. The basis fan's
projected footprint is about 110 × 141 pixels.

| Case | Maximum evaluated offset from the unribbed face | Frame observation |
|---|---:|---|
| Zero depth | 0 mm | Shell boundary reads, face has no geometric ribs |
| Shallow | 0.83 mm | Flutes are visible with soft separation |
| Deep | 6.68 mm | Crests and grooves separate more strongly in the side light |

Measurements are the maximum vertex-position differences before the
generated backing, compared with the same face's Basis. The final file
reopened with Basis and Fan Rib Depth retained. The relief is a separate
insert fitted to this shank. This study does not check the threshold for
readability at a smaller projection, a frontal light or a moving camera.

[Zero depth](../../../runs/knowledge_pilot/feedback_39/no_ribs.png) ·
[Shallow](../../../runs/knowledge_pilot/feedback_39/shallow_ribs.png) ·
[Deep](../../../runs/knowledge_pilot/feedback_39/deep_ribs.png) ·
[Editable scene](../../../runs/knowledge_pilot/feedback_39/shell_relief.blend)

The English symptom `shell carving is almost invisible` returned this card
first via local MCP stdio. A separate get returned the same revision and
all three evidence pointers resolved.
[MCP delivery check](evidence/feedback_39_delivery.json)
