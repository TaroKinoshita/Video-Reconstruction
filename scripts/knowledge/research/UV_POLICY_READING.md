# UV maps, seams and attribute propagation — Batch 04E

2026-12-06. Seven new complete articles: Seams; Unwrapping Introduction;
Layout Workflow; Using UV Maps; UV Operators; UV Project; UV Warp. All
18 supplied static figures inspected. UV Operators was read in two complete
successive text ranges; the separate 2,147-line UV Editing article was not read
and is not counted. Blender 5.2.0 LTS/Cycles CPU; English artifacts.

Twelve local data/edit/modifier controls plus one actual Conformal Unwrap case;
three inspected Image Texture checker renders and comparison. Two passes of
the twelve controls were run: the second adds a POINT float field and corrects
an initially assumed controller/UV sign. The initial result is retained. No
failed calls or excluded render trials. Original scene/file/data restored.

## Source reading and legacy wording

The Seams article describes cuts guiding Unwrap, with a trade-off between
distortion and seam count, hidden placement, selected linked regions, symmetry,
disconnected pieces and seams derived from islands. The cylinder/Suzanne figures
show those cuts. A seam is data guiding a later operation, not a physical mesh
cut or an immediate UV re-layout. Multiple purpose-specific maps can coexist.

The Introduction recommends unwrapping after major topology work and checking
again after added/subdivided faces. It includes legacy face-image/UI wording
and says a face receives four UVs. Do not copy that literally into current code:
our triangle/pentagon pair had corner counts 3/5 and eight UV entries total.
Shared geometric vertices can have different UV coordinates in different face
corners. Current UV layer storage was inspected as CORNER/FLOAT2; current code
uses mesh.uv_layers[name].uv[i].vector rather than per-vertex UV assignment.

The text also broadly describes meshes as initially lacking UVs. The tested
Mesh.from_pydata triangle and default BMesh cube indeed started with no layer,
but RNA primitive_cube_add.calc_uvs defaults True. Moreover, uv_layers.new with
its default initialization generated triangle UVs (0,0),(1,0),(1,1) in our
instance check. Creation path matters; inspect actual layers rather than using
a blanket default assumption. The collapsed render uses deliberately zero UVs,
not a claim that every newly added layer is all zeros.

Using UV Maps stresses material/texture setup and distortion test images. Some
terms and its legacy-texture link predate the current shader-node workflow.
Our actual graph explicitly links named UV Map -> Image Texture -> Emission ->
Material Output. Assigning an image in a UV editor is not our rendering setup.
The original generated checker is not a film frame or downloaded asset.

## Layout and operator choices: scope read, not all executed

Layout Workflow explains splitting difficult parts across suitable projections,
selection/Sync visibility, packing or manually moving islands, stitching,
Minimize Stretch, detail allocation, multiple maps and transfer. Its four head/
ear/neck figures show why one unwrap need not fit every region. Same-topology
UV copy and different-topology mesh-data transfer are different dependencies;
neither transfer path nor general stitching/packing was tested in this batch.

UV Operators covers Angle Based/Conformal/Minimum Stretch, virtual Fill Holes,
subdivision positions, original bounds, aspect handling, SLIM iteration/flip/
weights and margin modes. Correct Aspect depends on an associated Image Texture
node selected for the material. Fraction margins have a texture-bound meaning;
Scaled/Add are not directly pixel units. Those detailed guarantees were read,
not experimentally certified. Our actual unwrap explicitly disables aspect
correction, chooses Conformal and uses Fraction margin .02 on a simple cube.

Smart UV Project uses angle groups and exposes area weighting, margins, rotation,
aspect and bounds. Lightmap Pack separates faces and prioritizes atlas usage,
which need not suit a continuity-sensitive texture. Follow Active Quads extends
the active quad's existing UV shape, so a distorted seed can spread distortion;
non-quads are ignored and results can leave bounds. Cube Projection can overlap
faces, whereas Cylinder/Sphere have axis/view/pole/seam/aspect/bounds policies.
The Cylinder Radius description concerns half-height, not physical radial size.
Pinch/Fan and spherical examples were inspected. Project from View depends on
view/camera and receding surfaces stretch; Bounds changes scaling, and Reset
makes every selected face fill the UV square. These projection operators were
read/schema-checked where recorded, not run as general automated unwrap tools.

UV Project emits along controller -Z, supports up to ten projectors, chooses
per-face projection and uses camera perspective/orthographic settings where
applicable. The manual warns about low-poly perspective interpolation artifacts
and behind-camera vertices; subdivision only mitigates selected cases. Its logo/
panel figures were inspected, but the archival .blend link was not downloaded.
No UV Project modifier, film-image projection or reconstruction substitute was
implemented. UV Warp is the modifier tested below; it changes existing UVs.

## Corner discontinuities and seams

Two adjacent quads share six geometric vertices/eight corners. Giving each quad
its own 0..1 chart produced two UV versions at each shared-edge vertex, without
disconnecting the mesh. Marking all edges as seams afterward did not change
any UV value. A seam flag alone therefore does not prove a good island layout.
UV overlap can be intentional for repeating identical textures; it is not the
same policy as unique baking/painting space (recommendation; no overlap detector).

The actual unwrap used a closed size-2 BMesh cube, twelve marked seams, a zeroed
TargetUV map and a constant PreserveUV sentinel. TargetUV was editor-active,
PreserveUV render-active. In an isolated scene with explicit edit_object context,
bpy.ops.uv.unwrap(method='CONFORMAL',fill_holes=False,correct_aspect=False,
use_subsurf_data=False,use_original_bounds=False,margin_method='FRACTION',margin=.02)
finished. All six face UV areas became positive (about .08604445 each), TargetUV
changed and PreserveUV remained identical. Geometry stayed closed with eight
vertices/six faces. This does not certify arbitrary island non-overlap, optimal
packing, distortion, aspect correction, SLIM or view-dependent operator contexts.

## Editing propagation: inspect the actual field/domain

A planar affine field was assigned as UV ((x+1)/2,y+.5) and as a separate POINT
float ProbeLinear=(x+1)/2. Subdivide with one cut/grid fill retained both fields
with zero measured affine residual. Inset .1 with Boundary/Even also retained
both fields with zero residual for use_interpolate=True **and False** in this
control. Thus we did not reproduce a difference from that flag here; do not
claim False necessarily destroys UVs, or that either setting preserves every
attribute or semantic ID. The source's interpolation guidance needs field- and
topology-specific validation. Nonlinear/discontinuous fields, arbitrary edits,
UV transfer, categorical IDs, pins and other data layers remain pending.

## Explicit map binding and checker shape

The same 2-by-1 open XY panel held SquareUV (U/V0..1) and MetricUV (U0..2,V0..1),
with SquareUV both editor-active and render-active. A ShaderNodeUVMap naming
MetricUV still drove that map explicitly. Its map was not selected merely from
the active editor layer. We generated a 128x128 eight-by-eight checker image,
set Non-Color, Closest interpolation and REPEAT, and linked it through an
emission material. No external files or film pixels were used.
Non-Color is a diagnostic checker choice here, not a recommendation for ordinary
base-color images; production image color/data roles require their own settings.

| Render | Observed pattern | Median cell size in display pixels |
|---|---|---:|
| Zero SquareUV, although another valid map exists | One uniform sampled color | No checker transitions |
| SquareUV0..1 | Horizontally stretched cells | 50 by 25, ratio2 |
| Explicit MetricUV | Repeated square cells | 25 by 25, ratio1 |

The top orthographic camera makes this a controlled coordinate/shape comparison.
It is not a global UV distortion metric or color/radiometry test. U>1 is valid
here because the image repeats; it is not a unique atlas/bake layout. Do not
rescale every island into 0..1 independently when world-pattern size matters.
This diagnostic surface has no thickness: it is not a completed closed prop.

## UV Warp: direct offset versus controller transform

The source describes UV Warp's named map/default rendering layer, center, axes,
from/to objects/bones, vertex-group inversion and offset/scale/rotation controls.
Identity controllers leave UVs unchanged; a unit controller displacement changes
UVs by a full space in its description. Our explicit named-map tests used axes
X/Y, center(.5,.5), scale(1,1), rotation0. Direct offset(.25,0) gave U+.25;
identical From/To gave no change; To translated +1 on X relative to From gave
**U-1**. The first-pass assumption of U+1 was wrong, giving residual2; the
retained initial evidence and corrected second pass expose that assumption.
The source does not explicitly promise a positive coordinate sign; this is a
tested sign/convention, not a claimed contradiction in the manual.

Source UVs and vertex geometry stayed unchanged while evaluated UVs changed.
No Warp render, rotated/scaled/controller-parent/bone/group/inversion or modifier
stack-order guarantee was tested. Do not interchange a direct coordinate offset
with a controller transform or infer metric scene length from UV units.

## Checks, retrieval conditions and proposed mechanism

- Does the material sample the intended named map? If no, inspect shader binding,
  editor-active versus render-active layers and modifier uv_layer targets.
- Are checker cells shaped and sized appropriately? If no, inspect UV-to-surface
  scale, image aspect and repeat/atlas policy before increasing texture resolution.
- Did seams actually guide a layout operation? If no, unwrap deliberately;
  marking or counting seams does not change existing coordinates by itself.
- Did an edit retain the necessary field/domain and other UV maps? If no, inspect
  actual corner data and operation flags; do not infer success from layer presence.

The concise card and retrieval metadata retain map identity, CORNER domain,
binding/active-layer distinction, coordinate units, texture addressing policy,
interpolation scope and actual postchecks. The same field name or existing map
is not enough to establish applicability. Raw arrays remain optional evidence;
compact bounds/errors and image checks are normal context. This extends the
earlier application-condition design without adding a server or schema.

Proposed builder (inference; unimplemented): accept surface axes/reference scale,
chart/atlas/repeat policy, explicit layer/material bindings and attributes to
preserve; generate/check corner UVs, then recheck targeted fields after topology
or modifier changes. Keep editable props/closed geometry separate from mapping.
No all-purpose unwrap/transfer service or model-quality comparison was run.
Next: packing/UV editing and topology-correspondence transfer prerequisites;
their large source pages will be read in bounded, explicitly tracked sections.
