# Curve sampling, field evaluation and instance frames

Batch 07B, 2026-12-06 JST. Manual 5.2; actual Blender 5.2.0 LTS.
Read eight complete articles: Resample Curve, Curve to Points, Curve Tangent,
Set Curve Normal, Set Curve Tilt, Set Spline Resolution, Normal, Spline Parameter.
All nine supplied rasters inspected, including the parameter-to-Scale example.
No SVGs supplied by these pages. Hashes/API/probe/render evidence accompany the
manifest. Eight new readings, no previously counted article revisits.

## Sampling is distinct from source-curve evaluation

Resample Curve creates POLY splines. Count/Length produce evenly spaced samples
along the evaluated path; Evaluated uses existing evaluated samples and leaves
POLY geometry unchanged. Selection and per-spline fields can control which curves
are resampled/how densely. Curve to Points produces a point cloud, not a resampled
Curve. Its Count/Length/Evaluated choices are a separate operation. Both nodes'
Length controls are approximate spacing targets with integer sample counts, not
an exact physical interval contract. The source recommends Trim Curve for exact
length multiples or avoiding count jumps; that operation was not exercised here.

Set Spline Resolution changes evaluation of NURBS/Bezier/Catmull Rom; vector-handle
Bezier segments are an exception. More source resolution improves the approximation
used for sampling; requesting more samples does not reconstruct missing curvature
from an already coarse approximation. No timing benchmark was run; the source's
Evaluated-faster statement is a documented expectation, not a measured result.

Actual fixtures: one irregular four-point POLY line from x=0..1.2 m at z=.1 m;
one open four-point AUTO Bezier curve in 3D, explicit evaluation resolution 2/32.
Fourteen numeric cases. All point ordering is from the evaluated mesh; prototype
instances were matched by position rather than assuming depsgraph instance order.

| Actual sampling control | Result |
|---|---|
| POLY Evaluated | Four points, successive distances .1/.9/.2 m |
| Same line Count=7 | Seven points, approximately .2 m intervals |
| Same line Length=.35 m | Four points, approximately .4 m intervals, not .35 m |
| Bezier Evaluated, resolution 2/32 | Seven/97 points; neither is uniformly spaced by arc length |
| Bezier Count=13, resolution 2/32 | Same count, max corresponding position difference .0314676 m |
| Resample Count=13 then Curve to Points Evaluated, resolution 32 | Same positions as direct Curve to Points Count=13 in this fixture |

Uniform *arc* sampling does not mean equal straight chords around a bend. Chord
lengths were recorded as diagnostics, not used to certify exact arc distances.
The high-resolution Count case's chords ranged about .185041..186210 m. The .0315 m
comparison is sensitivity to this source-resolution choice, not a certified error
against analytic Bezier arc length. The equal-position resampling control does not
imply identical tangents/normals: POLY conversion changes representation.

## Field context: control data versus evaluated frame

Curve Tangent, Normal and Spline Parameter are fields, evaluated on the consuming
domain. The source warns that Bezier/NURBS control points differ from the visible
evaluated points. On curves, Normal depends on the curve's normal/twist method;
it is not necessarily a surface normal, fixed world up, or mesh vertex normal.
For meshes, the Normal article distinguishes face, vertex, edge and corner domains,
isolated vertex fallback and True Normal; those mesh behaviors were read only.

Actual captured-control diagnostic: store Curve Tangent on four Bezier control
points, then evaluate/interpolate that attribute to the 97-point result. This
stored vector differs from Curve to Points' Tangent by up to .346413 in Euclidean
vector distance; its minimum norm is about .918896 while the direct tangents are
unit length within tested tolerance. Simply reusing stored/interpolated control
vectors is not equivalent to computing the current evaluated tangent. Resample
before evaluating the intended point-domain field if that representation is needed;
do not assume any attribute store is a neutral change of context.

Spline Parameter Factor is length-based, not index/(point count-1). On the uneven
line, captured factors were 0, .0833333, .8333333, 1, corresponding to cumulative
distance. The source describes per-spline Index versus global Index, spline-domain
length portions, and arbitrary Factor at zero total length. Multiple splines and
zero-length cases remain untested. The example image explicitly connects Factor
to Curve to Mesh Scale, consistent with 07A's explicit-field requirement.

## Rotation, normal method and tilt

Curve to Points outputs sampled Tangent, Normal and Rotation. The source calls
the last a convenient Euler rotation; actual 5.2 socket type is ROTATION, and it
connected directly to Instance on Points. Measured prototype matrices show:
local **Z -> Tangent**, local **X -> Normal**, with the remaining axis completing
the frame. Connected controls had minimum dot products above .9999998. Without
the Rotation connection, positions/counts were unchanged but minimum Z/T dot
fell to about .330405: point distribution alone does not orient the prototype.
Prototype modelling axes therefore belong in a reusable recipe.

The Curve to Points article's Evaluated-mode Tangent sentence says “direct evaluated
normal.” In the straight +X POLY control, Tangent was (1,0,0) and Normal (0,-1,0),
so these were distinct and Tangent followed the path. Do not copy that sentence
as an assertion that the Tangent socket switches to normals in Evaluated mode.
No comprehensive normal/tangent implementation audit is claimed.

Set Curve Normal selects evaluation method via normal_mode; it does not eagerly
write a solved frame for every evaluated sample. Minimum Twist reduces roll across
the curve. Z Up derives normals perpendicular to the geometry's Z axis and tangent;
world-transform interaction was not tested. The source documents a vertical
fallback to X; exact vertical/singular cases remain
untested here. Free stores custom_normal, with a documented requirement to set it
after rotation transformations because custom normals are not rotation invariant.
The one Free test uses a planar XZ path and constant +Y normals; it is not a
rotation-stack, invalid-normal or general custom-frame validation.

Set Curve Tilt is an angle about the tangent, applied at control points when
normals are evaluated. The pi/2 control left sampled positions and tangent vectors
unchanged and rotated the normal frame by approximately a quarter turn. Maximum
absolute dot of before/after normals was .0001495 (interpolation/finite evaluation);
do not claim exact analytic orthogonality at every sampled point. Z Up likewise
had maximum |T dot N| about .000112742; the other controls were near numerical zero.
Prototype axes still matched their respective output frame within tested tolerance.
Minimum Twist vs Z Up changed roll without changing sample positions. None is a
universal no-flip guarantee on closed curves, cusps, inflections or animated paths.

## API details checked in the actual runtime

Resample Curve and Set Curve Normal use dynamic **Menu sockets**, not a node.mode
enum. Accepted tested strings are 'Count'/'Length'/'Evaluated' and
'Minimum Twist'/'Z Up'/'Free'. Uppercase guessed strings were rejected and retained
in API evidence. Curve to Points instead uses `node.mode` with COUNT/LENGTH/EVALUATED.
Its optional Count/Length sockets change with mode: select mode first, then inspect
current sockets. One initial unconditional Count lookup failed in Evaluated mode;
the corrected final code checks availability. Set Spline Resolution's Curve input
is named Curve but its identifier is Geometry; labels and identifiers differ.
No generic rule that every enum/socket takes the same identifier spelling follows.

## Rendering, ownership and proposed mechanism

Four final Cycles CPU renders: four threads, 32 fixed samples, seed 0, CPU OIDN,
AgX, 480x400. Live GN instances on the same path compare Minimum Twist, Z Up,
pi/2 tilt and unconnected Rotation. Three paired sheets inspected. A separate
native guide uses the same Bezier controls and resolution 32. The rectangular
.22 x .035 x .075 m prototype is an orientation marker, not a finished leaf,
botanical calibration or collision-safe fitting. Numeric spacing/capture/Free
controls have no render claims. No performance/render-engine comparison.

Original Scene, empty filepath, three Objects and working space preserved; no
research Objects/Curves/Meshes/materials/lights/cameras/worlds/groups/scenes remained.
No project save/open, downloaded assets, model sessions, commits or pushes.

Proposal (inference; not implemented): each curve-distribution recipe should return
source evaluation resolution, sample mode/count/approximate length, field capture
domain, prototype local axis/origin and desired normal method/tilt together. Audit
sample locations and frame axes before LOD decisions; exact intervals need a
separate trimming policy. No production distribution/branch/leaf system, retrieval
ranking or knowledge MCP server is implemented.
