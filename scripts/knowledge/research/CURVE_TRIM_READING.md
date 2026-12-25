# Curve trimming, direction, cyclic seams and interval policy

Batch 07C, 2026-12-06 JST. Offline manual 5.2; live Blender 5.2.0 LTS.
Seven new complete articles: Trim Curve, Reverse Curve, Curve Length, Spline
Length, Endpoint Selection, Is Spline Cyclic, Set Spline Cyclic. All eight supplied
raster figures inspected. No SVGs supplied by these pages. API/probe/summary/
render evidence and exact source hashes accompany the manifest.

## Source distinctions and API checks

Trim uses either normalized spline-length Factor or local Length distances.
Start and End delimit a section of each selected spline. Start > End is documented
as producing one point at Start, not reversing the interval. The source says
Bezier output retains adjusted handles while NURBS becomes POLY; those types were
read, not exercised in this batch. The source also warns that Minimum Twist normals
can change after trimming; original-frame capture is a possible workaround. No
Bezier handle-preservation, NURBS conversion or trim-frame continuity test here.

Reverse swaps spline direction without changing its locus. On a Curve to Mesh
profile the source says it flips mesh normals. These are separate effects from
Trim and from toggling Cyclic. Set Spline Cyclic connects/disconnects the stored
last/first control points; it is not a seam-placement or exact trimming operation.
Is Spline Cyclic reads the built-in spline-domain attribute (the source's wording
“controls” does not make this input node a writer).

Curve Length returns the sum over all splines; Spline Length is a per-spline field,
also providing control-point count. Endpoint Selection acts on control-point indices
and can select several points at each end. Capture/store required selection data
before converting the curve; do not assume the field evaluates identically on a
mesh or cloud. Multi-size selections and Bezier evaluated-point effects remain
source-only; the test uses default one start/one end selection on POLY curves.

Actual Trim mode is node.mode FACTOR/LENGTH. It retains two Start/End pairs with
different identifiers; is_unavailable identifies inactive sockets. Length identifiers
are Start_001/End_001. In this runtime name lookup inputs['End'] correctly selected
the active Length input: duplicate labels did not themselves make name lookup fail.
Explicitly assigning the unavailable Factor pair while Length mode was active
left the actual Length settings unchanged. Resolve mode/availability deliberately
when iterating sockets or constructing links. See trim_api_5_2_0.json.

## Twenty-one selected POLY cases and two profile controls

Coordinates are local, unit Object scale, interpreted as metres in these original
diagnostic fixtures. Primary line length 1.2 m with irregular control spacing;
multi-spline source has 1.2 m and .8 m parallel lines. Cyclic source is a unit
square with 4 m perimeter at z=.1 m. No zero/negative step or arbitrary world
transform, analytic curved arc, animation or general solid certificate follows.

| Actual control | Observation |
|---|---|
| Line Factor .25..75 | x=.3..9 m, two points |
| Line Length .25..75 | x=.25..75 m, two points |
| Factor Start=.8, End=.2 | One point at x=.96 m |
| Explicit inactive Factor sockets in Length mode | Active defaults remained 0..1 m; output x=0,.1,1 m |
| Reverse original line | Same four positions reversed; tangent changed to -X |
| Reverse then Length trim 0..35 | x=1.2 down to .85 m |
| Length trim 0..35 then Reverse | x=.35 down to 0 m |
| Curve Length on two source splines | 2 m total |
| Spline Length on same source | 1.2 m and .8 m, not 2 m each |

Pipeline order is observable behavior. Reverse and Trim do not commute merely
because Reverse preserves shape. Factor is not control-point index fraction.
Distance intervals are along the current directed spline and depend on where
the current start is located.

## A checked straight-line interval policy

For positive desired step d and source spline length L:
1. Compute N=floor(L/d) per spline before trimming; store that integer on the
   CURVE domain under a controlled attribute name.
2. Trim in Length mode from 0 to N*d.
3. Use Curve to Points Count=N+1, reading the stored N, rather than asking Length
   mode to infer the count a second time. This intentionally omits the remainder.

These are tested operations, not a production general-purpose spacing generator.
The named integer capture prevents the tested pipeline from relying on a live
length field's later evaluation context. The uncaptured alternative was not
separately tested, and attribute names need ownership/collision rules in a real tool.

At L=1.2 m, d=.35 m, ordinary Length mode gave four samples at .4 m intervals
(07B confirmed again). Trim to 1.05 m then Count=4 gave x=0,.35,.70,1.05 m,
within 2e-6 m numeric tolerance. Two related lengths 1.19/1.21 m retained those
positions within tolerance. Crossing 1.4 m with lengths 1.399/1.401 changed count
from four to five; existing positions stayed within float tolerance and a new end
sample appeared at 1.4 m. This does not eliminate count jumps or prove animated
identity stability. A short L=.2 m case produced one sample at the start; no
zero-length, negative/zero-step or extreme-coordinate policy was implemented.

For the two-spline fixture, per-spline N gave four and three points, .35 m spacing
on both. Intentionally using the global 2 m Curve Length gave six samples on each
line after trim clamping, at .24 and .16 m intervals. The length source/domain is
part of the recipe, not an interchangeable node label. Curved chord lengths are
not analytic arc intervals; a high-resolution curved/generalized version remains
pending. Do not promise .35 m straight chords around arbitrary bends.

## Cyclic source warning versus actual 5.2.0 behavior

The Trim article explicitly says cyclic splines are unsupported. The actual
unit-square input was cyclic=true, length=4, four points. Factor .25..75 produced
an **open**, cyclic=false result of length 2, at (1,0),(1,1),(0,1). This is a
bounded source/runtime discrepancy. It does not certify every closed curve,
wrapped interval, exact seam or future Blender version.

Opening the source first removes the closing edge and gives length 3. The same
Factor range then produces length 1.5, with positions (.75,0),(1,0),(1,1),(.75,1).
Trim then Open retained the direct trimmed three-point result. Replacing a cyclic
input with an open one is therefore not a neutral workaround: it changes the
length reference and interval meaning. Seam placement is a separate design choice.

Endpoint Selection was true on the first and last control points even on the
cyclic=true source. It is not a physical-boundary detector. If a mechanism needs
open ends, inspect cyclic state too; a topology guard is a proposed production
condition, not an implemented cap/joint-placement system. Capture used a separate
probe_cyclic Boolean name: an initial attempt to reuse built-in cyclic on POINT
domain did not transfer to the inspected Mesh. The corrected probe keeps built-in
state distinct from its diagnostic copy.

## Reversing a profile changes orientation, not position

A separate pair uses a straight z-axis path, Circle radius .08 m/resolution 16,
Curve to Mesh Scale=1 and Fill Caps=true. Reversing only the profile left sorted
mesh vertex positions exactly equal and zero boundary/nonmanifold edges in both
cases. Signed volume changed from +.0235120693 to -.0235120693 cubic local units.
This verifies orientation reversal for the known simple fixture, not an arbitrary
solid-normal or self-intersection certificate. No profile-reversal render was
needed: a two-sided shaded image can conceal winding reversal.

## Presentation, preservation and proposed use

Four final Cycles CPU renders: four threads, 32 fixed samples, seed 0, CPU OIDN,
AgX, 480x400. Two inspected pairs: ordinary vs trimmed-count straight intervals,
direct cyclic trim vs Open-then-Trim. Live GN instances are .04 x .12 x .12 m
diagnostic markers. A separate native POLY guide connects the sampled positions;
it is not extra hidden source geometry or a production pipe/rail. Numeric short,
boundary-count, reverse/profile and multi-spline controls have no render claims.

All temporary research data removed; original Scene, empty filepath, three Objects
and working space preserved. No project save/open, downloaded assets, model sessions,
commits or pushes. The initial diagnostic is retained with its corrected cyclic
capture/inactive-socket instrumentation; no discarded render trials.

Proposal (inference; not implemented): return per-spline/global length choice,
directed start/seam, remainder policy, interval tolerance, stored field domain,
profile winding and cyclic-aware endpoint conditions as mandatory recipe fields.
Keep the source-version discrepancy attached to cyclic trimming claims. A scene
builder should verify these before assigning repeated fittings or alternate-view
detail. No production interval/seam tool or knowledge MCP server is implemented.
