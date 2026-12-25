# Joining curve data, welding paths and controlling handles

Batch 07E, 2026-12-06 JST. Manual 5.2; actual Blender 5.2.0 LTS.
Eight entire new articles: Join Geometry, Merge by Distance, Mesh to Curve,
Set Spline Type, Set Handle Type/Positions, Curve Handle Positions, Handle Type
Selection. Ten supplied figures inspected. The previously fully reviewed Curve
Structure article was consulted only for Handle Types and its one figure; that
partial revisit adds no full-reading count. Eleven unique figures reviewed here.
Source hashes/API/raw/compact/render evidence accompany the manifest.

## Combining geometry does not define endpoint connectivity

Join Geometry combines components, materials and attributes. It does not imply
that coincident vertices/control endpoints are welded. Mixed component types may
coexist; the source says more than one volume component is unsupported. Attribute
type/domain propagation and vertex-group rules are documented, but only selected
mesh/curve attributes and two mesh materials were tested. No volumes, vertex-group
round-trip or comprehensive attribute-conflict policy here.

The original path fixture has two POLY splines from separate Objects, touching at
(0,0,.1): A starts at (-1,0,.1), B ends at (1,.5,.1). Source Objects/data remain
separate while the temporary node graph constructs combined geometry. Identical
endpoint coordinates alone did not make a single connected chain.

| Actual path pipeline | Final evaluated path result |
|---|---|
| Join Geometry on two curves | Four vertices, two edges, two splines/components |
| Join then Merge by Distance directly on curves | Same four vertices/two components in this fixture |
| Join -> Curve to Mesh without profile -> Mesh to Curve | Two splines; conversion alone did not weld |
| Same mesh bridge with Merge All, distance .001 m | Three vertices, two edges, one spline/component |
| Merge Connected instead of All | Separate components stayed separate |
| Only A eligible in Selection | B could not merge into A; two splines remained |
| .0005 m endpoint gap, Merge All .001 m | One spline; joint moved to the midpoint x about .00025 m |
| .01 m gap with same tolerance | Two splines remained |
| Third edge creates a degree-three branch | Welded mesh: four vertices, three edges, one component; Mesh to Curve: three splines, six vertices/three components |

Merge by Distance is documented for meshes/cloud points, not a generic curve-end
weld. Its Selection is merge eligibility: unselected points are not participants,
not anchors accepting selected points. The source phrase “parts ... deleted”
does not mean all true points are simply deleted; the one-side control retained
all four vertices. Use a scale-aware tolerance and intentional eligible endpoints;
this simple All test is not a production rule to weld unrelated nearby props.

The mesh bridge is a **representation conversion**. Mesh to Curve EDGES creates
POLY chains, splitting intersections; loose vertices are ignored. Faces mode makes
a cyclic curve per face (read only). A welded branching mesh cannot become a single
branching spline through this operation. Preserve original editable Bezier controls
if using evaluated mesh samples as an intermediate. The test itself uses POLY
segments, not a verified curved Bezier/NURBS reconstruction or smooth branch union.

## Attribute/material and input-order observations

Join promoted probe_weight from Boolean on A and Vector on B to FLOAT_VECTOR;
the two mesh faces retained their distinct material assignments. At the welded
curve endpoint, (1,1,1) and (.2,.4,.6) became about (.6,.7,.8). Welding can change
values along with positions; no categorical-ID, weight-normalization or arbitrary
attribute policy is inferred from this average. Missing attributes on the third
branch were another reason not to assume uniform original values.

When muted, Join passes one multi-input branch. In the actual construction A was
linked first, B second; the muted node emitted B. Swapping the two NodeLink sort
IDs with swap_multi_input_sort_id changed it to A. “First input” is therefore not
a safe synonym for “first Python links.new call.” The graph records sort IDs and
the material/attribute outputs identify which branch actually passed. No UI link
reordering or broader node-editor ordering guarantee was tested.

## Handle types, position conventions and exact control readback

The source distinguishes Auto (computed), Vector (toward adjacent points), Aligned
(shared line) and Free (independent). Moving Auto is documented to change it to
Aligned; Vector becomes Free. UI handle colors can change when selected; color
alone is not a reliable data-type check. The original source has three AUTO
Bezier controls (-1,0,.1),(0,.7,.1),(1,0,.1), resolution 12.

Set Handle Type/Handle Type Selection use handle_type AUTO/VECTOR/FREE/ALIGN and
mode as a **set of flags**, e.g. {'LEFT','RIGHT'}, allowing either/both sides.
Set Handle Positions instead uses a single LEFT/RIGHT enum and cannot update both
handles simultaneously in one node. Handle Type Selection with both sides checks
either side: the mixed Free-left/Vector-right control returned true for each type
when tested with the both-side selection. Set Spline Type BEZIER conversion from
POLY is documented as giving Vector handles; NURBS-to-Bezier needs six points and
can truncate nonmultiples of three. Those conversion-specific restrictions were
read, not exhaustively tested.

For readback, handles and type flags were stored on the Bezier control-point domain
first, then a separate diagnostic branch converted to POLY. That exposed exactly
three controls instead of interpreting interpolated sampled flags as control data.
The original geometry branch remained Bezier. Main-branch Auto evaluated to 25
vertices; Vector to three. Poly conversion in the diagnostic is not presented as
a way to retain procedural Bezier editing in a production output.

At the center control, left/right Auto handles initially were approximately
(-.476558,.7,.1)/(+.476558,.7,.1).

| Selected left-handle edit | Actual result |
|---|---|
| Auto, offset +.3 m in Y | Both sides became ALIGN; opposite right handle moved too |
| Vector, same offset | Left became FREE; right remained VECTOR and unchanged |
| Free, same offset | Both stayed FREE; right position unchanged |
| Position explicitly linked to (.2,.9,.1), Offset from original relative Left | New left=(-.276558,.9,.1), consistent with inputs evaluated from the old geometry |
| Same Position assigned only as unlinked default_value | Hidden Position default did not become the intended constant; result used old absolute handle plus relative offset |

The Position socket has hide_value=true. In this tested configuration, changing
its default_value alone was not equivalent to linking a constant vector field.
The explicit control used Combine XYZ -> Position. Keep actual links with recipes;
socket defaults cannot always replace implicit field behavior. Position/Offset
are evaluated together, not as sequential updates inside the same node.

Curve Handle Positions Relative=false returns geometry-local absolute positions;
Relative=true subtracts the corresponding control point. The source's “global
position” wording for the setter means not control-relative, not a reason to feed
scene-world coordinates blindly. Translating the owning Object by (3,-2,.5) left
the tested local handle edit unchanged and shifted world positions accordingly.
Only translation was tested; general scale/rotation/stack interactions remain pending.

## Rendering, preservation and proposed use

Twenty-one final numeric cases, including link-order and hidden-default controls.
Four final Cycles CPU renders: four threads, 32 fixed samples, seed 0, CPU OIDN,
AgX, 480x400. Two inspected pairs: coincident separate splines vs the welded mesh
bridge, and Vector vs Auto handles. Both use a .04 m/16-vertex circular profile
with caps; evaluated meshes copied to independent presentation Objects. The
separate-spline case showed an internal join seam; the connected control did not
show that selected seam. This is not a seamless-manufactured-junction, hollow-wall
or arbitrary surface-validity certificate. Offset/flag/order/material controls
are numeric-only; Auto smoothing is not a clearance-preserving algorithm.

One setup attempt accessed Curve-only splines when labeling a Mesh control and
failed; the type guard was corrected before renders. Initial numeric observations
motivated explicit default/link and order controls. Every recorded render parameter
matches the final probe; all four renders are final. Original Scene, empty filepath,
three Objects and working space preserved; no research data remained. No original
save/open, downloads, external model sessions, commits or pushes.

Proposal (inference; not implemented): return separate decisions for combining
geometry, endpoint welding, branch topology, source representation, attribute
reconciliation and handle side/type/field links. Join parts only within an intended
physical prop; preserve separate editable props required by this project. A branch
junction needs its own modeling policy. No production path-joining/branch system,
attribute schema or knowledge MCP server is implemented.
