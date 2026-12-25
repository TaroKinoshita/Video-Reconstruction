# Arc, controlled Bezier paths and corner fillets

Batch 07D, 2026-12-06 JST. Manual 5.2; Blender runtime 5.2.0 LTS.
Read four complete new articles: Arc, Fillet Curve, Bezier Segment, Quadratic
Bezier. All six supplied rasters inspected, including both fillet examples.
No SVGs supplied by these pages. API/probe/summary/render evidence and exact
source/figure hashes accompany the manifest.

## Arc geometry, angle and sampling

Arc emits a POLY spline. Radius mode takes radius, start angle and sweep angle;
the actual angle inputs were set in radians. Sweep is an angle, despite the source
describing it as the arc's “length.” Radius 1/2 with the same pi/2 sweep gave
approximately 1.570079/3.140158 local path length at resolution 16. These are
polygonal approximations below analytic pi/2 and pi, not a length-unit Sweep input.

Resolution=4 gave four vertices/three open edges; 16 gave 16 vertices/15 edges.
The article calls Resolution number of edges, which differs by one in these open
Arc controls. Quadratic Bezier Resolution=5/17 instead gave 5/17 edges (6/18
vertices), and cubic Bezier Resolution=16 gave 16 edges/17 evaluated vertices.
Do not use one universal points/edges formula for every curve primitive.

Connect Center added a center vertex and two radial closing edges: quarter Arc
16 -> 17 vertices/17 edges, cyclic=true, length about 3.570079. This changes path
topology, not just endpoint display. Invert Arc retained endpoints but followed
the complementary long arc (about 4.693034 polyline length at resolution 16).
It is not the Reverse Curve operation from 07C.

Points mode fits a circle through Start/Middle/End and chooses the route via the
middle direction. Finite output sampling need not contain the supplied Middle.
The tested middle angle .4 radians lay between the low-resolution sample vertices.
Center, Normal and Radius outputs matched a unit XY circle; reversing Start/End
kept the positive-Z plane normal in that fixture. Offset Angle, tilted planes,
degenerate/collinear points, zero/negative radius and arbitrary sweep bounds remain
untested. No inference that every three-point input is valid.

## Cubic positions, offsets and three-dimensional output

Bezier Segment uses Start/End and their two handles. Position mode means handle
coordinates in the node's geometry space; Offset means vectors relative to the
corresponding endpoint. Actual paired controls:

- Start=(0,0,0), End=(1,0,1).
- Position handles: (0,1,0) and (1,1,0).
- Equivalent Offset handles: (0,1,0) and (0,1,-1).

Both produced exactly equal corresponding sample coordinates. Reusing the absolute
End Handle as an Offset left endpoints unchanged but overshot x to about 1.279053,
versus maximum x=1 for the intended shape. Endpoint checks alone miss this failure.
The midpoint was (.5,.75,.125); sampled points lay outside the plane through
Start/midpoint/End by up to .09521484. Despite the article's introductory “2D”
wording, the tested 3D inputs produced a nonplanar curve. This is a bounded
source/runtime wording discrepancy, not an arbitrary transform/handle guarantee.
The two control points remained two controls while evaluating to 17 vertices.

Quadratic Bezier emits a POLY approximation of the quadratic curve. Its Middle
is a shaping control, not a required point on the output. Start=(0,0,0),
Middle=(.5,1,0), End=(1,0,0) gave max sampled y=.48 at five edges and .4982699
at 17 edges; analytic midpoint is (.5,.5,0), not the supplied Middle. Cubic and
quadratic formula checks against their sampled parameters passed float tolerance.
No plant branching or junction continuity was modeled by these standalone segments.

## Fillet centerline radius versus swept section radius

Fillet rounds curve control-point corners with a circular-design section. Its
Radius is the **path bend radius**; Curve to Mesh's circular profile radius is
the **cross-section radius**. Both must be recorded. Numeric single-corner controls
use (-1,0,0),(0,0,0),(0,1,0), radius .25 m. Presentation sweeps use profile .035 m,
16 section vertices, caps, unit scale. These are diagnostic dimensions, not pipe
manufacturing or botanical defaults. The render is a solid-sided capped sweep,
not a hollow pipe with wall thickness.

Poly Fillet Count=1 produced four path vertices/three edges, a single chord across
the rounded region. Count=8 produced 11 vertices/10 edges and a visibly rounder
swept corner. The sampled corner vertices were on the intended radius to numerical
tolerance; the connecting line segments are chords, not smooth analytic arcs.

Bézier mode is an actual Menu socket, not node.mode. Tested values were 'Bézier'
and 'Poly'. Source spline type matters: choosing Bézier mode on a POLY input left
a four-point POLY result, and Set Spline Resolution did not increase its samples.
For a real Bezier input with VECTOR handles forming the same original right angle,
the fillet output had four controls, and evaluation resolutions 2/16 produced
5/19 evaluated vertices. Selecting the mode does not automatically convert any
input into a Bezier spline. This was retained as a separate type control.

The high-resolution Bezier fillet had max radial deviation about .000066711 m
from the .25 m ideal circle in this quarter-turn fixture, versus about 1e-8 for
the Poly fillet's sampled vertices. The source's circular description is a design
intent; finite samples/cubic representation are not a universal exact-circle or
curvature-continuity certificate. No NURBS, nonplanar/closed fillet, per-point
radius/count fields or sharp/reversed/degenerate corner test.

## Limit Radius: overlap control is not a clean-mesh certificate

The close-corner fixture has a .4 m shared interval and two .3 m requested fillets.
With Limit Radius off, path traversal went backwards along the shared vertical
segment, and the swept presentation visibly folded/crossed. With Limit Radius on,
that backward segment disappeared, but the two boundary samples coincided at
(0,.2,0), creating one zero-length path edge. A residual dark seam/artifact remained
in the render. Co-occurrence and the repair control support a practical diagnostic;
they do not independently isolate every internal shading/tessellation cause.

A .18 m radius, Limit Radius off, left clearance: no backward segment, no zero-length
edge, min path edge about .0352861 m; the selected visible seam/fold was absent.
This fifth render was added after the initial four revealed the unresolved seam.
All five are retained final diagnostics, not discarded framing trials. The remedy
for this fixture is a smaller feasible radius plus geometry inspection, not merely
the Limit checkbox. No guarantee that the smaller radius prevents every swept
surface self-intersection or meets a real fitting's bend-radius requirement.

## Verification, preservation and proposed use

Twenty-one final numeric cases. Five final Cycles CPU renders: four threads, 32
fixed samples, seed 0, CPU OIDN, AgX, 480x400. Three comparison sheets inspected
(the repair sheet reuses original PNGs). The first pair changes Poly Count; the
close-corner triple changes radius/limit with a shared camera. Arc/Bezier/quadratic
and Bezier-source fillet controls are numeric-only, not appearance claims.
Sweeps were evaluated/copied to independent Mesh Objects before presentation,
with a rigid z=.06 m offset; no simulated floor contact or post-render paint repair.

The initial POLY-input/Bezier-mode probe was retained before adding genuine Bezier
and radius-two controls; a later zero-edge finding justified the .18 m control.
No renderer failure or excluded render this batch. Original Scene, empty filepath,
three Objects and working space preserved; no research data remained. No original
save/open, downloads, model sessions, commits or pushes.

Proposal (inference; not implemented): a reusable bend recipe should return path
primitive/type, handle coordinate convention, bend radius, separate section radius,
corner clearance, sample budget and centerline zero-edge checks together. Choose
LOD based on projected silhouette error, not material smooth shading. Treat Limit
Radius as one control and inspect the resulting path before generating thick
geometry. No production pipe/trim/branch generator, manufacturing calibration,
performance system or knowledge MCP server is implemented.
