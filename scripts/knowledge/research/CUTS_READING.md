# Cutting, dissolving and mesh ownership — Batch 03E

2026-12-06. Seven new complete articles: Bisect, Deleting & Dissolving, Split,
Separate, Triangulate Faces, Knife Topology Tool, Triangulate Modifier. All
31 unique raster figures inspected, including two dissolve illustrations already
seen in the previous New Edge/Face article. No animation/SVG backlog resolved.
English artifacts; manual 5.2, live Blender 5.2.0 LTS.

Fourteen BMesh/evaluated-modifier controls, two actual Separate operator cases,
two final Cycles CPU renders and a comparison inspected. Separate initially
failed mesh.select_all.poll in the isolated scene; an explicit edit_object
override fixed operator context. Failed fixture data were cleaned up. No failed
or excluded render trials. Original Scene/file/three Objects and Linear Rec.709
retained; no research IDs or Objects in Edit Mode remain.

## Bisect geometry, side policy and cap policy

Bisect cuts selected geometry with an infinite plane; Plane Point/Normal allow
numeric placement. Flip reverses which side is outer. Clear Inner/Outer deletes
one side, with the source explicitly warning that it can also affect geometry
not originally selected. Axis Threshold permits reusing near-plane vertices.
Fill covers cut holes, with surrounding material/UV/color assignment in the UI.
The source examples show a car section and a textured filled hemisphere.

Our low-level `bmesh.ops.bisect_plane` accepts geom, dist, plane_co/plane_no,
use_snap_center and clear_outer/clear_inner. It has **no use_fill input**, unlike
`bpy.ops.mesh.bisect`. Passing the entire original mesh avoids an untested
partial-selection policy. All coordinates here are local with Object scale one;
arbitrary transformed plane conversion and tolerance scaling remain pending.

On a size-2 cube, plane x=0, normal +X and dist=1e-6:

- No clearing: 12 vertices/10 faces, original bounds and volume 8, one closed
  component. The cut adds topology; it does not separate objects or halves.
- Clear Outer: x=-1..0, eight vertices/five faces, four boundary edges.
- Reversing the normal with Clear Outer: x=0..1, four boundary edges.
- Clear Outer plus explicit cap: eight vertices/six faces, zero boundary,
  nonmanifold, zero-length or zero-area elements; one component and volume 4.

Only valid boundary BMEdges from `result['geom_cut']` were passed to
`bmesh.ops.holes_fill(sides=4)` for this single rectangular cut. The cap was
explicitly assigned material slot 1 and simple-shell normals recalculated.
This is not equivalent to automatic UI UV/color/material interpolation, not a
general cap-with-holes algorithm, and not permission to fill every pre-existing
boundary indiscriminately. Nested/concave contours and partial selection need
separate policies. The inspected open/capped renders show the missing side and
the new ochre cap from the same camera.

Crucially, the **open** half also returned signed volume about 4, exactly like
the closed half. Its missing plane lies at x=0, so that scalar does not expose
the missing face. Volume is meaningful only with suitable topology/orientation
checks; zero boundary edges alone is also insufficient for degenerate/wire cases
as earlier batches showed. Cut plane, cap eligibility and closure are independent.

## Delete, dissolve and simplification boundaries

The Delete menu distinguishes vertex/edge/face deletion and variants retaining
orphaned lower-dimensional elements. Dissolve instead joins surrounding faces
(or adjacent wire edges) rather than intentionally leaving a surface hole.
Dissolve Vertices has Face Split/Tear Boundaries options; Dissolve Edges applies
to edges with exactly two adjacent faces, with optional vertex removal, angular
corner preservation, Face Split and Preserve Quads. Dissolve Faces merges each
connected patch. F on existing faces can dissolve rather than add a face.

Limited Dissolve uses face-normal angle: coplanar is 0 degrees, not 180. All
Boundaries can remove boundary vertices with two neighboring edges. Delimit
can preserve normal, material, seam, sharp or UV discontinuities. Collapse
differs by reducing connected patches to vertices and interpolating data; Edge
Loops is a dissolve variant with different resulting selection. The figures
contrast split/tear, dissolve, collapse and retained shape at lower edge count.
Most of these selection/data switches remain documentation/API scope only.

Two adjacent planar quads were used for finite controls. Deleting their shared
edge with BMesh context='EDGES' removed both faces, leaving six wire edges.
Dissolving that edge kept area 2 in one six-sided face. These are different
topology operations, despite both reducing edge count. An n-gon's presence does
not guarantee good tessellation, deformation or a general surface-preserving LOD.

Limited Dissolve with angle_limit=radians(1), explicit full vertex/edge lists,
use_dissolve_boundaries=False and no delimit merged the planar material-0 and
material-1 faces into one material-1 quad. Delimit={'MATERIAL'} retained both
quads and their separate indices. The surviving merged material is observed,
not an index-selection promise. A folded control with slope .4 over width 1
retained its two faces under the same 1-degree threshold. Seam/UV/sharp/normal
delimiters, Preserve Quads, attribute interpolation and actual simplification
render quality were not tested. No automatic production decimator was built.

## Split is connectivity; Separate is ownership

The Split article distinguishes disconnecting a selected region, faces by
edges, and faces/edges by vertices. It is not subdivision into smaller faces.
Selected wires can disconnect; an edge already in a face may merely duplicate
under Split Selection. The three illustrations show different opened boundaries.
In our `bmesh.ops.split_edges` control, the shared quad edge became two sides:
eight vertices/eight edges/two faces, two four-vertex components and two
coincident vertex pairs. It remained one BMesh; no Object was created.

Separate creates mesh Objects by Selection, Material slot, or Loose Parts.
Material and Loose Parts act on the whole mesh regardless of selection. The
operator example depicts Suzanne pieces as separate colored parts. A loose
component is not necessarily a semantic prop; a material group can contain
several disconnected parts, while a single part can use several materials.

Actual `bpy.ops.mesh.separate` was tested in an isolated scene, entering Edit
Mode on one mesh containing three closed size-1.4 cubes, at x=-2/0/2 with
material slots 0/1/0. Only one face was selected before each operation.
LOOSE produced three Objects with three distinct mesh datablocks, each one
closed eight-vertex component. MATERIAL produced two Objects/two mesh datablocks:
the material-0 Object held two disconnected cubes, material-1 held one. Thus
material separation does not implement one Object per prop. Selected-only
separation, shared source users, parenting/constraints, modifiers, rigs, library
data and broad attribute persistence remain unvalidated.

Scene/view-layer/Object overrides alone allowed mode_set but were insufficient
for mesh.select_all.poll in this session. Adding `temp_override(edit_object=obj)`
around Edit Mode mesh operators resolved it. The fixture adopts all new scene
Objects/meshes into cleanup ownership and exits Edit Mode in finally blocks.
This is the tested execution context, not a blanket context recipe for every
operator, editor, window or background configuration.

## Triangulation defines a nonplanar face's surface

Triangulate Faces edits selected faces; the modifier retains source topology.
Both split quads/n-gons to triangles. The modifier offers Beauty, Fixed/Alternate,
Shortest/Longest Diagonal; the source prefers Longest for Cloth simulation.
N-gon methods are Beauty or ear clipping. Minimum Vertices=5 excludes quads.
The source panel also displays Keep Normals; actual property keep_custom_normals
exists, but its normal-data behavior was not tested. Cloth quality, all methods,
n-gon corner cases and modifier ordering are not certified by this batch.

UI/modifier enums use FIXED_ALTERNATE and SHORTEST_DIAGONAL/LONGEST_DIAGONAL.
The tested BMesh alternate enum is **ALTERNATE**, not FIXED_ALTERNATE. Explicit
methods avoid relying on differing defaults: BMesh/UI edit operation default
Beauty, modifier default Shortest Diagonal in this runtime.

A square quad with one corner z=.6 was triangulated using FIXED or ALTERNATE.
Vertex positions and bounds stayed identical; the internal diagonal changed.
A vertical ray at (x=.05,y=.02) hit z=.306 versus .021. Those different surfaces
show why dissolving/retessellating a nonplanar patch is not necessarily shape
preserving. This is numeric evidence only; no triangulation appearance render.
On two flat source quads, modifier min_vertices=4 evaluated to four triangles;
5 retained two quads. Both source meshes stayed at two quads with material
indices preserved in this finite evaluated result.

## Knife is an interactive cut path, not implicit removal

The Knife article was read fully, including toolbar-only settings and modal
controls. Cuts create edge chains after confirmation. Multi-Object Editing can
cut multiple Objects. Occlude Geometry controls which faces are cut; Cut Through
is its inverse. X-Ray changes path display, not which faces are cut. Only
Selected restricts targets. Angle snapping may be in screen space or relative
to geometry; axis constraints distinguish global/local. RMB ends one path and
starts another, while Esc cancels the tool. Measurements, snapping, undo and
multiple-path illustrations were inspected. The known duplicate-vertex issue
can relate to a large viewport clipping range; the source suggests raising Clip
Start. No interactive Knife/viewport-clipping claim was tested through MCP.
Prefer explicit geometric planes for the tested deterministic cuts; this does
not replace arbitrary Knife paths or justify projecting film frames onto geometry.

## Checks and proposed mechanism

- Is the cut side closed where a solid is intended? If no, inspect eligible cut
  boundaries and cap construction; matching volume alone is insufficient.
- Did simplification retain material and geometric discontinuities? If no, use
  explicit delimit/angle policy and compare actual tessellated surfaces.
- Are independent props separate editable Objects? If no, inspect ownership;
  disconnected components or material groups are not the semantic part model.
- Did a nonplanar surface change after cleanup? If yes, inspect diagonal choice
  and sampled/ray-visible geometry rather than only vertex positions or bounds.

Routine payload: `cards/cut_solid_part.md` and mandatory metadata conditions.
Optional details/API/raw geometry/source figures stay separate. Proposed builder
(inference; unimplemented): accept a source solid, local plane, retained side,
eligible cap contours and semantic part IDs; audit closure/degeneracy/materials
and ownership after edits, and compare tessellated shape before simplifying.
No knowledge server, retrieval ranking/provider integration or model-quality
evaluation was implemented. Next broaden mesh subdivision/loop-cut and edge-flow
prerequisites; advanced plane/cap, Knife and simplification cases remain pending.
