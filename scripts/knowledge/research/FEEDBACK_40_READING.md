# Press a closed Cloth cushion with an animated load proxy

The earlier pressure study isolated shell inflation, volume and internal
springs. This fixture adds a controlled load and follows the original
Claude probe priorities for simulating soft props.
[Pressure cushion reference](cards/pressure_cushion.md) ·
[Claude report](../../../docs/REPORT_TO_GPT_2026-12-08.md)

## Manual review

Seven new priority physics modifier pages and four supplementary pages
were reviewed, with 15 supplied figures. The supplementary entries cover
Rigid Body introduction, settings and collisions, and the Cloth Filter.
Rigid body motion changes object transforms; the Cloth fixture here uses
an animated deflection mesh. The Cloth Filter is a different Sculpt Mode
workflow. The remaining priority pages cover physics and particle-related
modifier controls. Embedded videos and linked external files were outside
the review.
[Per-page notes](feedback_40_readings.json)

The cloth collision manual describes collider participation, CCD-related
quality settings and the tradeoff between preventing penetrations and
leaving visible air gaps. The fixture retains a measured margin and does
not assume collision success from the viewport alone.
[Blender 5.2 Cloth Collisions](https://docs.blender.org/manual/en/5.2/physics/cloth/settings/collisions.html)

## Matched renders at 640 × 480

All cases use a closed quad shell, full-weight seam pins, warm front lighting
and an unchanged camera. The two loaded cases use identical proxy motion, and
the no-contact control disables only the proxy's Collision modifier.

| Case at frame 75 | Highest measured vertex under proxy center | Vertices inside measured proxy region |
|---|---:|---:|
| Unloaded | 181.8 mm | 0, proxy above the cushion |
| Proxy collision disabled | 181.8 mm | 4 |
| Proxy collision enabled | 124.5 mm | 0 |

With collision enabled, the surface visibly cups around the block and the
seam remains fixed. Clearance between the highest sampled point and the
135 mm proxy base is 10.5 mm. The press used an animated mesh, not a
force or calibrated mass. The outer proxy test samples a bounded central
region, so it does not certify ring edges or the smoothed display surface.
Measured volume fell from about 0.0539 m³ to 0.0412 m³. The exact frozen
base vertices and display subdivision survived reopening.

[No load](../../../runs/knowledge_pilot/feedback_40/rest.png) ·
[No proxy collision](../../../runs/knowledge_pilot/feedback_40/no_contact.png) ·
[Compression](../../../runs/knowledge_pilot/feedback_40/compressed.png) ·
[Editable scene](../../../runs/knowledge_pilot/feedback_40/cushion_load.blend)

The English symptom `cushion stays flat under weight` returned this card
first via local MCP stdio. A separate get returned the same revision and
all three evidence pointers resolved.
[MCP delivery check](evidence/feedback_40_delivery.json)
