# Preserve individual book colors while wearing the spine corners

The expanded Claude probe reported that spine lettering and bands were
present, but a material wiring error turned every cover off-white and
there was no corner wear. This controlled shelf uses the project's
editable book mesh generator, with a shared cover material and three
linked meshes. Six independent Object Colors represent the dye palette.
[Claude report](../../../docs/REPORT_TO_GPT_2026-12-08.md) ·
[Prior editable bookshelf recipe](cards/editable_bookshelf_arrangement.md)

## Manual review

Ten new priority pages and eight supplied illustrations were reviewed.
Object and Geometry Nodes instancing pages provide terminology for choosing
between true instances and separate objects that share a mesh. The text
utilities establish a basis for future spine lettering. The String to Curves
example uses a second text box for the remainder and retains curve instances
until downstream processing. This fixture has separate gilt rules and does
not test text layout.
[Per-page notes](feedback_37_readings.json)

The manual dials in Object Color separately from other viewport shading
sources. The rendered behavior confirmed here depends on the explicit
Object Info Color link into the binding shader.
[Blender 5.2 Viewport Display](https://docs.blender.org/manual/en/5.2/scene_layout/object/properties/display.html)

## Matched renders at 640 × 480

| Comparison | Result |
|---|---|
| Missing dye link | All six covers use the same pale fallback despite distinct Object Colors. |
| Dye link with zero wear | Six distinct binding colors appear with the same geometry, camera and light. |
| Dye link with corner wear | The colors remain visible across the spines. Small pale scuffs appear near corners. |

Across the six spine-center samples, maximum pairwise distance in loaded PNG
RGB was 0.051 with the missing link and 0.493 after reconnecting it. Adding
wear changed no sampled center by more than 0.001 RGB distance. It changed
all six near-corner samples by 0.005–0.016 (rounded). The subtle scuff
affects color only. This fixture does not establish a physically accurate
wear pattern and does not address intersecting stacked books. The final file
reopened with six separate objects, three linked meshes, independent colors
and one shared cover material. Pages and gilt use separate materials.

[Missing dye link](../../../runs/knowledge_pilot/feedback_37/missing_dye_link.png) ·
[Intact dye](../../../runs/knowledge_pilot/feedback_37/intact_dye.png) ·
[Localized scuff](../../../runs/knowledge_pilot/feedback_37/localized_scuff.png) ·
[Editable shelf](../../../runs/knowledge_pilot/feedback_37/bookbinding_wear.blend)

The English symptom `book covers came out white` returned this card first via
local MCP stdio. A separate get returned the same revision and all three
evidence pointers resolved.
[MCP delivery check](evidence/feedback_37_delivery.json)
