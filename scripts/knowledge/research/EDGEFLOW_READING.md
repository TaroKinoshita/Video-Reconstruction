# Subdivision, loop cuts and support placement — Batch 03F

2026-12-06. Five new entire articles: Loop Cut and Slide, Loop Cut tool, Subdivide
Edge-Ring, Un-Subdivide and Edge Slide. One complete Subdivide revisit, preserving
its earlier 08C review. All 48 unique raster figures inspected; the two Loop Cut
articles share three illustrations, and Subdivide repeats several examples.
No pending SVG/animation coverage is changed. Blender 5.2.0 LTS/Cycles CPU.

Ten local BMesh controls and four evaluated source-layout controls completed;
three final Catmull-Clark appearances and a matched-setting comparison inspected.
No failed probes or excluded render trials. Source layout, not interactive
Loop Cut/Slide execution, was tested. Existing scene/file/data state restored.

## Subdivide is conditional topology, not automatic curvature

Subdivide splits selected edges/faces. On triangles/quads, the selected edge
pattern determines whether it produces strips, quads, triangles or n-gons.
Opposite quad edges link their new vertices; neighboring edges depend on Quad
Corner Type. All four quad edges can form a grid. Subdividing n-gon edges leaves
the face interior unsubdivided. The article's examples compare one/two/three/all
edges, Create N-Gons, corner variants and multiple cuts; all were re-inspected.

Number of Cuts is cuts **per edge**, not a Subdivision Surface level. UI Subdivide
defaults to one cut; actual BMesh `subdivide_edges` defaults cuts=0. On a single
quad, the default BMesh call left four vertices/one face. Explicit cuts=1 with
use_grid_fill=True made nine vertices/four quads; cuts=2 made sixteen/nine.
Two opposite edges with cuts=2 made three quad strips (eight vertices).
Two neighboring edges, one cut, STRAIGHT_CUT made one triangle/one pentagon.
A hexagon with all edges cut once remained one 12-sided face, not a dense
interior grid. Do not equate vertex/edge density with usable face tessellation.

Smoothness displaces subdivisions to approximate curvature; fractal and
Along Normal deliberately perturb new positions, with seed controls. The source
figures show smoothing, random displacement and normal-direction variants.
Those effects and all corner/forced-triangle permutations are documentation/API
scope in this batch, not numeric/rendered claims. Python parameter names differ
from UI labels: cuts, smooth, fractal, along_normal, quad_corner_type,
use_grid_fill and seed. Defaults must be inspected rather than inferred from UI.

## Loop Cut and Edge Slide: topology route and distance policy

Loop Cut inserts loops across a face strip, with a selected crossing edge
perpendicular to cut direction. The tool article says propagation stops at poles,
triangles and n-gons. Both articles describe preview/placement stages. Canceling
the slide stage places the confirmed cut centrally; it is different from aborting
before the cut is confirmed. No modal/cancellation experiment was performed.

Cuts initially distribute across the strip. Smoothness/Falloff alter profile;
Factor controls slide position. Ordinary sliding moves vertices by a percentage
of neighboring edge length; Even keeps a distance to the chosen neighboring side,
and Flipped selects the other side. Factor is still relative in Even mode.
Clamp prevents crossing the neighboring face limits. Mirror Editing depends on
mesh symmetry; Correct UVs affects texture coordinates. Edge Slide describes
the same percentage/distance distinction for existing selected edges. The
relevant preview, multicut, smooth, even/flipped and slide figures were inspected.
None of these state-dependent UI actions, pole traversal, mirror, UV or clamp
behaviors were executed here. A direct support mesh is not a Loop Cut UI test.

`bpy.ops.mesh.loopcut` exposes edge_index/object_index; indices must not be
treated as persistent semantic IDs after editing (recommendation). The
loopcut_slide macro combines MESH_OT_loopcut and TRANSFORM_OT_edge_slide.
Actual Edge Slide options include use_even, flipped, use_clamp and correct_uv.
The BMesh subdivision controls below do not implement arbitrary UI loop routing.

## Edge-ring interpolation and Un-Subdivide limits

The Edge-Ring article's ring can be an open ribbon: edges are perpendicular to
the connected face row, not necessarily a circular boundary. Linear interpolation
adds straight loops; Blend Path/Surface use spline-based placement, with surface
normals relevant to the latter. Smoothness and profile factor/shape change the
result. The four illustrations show their different paths. On a closed cube,
four vertical edges with `subdivide_edgering(interp_mode='LINEAR',cuts=2,smooth=0)`
made sixteen vertices/fourteen quad faces, retaining bounds, volume 8 and closure.
Curved interpolation/profile options remain documentation/API-only.

Defaults differ substantially: BMesh edge-ring cuts=0/interp_mode='LINEAR'/smooth=0;
UI number_cuts=10/interpolation='PATH'/smoothness=1 in this runtime. Set them
explicitly. No assumption is made that the different defaults produce equivalent
geometry. BMesh Un-Subdivide defaults iterations=0, UI iterations=2.

Un-Subdivide attempts to remove prior subdivisions; the manual warns that edits
after subdivision may yield unexpected results. Our 25-vertex/16-quad open grid
produced 16 vertices/13 mixed triangle/quad faces after one iteration, and
14/12 after two. This was not an exact inverse even in this selected planar
control; it is not a guaranteed grid decimator. Raising the vertex at (-.5,-.5)
to z=.3 before the two-iteration operation yielded a flat result, losing that
detail. These are selected runtime outcomes, not promises of a unique output
under all layouts/orderings. Keep source geometry or an explicit reversible
construction when editability/provenance matters (recommendation).

## Matched-density support placement

Four directly constructed closed source meshes used a fixed level-2 Subdivision
Surface modifier. Coarse/Simple started with a size-2 cube (8 vertices/6 faces).
Uniform and Support used the same six 3-by-3 surface grids (56 vertices/54 faces):
uniform coordinate stations -1,-1/3,1/3,1 versus -1,-.9,.9,1 for support placement.
Shared surface vertices were explicitly reused and isolated-shell normals fixed.
No crease, bevel or additional topology was added. These dimensions are
diagnostic and do not encode a universal physical corner radius.

| Source / modifier | Evaluated vertices/faces | Volume | Nearest evaluated vertex to (1,1,1): distance |
|---|---:|---:|---:|
| Coarse / Catmull-Clark 2 | 98 / 96 | 2.451145 | .866025 |
| Uniform / Catmull-Clark 2 | 866 / 864 | 7.152517 | .288675 |
| Near-edge support / Catmull-Clark 2 | 866 / 864 | 7.964344 | .043301 |
| Coarse / Simple 2 | 98 / 96 | about 8 | about 0 |

All source/evaluated layouts were one closed component with no tested degenerate
or winding-discontinuous edges. The nearest-vertex metric is a finite sample,
not a true corner radius, maximum surface error or manufacturing tolerance.
Three inspected Cycles renders show rounded/coarsely shrunk, broadly rounded
uniform and much tighter supported corners under the same camera/light/material.
Smooth face shading was explicitly enabled separately from geometric subdivision.
Simple was numeric-only: increased density did not reproduce Catmull-Clark shape.
Higher density alone does not choose feature placement; edge distribution matters.
The floor placement stayed fixed; shrinkage can change contact clearance. Ground
contact was not validated or corrected as part of these matched-setting views.

This establishes one simple convex-box mechanism. It does not certify arbitrary
edge flow, junctions/poles, pinching, deformation/rigging, nonuniform transforms,
UVs, all-view quality, physical fillet radii or an automatic production retopology
system. Earlier Subdivision Surface reading remains a prerequisite, not a new
full modifier review in this batch.

## Questions, retrieval and proposed mechanism

- Is a required corner/profile still recognizable after subdivision? If no,
  inspect support placement and subdivision type before adding more levels.
- Did the operation actually make the required face grid? If no, inspect cuts,
  edge selection and n-gons rather than counting vertices alone.
- Is a slide intended to keep a percentage or an absolute side distance? If
  wrong, inspect Even/Flipped and the selected side; this batch does not automate it.
- Was edited detail retained after reduction? If no, restore the source rather
  than assuming Un-Subdivide reverses all changes.

Proposed builder (inference; unimplemented): accept semantic features and
reference dimensions, place support loops locally, and select density by
importance/view size only after shape/closure checks. Compare silhouettes and
diagnostic measurements before raising subdivision levels. Preserve separate
editable props and coherent closed unseen surroundings.

Routine payload: cards/support_loop_surface.md plus mandatory metadata conditions.
Optional details/API/summary evidence remain separate. Retrieval/application
design was reviewed alongside this batch in RETRIEVAL_APPLICATION_REVIEW.md;
MODEL_USE_GUIDE is shortened. No search/server/provider/model evaluation was run.
Next broaden normals/sharp edges/creases and edge-flow selection prerequisites;
additional modal/UV/deformation variants await concrete reconstruction needs.
