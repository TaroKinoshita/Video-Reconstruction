# Fit a horizontal book stack beside upright books

The expanded Claude probe reported that the horizontal stack intersected
the upright books. A prior checkpoint addressed dye and corner wear. This
fixture holds the book shapes, yaw and stacking offsets constant while
testing the placement of the group.
[Claude report](../../../docs/REPORT_TO_GPT_2026-12-08.md) ·
[Bookbinding color and wear](FEEDBACK_37_READING.md)

## Manual review

Twelve priority scene layout and geometry-read pages and seven supplied
illustrations were reviewed. Object transforms and linked mesh data belong
to different datablocks. Affect Only settings, cage pivots and geometry
field contexts can change the meaning of a measurement or transformation.
The floor and shelf height checks use a single world coordinate frame.
[Per-page notes](feedback_44_readings.json)

Blender's Bounding Box documentation distinguishes instance bounds from
realized aggregate geometry. The fixture uses transformed corners of
separate mesh objects to compute its own separating-axis check.
[Blender 5.2 Bounding Box](https://docs.blender.org/manual/en/5.2/modeling/geometry_nodes/geometry/operations/bounding_box.html)

## Matched renders at 640 × 480

| Placement | Overlapping upright/stack box pairs | Worst pair's separating-axis margin | Gap under bottom book |
|---|---:|---:|---:|
| Overlap | 4 | −74.0 mm | 0 mm |
| Lifted | 0 | 10.0 mm | 300 mm |
| Supported and clear | 0 | 15.2 mm | 0 mm |

The final stack moves 90 mm horizontally. Adjacent stack levels stay in
contact by their vertical intervals, and each upper center stays inside
the lower book's projected footprint. The corrected file reopened with
the same positions and a separating-axis margin above the 12 mm search
target. The envelope check is exact for the rectangular bounding boxes
at the tested poses and conservative for detailed mesh shapes. Its margin
is a separation along a tested axis, not the closest surface-to-surface
distance. The support values do not establish physical stability.

[Overlap](../../../runs/knowledge_pilot/feedback_44/overlap.png) ·
[Lifted](../../../runs/knowledge_pilot/feedback_44/lifted.png) ·
[Supported](../../../runs/knowledge_pilot/feedback_44/supported.png) ·
[Editable shelf](../../../runs/knowledge_pilot/feedback_44/book_stack_clearance.blend)

The English symptom `stacked books intersect the upright row` returned this
card first via local MCP stdio. A separate get returned the same revision,
and all three evidence pointers resolved.
[MCP delivery check](evidence/feedback_44_delivery.json)
