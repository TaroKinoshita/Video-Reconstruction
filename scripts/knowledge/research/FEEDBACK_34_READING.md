# Preserve painted color while exposing metal at edges

The expanded Claude report describes six small bare-model probes. The fan
assembly was mostly sound, but its worn green finish rendered as exposed
metal. The upholstery and book examples lost their intended color as well.
This checkpoint moves paint-mask technique ahead of the scheduled fan-cage
assembly. It leaves the general frame-color check to the parallel Claude work.
[Claude report](../../../docs/REPORT_TO_GPT_2026-12-08.md)

## Manual review

Ten new priority pages and 22 distinct supplied figures were reviewed.
The Mesh Bevel node exposes separate selections for newly generated edge
and vertex faces. Its documented Geometry Nodes setup was read as an
alternative. This fixture uses the ordinary Bevel modifier's separate
material index. The Noise examples show why lattice-aligned discrete
samples can collapse to one value and why a slightly tilted plane can
exhibit banding. The Color Ramp diagrams show that alpha and color are
separate outputs. The material-preview montage illustrates shape-dependent
appearance and supports verifying the finish in the actual camera.
[Per-page notes](feedback_34_readings.json)

The Principled manual distinguishes dielectric reflection from metallic
response. The pixel measurement below checks whether the rendered face
retains green relative to a matched control. It does not equate the
display-referred render with the scene-linear shader input.
[Principled BSDF](https://docs.blender.org/manual/en/latest/render/shader_nodes/shader/principled.html) ·
[Blender 5.2 color management](https://docs.blender.org/manual/en/5.2/render/color_management/system_configuration.html)

## Matched renders at 640 × 480

| Case | What changed | What the image shows |
|---|---|---|
| Blown mask | Every face eligible; threshold below the normalized noise range | The housing appears neutral and metallic |
| Intact paint | Both slots block the wear mask | Green faces and an uninterrupted edge highlight |
| Edge chips | Only bevel faces eligible; threshold 0.54 | Green faces with intermittent neutral chips |

Scene-linear paint RGB was (0.057, 0.235, 0.077). In the 7 × 7 front-face
patch the loaded PNG's green surplus over red and blue was under 0.002
for the blown mask and over 0.17 for both painted cases. The chipped and
intact patch RGBs differ by less than 0.001 per channel. Match the
technique to the reference, which may call for primer, dents or mottling
away from the edge. This comparison checks the combined correction; it
does not estimate the effect of each mask edit separately. It also does
not measure global chip coverage or user preference.

[Blown mask](../../../runs/knowledge_pilot/feedback_34/blown_mask.png) ·
[Intact paint](../../../runs/knowledge_pilot/feedback_34/intact_paint.png) ·
[Edge chips](../../../runs/knowledge_pilot/feedback_34/edge_chips.png) ·
[Editable scene](../../../runs/knowledge_pilot/feedback_34/painted_metal.blend)

The English symptom `worn paint looks like bare metal` returned the complete
card first over local MCP stdio. A separate get returned the same card revision,
and all three evidence pointers resolved.
[MCP delivery check](evidence/feedback_34_delivery.json)

Continue pinned or gathered cloth, then base-color-preserving surface
techniques and curved ornament contact. Keep assembly and cord work behind
these topics until further bare-versus-card probes change the order.
