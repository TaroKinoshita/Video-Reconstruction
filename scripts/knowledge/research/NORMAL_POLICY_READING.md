# Shading normals, sharpness and geometric creases — Batch 03G

2026-12-06. Six new entire articles: Edge Data, Select Loops, Vertex Crease,
Edge Split Modifier, Smooth By Angle Modifier, Shade Smooth & Flat. Editing
Normals was fully revisited; its prior review is preserved. All 16 unique
static figures inspected. Blender 5.2.0 LTS/Cycles CPU; English artifacts.

Fifteen initial finite cube controls plus one explicit face-corner-normal control;
seven actual renders, all retained as diagnostics, including two refresh/flat
controls and the explicit-normal follow-up. No excluded render trials. One initial
schema lookup on bpy.types.Mesh failed; inspecting an actual temporary Mesh
instance exposed the methods. This was not evidence that the APIs were removed.

## Distinguish the effect before choosing an operation

Face orientation determines front/back winding. Shading normals can belong to
face corners rather than just vertices. Sharp edges divide shading groups;
smooth/flat face flags select interpolation. Creases affect a consumer such as
Subdivision Surface and can change the geometric surface. Edge Split changes
connectivity itself. A sharp-looking edge is not proof of a physical bevel,
closed topology or any specific normal/crease setting.

The Edge Data article describes bevel weight, edge crease, seam, sharpness,
angle-based marking and Freestyle marks. Sharp state is the sharp_edge attribute.
Its consumers include smooth shading, Edge Split, Smooth By Angle, Weighted
Normal and exporters. Set Sharpness by Angle uses neighboring face normals;
Extend preserves existing marks while adding more. Seam marks concern UV
unwrapping and are not interchangeable with sharpness. Bevel-weight, Freestyle,
export and Extend operator execution remain documentation-only here.

## Normal editing and face flags

Editing Normals covers corner selection through combinations of vertex/edge/face
selection modes; orientation Flip/Recalculate; Set from Faces with Keep Sharp;
Rotate and Point to Target; Merge/Split/Average; clipboard normal vectors,
Smooth/Reset Vectors and face strength. Average can group corners at sharp
boundaries and weight by area or corner angle. Weighted Normal Face Influence
is a consumer of face strength, not the same as marking edges sharp. The average
figure shows different corner groups at the two demonstrated vertices.

The source states that orientation Flip/Recalculate do not edit custom split
normals. Those particular custom-normal UI operators, target selection, averaging,
clipboard, smoothing and strength controls were read, not executed. Our separate
noncustom cube flip/recalculate controls changed signed volume -8 back to +8,
without moving source vertices. This is a simple isolated shell, not a general
orientation repair for nested cavities or ambiguous surfaces.

Shade Smooth/Flat describes averaged versus face-aligned corner normals and
using Sharp or Auto Smooth for selective boundaries. We explicitly set each
polygon.use_smooth in code, rather than assuming a viewport state. All basic
cube controls retained eight vertices/six faces, original positions and closure.
Flat normals had dot(face normal)=1. Smooth normals had about 1/sqrt(3).
All twelve use_edge_sharp marks returned face-aligned corner normals; marking
only UV seams retained the smooth result. Explicit custom normals all pointing
+Z kept geometry but produced normal/face dots down to -1. Incorrect shading
normals do not necessarily imply incorrectly oriented faces or geometry.

## Important source/runtime/render discrepancy

**Marking Sharp changed the queried normals but did not change the inspected
Cycles image in this fixture.** Smooth and Sharp PNG RGB were exactly identical.
An explicit mesh.update plus Object DATA refresh also gave an identical Sharp
image. Do not mark the shading repair successful based only on attribute/RNA
or mesh.corner_normals results. The cause is unresolved; this is a bounded
observation, not a claim that all Blender/Cycles sharp-edge paths fail.

An explicit Flat control rendered flat faces. A follow-up using
mesh.normals_split_custom_set with each face normal repeated for its corners,
while retaining smooth face flags, also rendered flat faces without changing
geometry. Flat and explicit-normal display PNGs differed by at most 1/255 per
channel (464 pixels changed, mean absolute channel difference .000832/255).
That is a display-image comparison, not linear radiometry or a quality score.
The explicit-normal control reports normals_domain='CORNER' and custom data;
the Sharp-only control reports face-aligned automatic normals. No internal
renderer-cause inference was verified from those fields.

These are whole-cube flat-face alternatives, not universal fixes for selectively
sharp boundaries on curved parts or preservation of imported normal data. Apply
face-flat or explicit corner normals only where that matches intended shading.
The final comparison includes the unchanged Smooth/Sharp result, Flat and
explicit-normal controls, and crease-driven geometry changes. No negative
control was discarded merely because it contradicted expectations.

## Sharp state versus Edge Split topology

The Edge Split manual says it duplicates/disconnects edges, using angle and/or
sharp marks; nonmanifold edges always split. It warns that it is mainly retained
for compatibility and should not be used merely for shading when custom normals
can satisfy the need. Its four object images compare flat, smooth, split and
split-plus-subdivision outcomes. Our numeric sharp-only Edge Split control set
use_edge_angle=False/use_edge_sharp=True on the fully marked cube. Evaluation
produced 24 vertices, six four-vertex components and 24 boundary edges, while
the source retained a closed eight-vertex cube. The geometric surface positions
overlap, but connectivity is no longer that of a closed volume. This control was
not rendered; it cannot be claimed visually equivalent to the Sharp-only image.

## Smooth By Angle is an installed node asset

The source identifies Smooth By Angle as an Essentials Geometry Nodes asset.
Angle controls considered-smooth face angles; Ignore Sharpness overrides existing
marks. Shade Auto Smooth can add it, while Shade Smooth/Flat can remove it,
according to the source. Those Object shading operators were not run here.

The fixture loaded only the installed 'Smooth by Angle' group from the local
geometry_nodes_essentials.blend, made a NODES modifier and set its actual Angle
and Ignore Sharpness interface sockets through inspected identifiers. No asset
download or production source scene edit occurred. On an already fully sharp,
smooth-flag cube: angle120 degrees/Ignore False kept twelve sharp edges;
angle120/Ignore True cleared them; angle30/Ignore True marked twelve. Geometry
and closure stayed unchanged. Values were assigned in radians. All three are
numeric-only: their Cycles appearance was not tested. Cleanup removed all newly
loaded node groups, including any non-ManualResearch names.

## Edge/vertex creases and their consumer

Vertex Crease describes subdivision corner sharpness; edge crease is a different
domain. Runtime helpers edge_creases_ensure and vertex_creases_ensure supplied
FLOAT attributes crease_edge on EDGE and crease_vert on POINT. For a cube with
smooth faces and level-2 Catmull-Clark:

| Attribute / consumer | Volume | Nearest evaluated vertex to source corner |
|---|---:|---:|
| Edge crease 0 / use_creases=True | 2.451145 | .866025 |
| Edge crease 1 / use_creases=True | about 8 | about 0 |
| Edge crease 1 / use_creases=False | 2.451145 | .866025 |
| Vertex crease 1 / use_creases=True | 4.301774 | 0 |

All evaluated meshes had 98 vertices/96 faces and one closed component. Edge
crease1 and vertex crease1 are not the same surface merely because both retain
source-corner samples. A stored crease does nothing in this control when its
consumer disables use_creases. The nearest-vertex metric is not a radius,
Hausdorff error or manufacturing tolerance. Crease0/1 renders show geometric
outline change; crease1 with smooth shading still has broad shading gradients.
Creases are not a replacement for shading policy. The floor stayed fixed and
contact was not corrected after shrinkage. Exact radii, arbitrary poles, attribute
transfer, rigged deformation and mixed crease values remain pending.

## Loop selection prerequisites (documentation only)

Edge loops follow connected topological lines; face loops follow rows transverse
to the clicked edge, and edge rings select transverse parallel edges. Selection
mode changes the result. These need not form closed cycles. Repeating boundary
loop selection can expand to whole boundaries; Boundary Loops starts from a
selected boundary edge and offers seam/sharp/n-gon/inner/outer-corner delimiters.
Loop Inner-Region expects a closed selection: the source warns that an open
selection can select all connected faces. Boundary of Selection instead returns
the perimeter of selected face islands and may switch Face to Edge mode. All
ten figures, including hole and multi-region examples, were inspected; no click,
modal selection or new boundary-loop operator was executed through MCP.
For generation, validate intended contours/semantic selection explicitly instead
of assuming an arbitrary selected edge identifies a closed feature (proposal).

## Checks and knowledge delivery

- Is the requested change in silhouette, shading or connectivity? If unclear,
  inspect before choosing crease, normals or topology splitting.
- Did the image improve as intended? If no, inspect actual render output even
  when the normal/attribute query looks correct; retain the discrepancy.
- Is the solid still connected and closed? If no, inspect Edge Split or other
  duplication, not just apparent surface overlap or volume.
- Is the crease consumer active on the correct attribute domain? If no, inspect
  names, domain, modifier flags and order before increasing values.

Routine payload is cards/normal_geometry_policy.md and mandatory conditions;
details and evidence remain optional. APPLICATION_CONDITION_CHECKLIST.md adds a
concrete applicability checklist/walkthrough from this discrepancy. It is design,
not an implemented gate or retrieval service. Proposed builder (inference;
unimplemented): require requested effect, eligible features, normal-data policy,
topology/closure requirements and active consumers, then measure actual post-state
and inspect target views. No automatic normal fixer or renderer-cause diagnosis
was implemented. Model comparison remains paused.

Next broaden UV/seam/attribute propagation prerequisites for reusable editable
surfaces; additional normal/operator and ambiguous selection variants are pending.
