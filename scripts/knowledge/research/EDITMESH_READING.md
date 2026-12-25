# Extrusion, inset and solidify — Batch 03C

Read 2026-12-06. Eight new entire articles: Extrude Region, Extrude Faces,
Extrude Faces Along Normals, Extrude Individual Faces, Extrude Manifold, Inset
Faces, Solidify Faces, and the Mesh Extrude menu. All 25 unique static PNGs
inspected (28 occurrences because Extrude Faces repeats three Region images).
The Manifold GIF has 217 decoded frames: a 12-stage temporal overview was
inspected, but full animation inspection remains pending. Its article is counted
as full text, not text-plus-all-figures. Seven new figure-complete articles.

Live runtime: Blender 5.2.0 LTS; BMesh numerical controls and two Cycles CPU
24-sample renders. Original scene/file and Linear Rec.709 working space retained.
Sixteen finite geometry cases, plus two inspected material presentations. An
earlier 14-case numeric pass preceded the two added controls; no failed probes
or excluded render trials. No UI interaction/cancellation experiment was run.

## Extrude is topology plus a separate displacement

The Region article describes vertex-to-edge and edge-to-face extension, and
how only the selected region boundary forms side walls. Internal selected edges
remain inside the moving cap. An open face patch can retain an original cap,
while extruding a face of a closed volume removes the old internal face.
Selecting an entire closed volume has no region boundary: the manual describes
duplication into unconnected volumes. This is not a general solid-union command.

Extrude Faces normally constrains displacement to the average normal; axis and
orientation controls change that direction. RMB/Esc cancels the **move** but
leaves new geometry, according to the source. Mirror/proportional controls can
move other elements without the expected extruded topology. For code, explicitly
control selection, topology creation, displacement and postconditions; do not
infer success from an operator result or visible location alone.

Runtime `bmesh.ops.extrude_face_region` returns mixed geometry. This fixture
passes selected faces plus their edges, filters returned `BMVert` elements, then
uses `bmesh.ops.translate`. A 2 by 1 open plane extruded .3 became a closed
8-vertex/6-face prism with volume .6. The same operation with zero displacement
still produced 8 vertices and 6 faces, with four coincident vertex pairs, four
zero edges and four zero-area faces. It had zero boundary/nonmanifold edges:
edge incidence alone did not expose geometric degeneracy.

On a size-2 cube, extruding only the top by .3 retained one closed component,
volume 9.2, with no zero-area faces. Extruding all six faces made two 8-vertex
components; their signed volume sum nearly cancelled because orientations
opposed. Never use that sum as a union volume or outward-normal certificate.

Two adjacent planar faces extruded as a region produced one closed prism.
`extrude_discrete_faces` followed by translating each returned face .3 instead
produced six boundary edges and two coincident top vertex pairs. It creates
individual face topology, not separate closed editable Objects. Neither equal
numeric volume nor visually overlapping surfaces establish closure/welding.

## Normals and manifold tools: read, schema checked, not fully exercised

Extrude Along Normals displaces each vertex along its normal, unlike a shared
translation axis. Convex patches can grow in face size. Offset Even changes
the target from equal vertex displacement toward equal face offset. The source
figures show curved-patch size changes and the corner-thickness difference.
Its Flip Normals and Dissolve Orthogonal Edges options affect orientation and
coplanar connectivity. These behaviors were read; curved-patch/even-normal,
mirror/proportional and arbitrary-manifold-operation probes were not run.

Extrude Manifold enables Dissolve Orthogonal Edges and can split/remove adjacent
faces during inward extrusion. The sampled GIF stages show an outward block,
long bar and inward side recess. The name is not evidence that arbitrary input
becomes valid or that intersections are solved. The GIF's complete sequence and
actual manifold tool behavior remain pending, rather than marked certified.
The menu's Extrude Repeat is described relative to view direction and exposes
Steps/Offset/Scale Offset; use explicit coordinates for reproducible generation
(proposal). Spin, vertex and edge subtools are cross-references, not new full
reading in this batch.

## Inset border, inner surface and depth

Inset introduces border faces around a connected selected patch. Individual
mode does it per face. Boundary controls borders on open edges; Offset Even
maintains edge widths instead of equal corner displacement. Offset Relative
scales offsets by neighboring edge lengths; Edge Rail aligns new border edges
to existing internal edges. Outset reverses border direction; Select Outer
changes selection; Interpolate transfers mesh data. Depth can move vertices
along their normals, so on nonplanar regions it is not just a rigid cap move.
The figures compare region depth, even-offset acute corners and rail alignment.

Important API mismatch: UI `bpy.ops.mesh.inset` has Boundary/Even/Interpolate
defaults true. `bmesh.ops.inset_region` defaults them false. An open single quad
with only thickness=.1 stayed at four vertices/one face. Explicit Boundary and
Even produced eight vertices/five faces, with inner extents +/- .9 and +/- .4.
With Even false, each coordinate inset was .1/sqrt(2), about .07071, on this
rectangular control. These values are not arbitrary-shape width guarantees.

On the same two-quad patch, region inset produced 12 vertices/8 faces, while
individual inset produced 14/10 and borders around both centers. Both remain
open surfaces; inset alone does not create depth or a closed solid. Attributes,
relative offsets, rail/outset/selection flags and excessive-width intersections
remain documentation/API scope only; transfer/intersection probes were not run.

## Closed recessed panel and solid thickness

On a closed size-2 cube, inset the top .2, retain the original face reference
(which becomes the inner face in this tested operation), then region-extrude
that inner face with displacement (0,0,-.25). The result had 16 vertices,
14 faces, one component, zero boundary/nonmanifold/zero edges/zero-area faces,
and volume 7.36 rather than 8. Outer bounds stayed +/-1. The source-style flat
inset control retained volume 8. Both renders were inspected from the same
oblique camera: the recessed version shows side walls, occlusion and depth.
Two related material colors delineate the flat inset; color alone is not relief.
Dimensions are deliberately large diagnostics, not furniture standards. A
separate insert/door/glass, hinges, bevels and through-holes were not built.

Solidify Faces is a mesh edit; the already-reviewed Solidify modifier retains
editable thickness controls and more options (`cards/shell_panel.md`). Source
edit-tool thickness is positive inward relative to normals, negative outward.
`bmesh.ops.solidify` confirmed z=-.2..0 for +.2 and z=0...2 for -.2 on the
upward-facing plane. Both had zero boundary edges. Negative thickness retained
inward orientation (signed volume -.4); recalculating all face normals on this
simple isolated shell gave +.4 without moving vertices. This is a BMesh fixture
finding, not a blanket claim about UI operators or a repair for nested cavities.
Do not treat manifold incidence as proof of outward orientation or self-intersection
absence; validate components, orientation, degeneracy and intended volume too.

## Questions, retrieval and proposed mechanism

- Is there actual recess depth and an intact back? If no, inspect inner-face
  selection, displacement, remaining thickness and closure, not just colors.
- Are intended neighboring faces connected? If no, distinguish region from
  individual operations; check coincident vertices before any deliberate weld.
- Is the output one intended solid? If no, inspect component count, full-shell
  selection, zero displacement and normal orientation.
- Is the border the intended width? If no, inspect Even/Relative/Boundary and
  coordinate scale before copying a UI thickness into BMesh.

Routine payload is `cards/recessed_panel.md` plus mandatory metadata conditions.
Full metrics/coordinates and API signatures are optional evidence. No knowledge
server, ranking, provider integration or model-quality comparison was implemented.

Proposed builder (inference; unimplemented): accept closed-source topology,
target face identity, border width, recess depth and minimum back thickness;
reject zero displacement/invalid borders and excessive depth before mutation;
validate finite dimensions, components, degeneracy, orientation and interference
afterwards. Retain each independently editable prop/insert as its own Object.
Next broaden filling/bridge/merge prerequisites rather than enumerate additional
inset parameter variants without a reconstruction need.
