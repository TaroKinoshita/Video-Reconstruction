# Fit upholstery piping to the arm seam

The expanded Claude probe reported a ring attached to the front of a
rolled chair arm. This fixture isolates the seam route and its distance
from the finished upholstery. The original form is a generic rounded
arm and stand.
[Claude report](../../../docs/REPORT_TO_GPT_2026-12-08.md)

## Manual review

Fourteen new priority curve pages and eleven supplied illustrations were
reviewed. They include curve sampling and topology, spline evaluation,
subdivision, tilt and surface-root deformation. The latter uses implicit
UV and rest data to transform roots. The fixture instead fits guide
positions to the actual static mesh with nearest-surface queries and uses
an editable swept Curve profile. The manual's geometry section describes
round bevel depth, cross-section resolution and end caps.
[Per-page notes](feedback_43_readings.json) ·
[Blender Curve Geometry](https://docs.blender.org/manual/en/5.1/modeling/curves/properties/geometry.html)

## Matched renders at 640 × 480

| Case | What was varied | Visual result |
|---|---|---|
| Cap ring | Closed cross section at the nose | The ring remains confined to the front end |
| Floating seam | U-shaped route, centerline about 16 mm above the surface | A clear gap is visible along the upper edge |
| Fitted seam | Same route, centerline about 1.4 mm below the surface | The exposed part of the cord follows the nose and the arm |

All cases use a 4.2 mm cord radius and the same light and camera. The two
seam cases use 157 control points each. Sampled fitted segment midpoints
ranged from −1.54 to −1.40 mm and the fitted route spans 0.995 m along
the arm. Distances are signed along the closest mesh normal for the
sampled centerline, not a full tube-to-surface collision analysis. The
final scene reopened with identical editable curve points. The run did
not test multiple chair geometries or motion.

[Cap ring](../../../runs/knowledge_pilot/feedback_43/cap_ring.png) ·
[Floating seam](../../../runs/knowledge_pilot/feedback_43/floating_seam.png) ·
[Fitted seam](../../../runs/knowledge_pilot/feedback_43/fitted_seam.png) ·
[Editable scene](../../../runs/knowledge_pilot/feedback_43/armrest_piping.blend)

The English symptom `arm piping looks like a ring` returned this card
first via local MCP stdio. A separate get returned the same revision, and
all three evidence pointers resolved.
[MCP delivery check](evidence/feedback_43_delivery.json)
