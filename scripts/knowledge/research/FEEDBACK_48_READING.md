# Keep a decorative stitch line inside a draped cloth edge

This study extends the cloth techniques prioritized in the Claude report.
It distinguishes a border cord around a cut edge from a decorative
thread path inside a hem. [Claude report](../../../docs/REPORT_TO_GPT_2026-12-08.md)

## Manual review

Read 29 priority articles and inspected all 30 distinct figures. The
articles cover corner and edge navigation, mesh normals and shading
writes, field evaluation and list operations. The Edges of Vertex
example ranks edges using a field and reads the selected edge in a
different domain. [Per-page notes](feedback_48_readings.json)

Edge Neighbors counts the faces that use each edge. Mesh to Curve
accepts an edge-domain selection and converts connected strings into
splines. Those two tools are used with different selections below.
[Edge Neighbors offline extract](../../../runs/manual_5_2/pages/modeling/geometry_nodes/mesh/read/edge_neighbors.json) ·
[Mesh to Curve online documentation](https://docs.blender.org/manual/en/5.0/modeling/geometry_nodes/mesh/operations/mesh_to_curve.html)

## Matched renders at 640 × 480

All three renders use the same indigo cloth, shape-key drape, table and
camera. The perimeter case sweeps the thread profile along the one-face
edges. The inset case uses a Boolean Edge attribute on a loop two grid
steps inside the original cloth, 28 mm on the flat pattern.

| Case | Path edges | Evaluated thread faces |
|---|---:|---:|
| Plain cloth | 0 | 0 |
| Perimeter trim | 160 | 1,600 |
| Inset stitch line | 144 | 1,440 |

The inset path leaves a clear strip of cloth before the cut edge. With the
drape set to zero, the inset loop has the same 1,440 thread faces and the
height span drops to the thickness of the thread profile. This checks
that the generated thread follows the deformed cloth. The saved file
reopened with the same inset geometry. The fixture uses a continuous
cord to show the stitch path and a shape key for repeatable folds.

[Plain](../../../runs/knowledge_pilot/feedback_48/plain.png) ·
[Perimeter](../../../runs/knowledge_pilot/feedback_48/perimeter.png) ·
[Inset](../../../runs/knowledge_pilot/feedback_48/inset.png) ·
[Editable napkin](../../../runs/knowledge_pilot/feedback_48/cloth_stitch_path.blend) ·
[Technique](cards/cloth_inset_stitch_path.md)

## Knowledge retrieval

The local MCP server returned the technique first for both `cloth stitch
line hugs the cut edge` and `napkin hem needs an inset stitch line`. The
direct lookup matched the search revision and all three evidence
references resolved. [MCP verification](evidence/feedback_48_delivery.json)
