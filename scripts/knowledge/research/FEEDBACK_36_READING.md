# Preserve base color while masking rubbed velvet nap

The expanded Claude probe found that a green velvet chair rendered pale mint
with no visible wear. Here a small, editable, separate cushion isolates the
material. The established sheen card provides the general layer behavior.
This card adds an authored local mask and fixed-patch control.
[Claude report](../../../docs/REPORT_TO_GPT_2026-12-08.md) ·
[Sheen reference card](cards/sheen_surface.md)

## Manual review

Thirteen priority entries and eight distinct illustrations were reviewed.
The entries include Shader AOV, Curves Info, Point Info, Wireframe, Vector
Curves, Vector Transform, Mix Vector, groups and the associated indexes.
The AOV entry describes a named pass as one way to visualize a scalar mask.
This fixture uses a separate emission render. The wireframe illustration
shows render triangulation, which would be unsuitable as a seam or wear mask.
The Curves Info and Point Info pages distinguish strand/point-cloud data
from the named mesh attribute used here.
[Per-page notes](feedback_36_readings.json)

Sheen Weight controls layer intensity, Sheen Roughness shapes the reflection,
and Sheen Tint sets its color. The range and localization below were verified
in the fixture rather than taken as material presets.
[Blender Principled BSDF](https://docs.blender.org/manual/en/latest/render/shader_nodes/shader/principled.html)

## Matched renders at 640 × 480

| Case | Visible result | Untouched top green channel | Front-lip green channel |
|---|---|---:|---:|
| Pale control | Pale mint across the cushion | 0.818 | 0.752 |
| Intact green | Darker green, continuous finish | 0.620 | 0.481 |
| Local sheen reduction | Same top color, subtle darker patch at the lip | 0.620 | 0.462 |

The pale control changes both Base Color and Sheen Tint. It models the
visible failure and does not isolate a cause. The intact and worn cases share
scene-linear Base Color (0.022, 0.095, 0.032), Sheen Tint, camera and lighting.
Only the mask's influence on Sheen Weight changes. The raw-mask emission
diagnostic confirms that the sampled lip is inside the mask and the top
patch is outside. The table contains 7 × 7 patch averages in loaded PNG RGB,
not scene-linear values. The worn area gives a subtle change here and does
not reproduce discoloration, pile direction or fabric weave. The Blender
file reopened with the same mesh attribute values and only the intended
sheen input driven by the mask.

[Pale control](../../../runs/knowledge_pilot/feedback_36/washed_out.png) ·
[Intact green](../../../runs/knowledge_pilot/feedback_36/intact_green.png) ·
[Rubbed green](../../../runs/knowledge_pilot/feedback_36/rubbed_green.png) ·
[Mask diagnostic](../../../runs/knowledge_pilot/feedback_36/mask_diagnostic.png) ·
[Editable scene](../../../runs/knowledge_pilot/feedback_36/velvet_wear.blend)

The English symptom `velvet looks pale mint` returned this card first via
local MCP stdio. A separate get returned the same revision and all three
evidence pointers resolved.
[MCP delivery check](evidence/feedback_36_delivery.json)
