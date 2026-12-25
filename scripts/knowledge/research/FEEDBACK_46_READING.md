# Keep grime in painted drawer recesses

The Claude report listed crevice dirt among its priorities for aged
materials. This study tests a green painted drawer with a recessed border and
an independently modeled brass pull. [Claude report](../../../docs/REPORT_TO_GPT_2026-12-08.md)

## Manual review

Reviewed 25 priority articles and 75 distinct source figures. The articles
cover texture fields, shader graph structure, reusable logic and coordinate
conversions. Geometry texture examples frequently reuse shader figures,
so check which coordinate the host uses when the socket is unconnected.
Both spherical conversion pages were read. Their descriptions of Theta
give different reference axes. The F47 runtime check confirmed signed
elevation from the local XY plane. [Per-page notes](feedback_46_readings.json) ·
[F47 runtime check](FEEDBACK_47_READING.md)

The previously reviewed Blender 5.2 Ambient Occlusion article describes
self-occlusion via Only Local, the distance limit, and the difference
between scalar and tinted outputs. The online material also discusses
render cost and the option of baking for static geometry.
[Blender 5.2 offline extract](../../../runs/manual_5_2/pages/render/shader_nodes/input/ao.json) ·
[Ambient Occlusion node](https://docs.blender.org/manual/en/latest/render/shader_nodes/input/ao.html) ·
[Cycles render baking](https://docs.blender.org/manual/en/latest/render/cycles/baking.html)

## Matched renders at 640 × 480

The fixed scene uses petrol-green paint and a sepia deposit color. The
front and its molded return are one mesh. The cast shadow below the brass
pull exists in every case. Comparing the second and third cases isolates
the effect of changing the scope of the material mask.

| Case | Open panel green | Recess corner green | Under-pull green |
|---|---:|---:|---:|
| Clean paint | 0.627 | 0.596 | 0.494 |
| AO includes all objects | 0.623 | 0.430 | 0.466 |
| Object-local AO | 0.626 | 0.429 | 0.491 |

Values are means of the green channel in three matching 7 × 7 patches from
the Blender-loaded PNGs. The object-local mask retains the darker corner
and recovers almost all of the extra darkening below the pull. The open
panel retains its green paint. These values apply to this camera, finish,
and drawer profile. The editable file reopened with Only Local enabled and
the 10.5 cm AO Distance intact.

[Clean](../../../runs/knowledge_pilot/feedback_46/clean.png) ·
[All objects](../../../runs/knowledge_pilot/feedback_46/all_objects.png) ·
[Object local](../../../runs/knowledge_pilot/feedback_46/object_local.png) ·
[Editable drawer](../../../runs/knowledge_pilot/feedback_46/drawer_crevice_grime.blend) ·
[Technique](cards/crevice_grime_local_ao.md)

## Knowledge retrieval

The local MCP server returned the card first for both `drawer grooves look
too clean` and `hardware leaves a dirt halo`. A direct fetch matched the
search revision and all three evidence references resolved.
[MCP verification](evidence/feedback_46_delivery.json)
