# Fill, bridge and weld — Batch 03D

2026-12-06. Four new entire articles: Bridge Edge Loops, Merge, New Edge/Face
from Vertices, Weld Modifier. Two complete revisits: Fill and Grid Fill (previous
08C records preserved). All 36 unique static figures inspected. No new animation
or SVG coverage is claimed. Target manual 5.2; live Blender 5.2.0 LTS.

Eighteen final mesh controls plus an isolated BMesh reference-lifetime probe;
three final Cycles CPU renders. Detailed raw coordinates remain optional evidence.
The initial aggregate probe stopped at invalid cached BMVert references; an
isolation scan identified the three weld controls. Creating the custom-data layer
before vertices fixed setup. Two later full 18-case passes were run; the last
separates attribute averaging from positional centroid. No excluded render trials.

## Choose topology for the intended opening

Fill triangulates a closed selected outline and supports interior holes. New
Edge/Face can make an edge from two vertices or an n-gon from a larger outline;
one n-gon does not represent a hole. Interior edge networks can produce multiple
faces. The New Edge/Face article also describes incremental boundary filling and
dissolving selected existing faces, rather than overlaying new ones. Those
selection-dependent UI paths were read and their figures inspected, not simulated.
The source's nonconvex outlines and interior networks do not justify arbitrary
3D point-cloud reconstruction or hidden-surface inference.

Two concentric square loops, outer half-width 1 and inner .6, were passed to
`bmesh.ops.triangle_fill`, with explicit normal (0,0,1) and use_beauty=True.
Eight triangles had total area 2.56 (=4-1.44), one component and eight intended
boundary edges. An off-diagonal vertical ray through the center hit no face;
a ray through the frame hit one. Both boundaries are intentional in this
single-surface diagnostic. A volume-producing frame still needs side/back
geometry or a separately validated thickness operation.

Passing those same edges to `bmesh.ops.contextual_create` instead made two
overlapping quads, two components, total area 5.44 (=4+1.44), with two center
ray hits. In the inspected render, the center became a dark coplanar-overlap
artifact instead of showing the ochre floor through the intended opening. A
frame-like image alone is insufficient: ray coverage, area and topology expose
the covered hole. The source figures similarly distinguish a hole-aware fill
from n-gon boundary creation. This is a finite planar test, not a general nesting
classifier or robust tolerance policy for touching/overlapping outlines.

## Grid Fill: UI preparation differs from the low-level operation

The article supports roughly rectangular outlines/opposing sides or replacing
a rectangular face patch. Matching opposing counts give better results; Span
chooses columns, Offset chooses the first corner, and Simple Blending simplifies
interpolation. Its warning about disconnected chains concerns missing wire or
boundary connections, rather than requiring every selected chain to be closed.
The inspected example shows curved opposite sides joined by a quad grid.

Runtime `bmesh.ops.grid_fill` has edges/material/smoothing/simple-interpolation
parameters, not UI Span/Offset. The UI operator `bpy.ops.mesh.fill_grid` exposes
span/offset. Passing all eight edges of our closed rectangular boundary directly
to the BMesh operation returned no faces. Two isolated selected three-edge
chains also returned no faces. Adding two **unselected connecting edges** to
complete the rectangular boundary, then passing only the two opposing chains,
produced three quads, area 3. This is low-level input preparation, not a claim
that the documented UI closed-loop workflow fails. Face-patch replacement,
Span/Offset UI execution, curved interpolation and unequal grids remain pending.

## Bridge joins sides; caps and cavities are separate policies

The manual's loops can be open edge chains. The UI operation removes selected
faces before bridging; the low-level `bmesh.ops.bridge_loops` receives edges and
must not be assumed to delete source caps. Connect Loops can form a chain, close
last-to-first, or pair loops. Merge collapses loops instead of creating walls;
Merge Factor interpolates their locations. Twist shifts vertex correspondence.
Number of Cuts and Linear/Blend Path/Blend Surface interpolation, Smoothness and
Profile shape control intermediate loops in the UI. The figures compare these,
equal/unequal counts, face openings, multiple loops and textured surface blending.
Reading that texture example does not validate our UV/attribute continuity.

Runtime BMesh bridge exposes pairing/cyclic/merge/factor/twist, but not UI cuts,
profile or interpolation. Do not pass unsupported UI keywords. Its merge_factor
default is 0; UI default is .5. Explicit settings avoid unintended displacement.
Eight-vertex rings of radius .75 at z=-.75/.75 produced eight side quads,
16 boundary edges and one component. `holes_fill` on those boundaries with
sides=8 added two 8-gon caps: ten faces, no boundary/nonmanifold/zero elements,
positive volume 2.386485, matching the octagonal prism. This is a filled solid,
not a hollow tube with wall thickness. Recalculate normals here only for this
simple isolated shell; nested cavities need their own orientation policy.

Eight-to-six rings connected with 14 triangles, so unequal loops are not an
all-quad guarantee. Twist=1 changed correspondence/surface shape while retaining
the same open boundaries; no universal sign/start-index or self-intersection
claim is made. Merge Factor 0 retained the lower ring at z=-.75 in this fixture;
.5 placed it at z=0. Both left eight wire edges and **no faces**. An operation
with zero boundary edges can therefore still be a wire loop, not a solid.

## Merge and Weld: choose survivors, position and data explicitly

Merge at Center uses the average of vertex positions, not bounds center. Cursor
uses the 3D Cursor; Collapse acts per connected island. First/Last rely on
selection history that can be lost when switching modes. By Distance clusters
nearby vertices; the source's Centroid Merge averages positions, while disabling
it retains an original vertex nearest that average. Unselected expands eligible
targets; UV and sharp-edge options handle additional data. These UI selection,
UV/custom-normal and clustering details were read/schema-checked, not executed.

API differences matter: `bpy.ops.mesh.remove_doubles` exposes use_centroid=True
by default; `bmesh.ops.remove_doubles` exposes verts/use_connected/dist, without
that centroid flag. It is not safe to silently substitute one for the other.
Our seam controls comprise two separate quads separated by .0004 in unit-scale
local coordinates. dist=.0001 kept eight vertices/two components; .001 produced
six vertices/one open sheet component. This changes connectivity, not thickness
or closure. Larger tolerance is not a general cleanup strategy for intentional
gaps or neighboring independently editable props.

For controlled correspondence, three vertices at x=0/.08/.1 with float values
1/8/30 were explicitly mapped to the x=.08 vertex via `weld_verts(targetmap=...)`.
use_centroid=False/average_vert_data=False retained x=.08/value8. Enabling only
use_centroid produced x=.06/value13. Enabling only average_vert_data retained
x=.08 but value13. Thus in this probe centroid averaging also changed the float
attribute despite average_vert_data=False. Do not infer identity or arbitrary
UV/integer/deform-layer policy from position averaging. Preserve provenance and
choose semantic attributes deliberately (recommendation; no production merger).

The Weld modifier retains source meshes. Its All mode can merge loose parts;
Connected limits merges to attached geometry. Only Loose Edges in Connected
mode restricts collapse to short edges with no adjacent face. Vertex Group
eligibility uses positive weights, and inversion reverses weights. In our seam,
mode ALL/distance .001 evaluated to six vertices/one component, CONNECTED kept
eight/two; both source meshes retained eight. Exact properties: mode ('ALL' or
'CONNECTED'), merge_threshold, loose_edges, vertex_group, invert_vertex_group.
Loose-edge/group/inversion, nonuniform transforms, modifiers stacks and arbitrary
topology remain untested. Modifier ownership does not merge separate Objects.

## Runtime reference lifetime

A focused follow-up created one BMVert, then added a float custom-data layer.
The old Python element reference changed from valid to invalid; refreshing it
from bm.verts yielded a valid reference, with vertex count still one. This
explains our setup ReferenceError. Create needed layers before caching element
references, or reacquire/validate references after such mutations. The evidence
is this specific runtime sequence, not a claim that every layer operation always
invalidates every BMesh element type. All temporary scenes/data were cleaned up.

## Checks and proposed mechanism

- Should the opening be visible through? If yes but no floor/background appears,
  inspect filled/overlapping caps and ray coverage, not just boundary outlines.
- Are loops connected along the intended sides? If no, inspect correspondence,
  twist and source-cap removal; adding end caps cannot repair crossing walls.
- Is the output a solid, surface or wire as intended? If no, inspect face count,
  boundaries, components, degeneracy and normal orientation together.
- Did welding move important geometry or semantic attributes? If yes, reduce the
  eligible set, define explicit targets/averaging policy and restore intended gaps.

Routine payload: `cards/loop_connector.md` plus mandatory metadata conditions.
Details, raw vectors, source figures and negative controls are optional backing.
Proposed builder (inference; unimplemented): accept explicit ordered loops and
opening/cap policy; validate correspondence and only merge declared seams;
audit area/ray coverage for planar openings and topology/attributes after joining.
Keep distinct props/assemblies independently editable. No knowledge server,
retrieval ranking, provider integration or model-quality comparison was run.
Next broaden mesh cutting/dissolve/topology editing prerequisites, reserving
more join variants for concrete reconstruction failures.
