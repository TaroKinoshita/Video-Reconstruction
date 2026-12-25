# Curve sweeps: diameter, taper, caps and explicit node fields

Batch 07A, 2026-12-06 JST. Offline manual 5.2; runtime 5.2.0 LTS.
Entire Geometry and Shape articles reread (03B reviews retained in the ledger).
Three new articles read: Curve to Mesh, Set Curve Radius, Curve Circle.
All 27 figure occurrences / 24 unique supplied rasters inspected on four sheets.
Sources, API schemas, probes and source/figure hashes accompany the render manifest.

## Geometry and shape: documented scope

Curve geometry separates Offset, Extrude (a ribbon), and Bevel (section geometry).
Point tilt rotates the normal frame; point radius scales applicable geometry.
Round, Object and Profile are different bevel modes: Object supplies the full
section in its local XY plane, while Profile supplies a quarter repeated/mirrored.
Profile sample distribution, clipping and generated presets are separate controls;
Support Loops/Steps presets need reapplying after changing resolution. Modifiers
on a bevel Object are documented as ignored; a GN-based evaluated-profile workflow
is proposed by the source but was not implemented end-to-end in this batch.

The source calls Depth the section size; actual Curve RNA calls `bevel_depth`
the radius excluding Extrude. At unit Object scale and point radius=1, the .08 m
test generated max radial distance approximately .08 m, not .04 m. Mesh width
can undershoot a nominal diameter on one axis because sampled section vertices
do not necessarily land on all cardinal extrema. Do not recover design radius
solely from one bounding-box width of a low-resolution section.

`resolution_u` samples along a spline; `bevel_resolution` controls section
sampling; these are independent quality budgets. Render resolution zero uses
preview resolution (documented/RNA); a separate render/viewport-resolution
comparison was not performed. Keep 2D local-XY constraints separate from 3D twist
methods (Minimum, Tangent, Z-Up). Shape Fill controls, cap controls, 2D triangulation
solver/rule, and Curve Modifier deformation/stretch/clamp are different mechanisms.
Sweep Line excludes self-intersecting outlines; Delaunay is documented as slower
but more robust; Even-Odd and Non-Zero use different interior rules. Those fill/
twist/deformation combinations are text-only in this batch, not tested certificates.

## Actual legacy Curve measurements

One straight two-point POLY path spans z=0..1.2 m. Default fixture bevel .08 m,
resolution 3, FULL, MINIMUM, no extrusion and unit scale. These are diagnostic
values, not production pipe/stem dimensions. A separate three-point AUTO Bezier
path checks path resolution. Twenty cases and four taper-direction controls were
measured; endpoint-ring metrics are meaningful only on the straight z-axis cases.

| Check | Observation |
|---|---|
| Bevel resolution 3, open | 20 vertices / 10 side faces; 20 boundary edges |
| Fill Caps on | Visually sealed top; 40 vertices / 26 faces; 40 unwelded boundary edges |
| Welded evaluated-copy control, 1e-6 m threshold | 20 vertices / 26 faces; zero boundary/nonmanifold edges |
| Point radius .5 | Max section radius about .04 m |
| Object scale (2,1,1) | World x width .32 m, y width about .15217 m: elliptical section |
| Bevel resolution 0 | Four-sided section; 16 capped vertices versus 40 at resolution 3 |
| Bezier path resolution 3 vs 12 | 90 vs 270 capped vertices, section settings unchanged |
| Rectangle profile .16 by .08 m in XY | Matched .16/.08 section widths |
| All point tilts pi/2 | Section x/y widths swapped |
| GN mesh-output profile translation +.2 m in x | Profile evaluated bounds moved, but swept path exactly matched unmodified profile |

The visually sealed legacy cap uses duplicated, coincident rim vertices in this
conversion path. Fill Caps is not a topological welding certificate. The diagnostic
weld was performed on a BMesh copy only and not used for renders; it does not
justify blindly welding nearby independent production parts. No self-intersection,
wall thickness, fluid readiness or arbitrary watertight-solid certificate follows.
These are tube surfaces/solid rods when capped, not modeled hollow-wall pipes.

## Taper graph and a source/runtime discrepancy

Taper is a scale graph, not necessarily a monotonic reduction. The source defines
X as longitudinal position and Y as scale, Z ignored, with OVERRIDE/MULTIPLY/ADD
combination with point radius. Map Taper relates the graph to partial bevel spans;
factor start/end mapping can use Resolution, Segments or Spline. Partial spans/
Map Taper and zero/negative taper behavior remain untested.

The source specifically says first taper control point should have highest X.
In both the tested two-point POLY and AUTO Bezier graphs, descending point order
produced constant .08 m radius; ascending X produced the intended .02 -> .08 m
end radii. The initial descending graph was retained, then a four-control matrix
isolated spline type and direction with the same coordinate set. This is a
bounded source/runtime mismatch; do not silently repeat that instruction or infer
a universal orientation rule from two graphs. Measure the endpoint response.

Final active taper controls use ascending AUTO Bezier points (-1,.25),(1,1) in XY,
path point radii .5 and .08 m depth. OVERRIDE: .02 -> .08 m; MULTIPLY:
.01 -> .04 m; ADD: .06 -> .12 m. OVERRIDE/MULTIPLY renders visibly show the
different size; ADD is numeric-only. A production stem might reverse endpoint
scale deliberately, but no botanical branching or physical stem calibration here.

## Geometry Nodes: radius is not an implicit Scale link

Curve to Mesh ignores non-curve components; without a profile, it emits edges,
not a visible tube. A cyclic profile plus Fill Caps makes n-gon ends connected
to side edges. Attributes transfer; Bezier Free/Vector profile handles can mark
sharp edges. These attribute/sharp-tag paths were not tested.

The current node has a separate Scale input, default 1. Circle supplies a POLY
profile: resolution is edge count; its Points mode uses three points with direction
from their order, and collinear points yield no geometry (documented, not tested).
Finite sampling need not pass through all defining points.

| Actual node case, Circle radius .08 m / resolution 16 | Output max radius |
|---|---:|
| Default path radius 1, Scale 1 | about .08 m |
| Path point radius .5, Scale 1 | about .08 m |
| Set Curve Radius .5, Scale 1 | about .08 m |
| Path point radius .5, Scale 2 | about .16 m |
| Radius node -> Scale, path radius .5 | about .04 m |

The Set Curve Radius article describes radius as used by operations like Curve
to Mesh. In this tested 5.2 node configuration, storing the attribute alone did
not change the section: explicitly connect Radius (or the intended scale field)
to Scale. Do not multiply by another assumed implicit radius factor. This is a
source/runtime interpretation boundary, not a claim that radius attributes are
ignored by every curve operation. Selection/interpolation/nonconstant fields and
selection masks were read but not separately tested.

Circle plus caps produced 32 vertices/18 faces and zero boundary/nonmanifold edges.
No profile produced two vertices/one loose edge (boundary-edge count alone is
misleading); an open three-point profile plus caps produced six boundary edges.
These probes do not certify every cyclic path/profile, branching intersection,
normal orientation, material/UV transfer or solid topology.

## Rendering, ownership and proposed mechanism

Six final Cycles CPU renders: four threads, 32 fixed samples, seed 0, CPU OIDN,
AgX, 480x400. Three inspected pairs: open/capped, taper override/multiply, constant
Scale/explicit Radius field. Evaluated meshes were copied into independent local
Objects before rendering; original Curve controls stayed separate in temporary
scenes. No display subdivision or welding. The copper-like material/light are
presentation controls, not evidence of physical copper calibration or production
LOD performance. The source Curve is more useful for path editing; a mesh snapshot
does not retain procedural controls. Path-resolution/trim controls are numeric-only.

All temporary Objects/Curves/Meshes/materials/lights/cameras/worlds/scenes/node
groups were removed; original Scene/file/three Objects/working space preserved.
One setup attempt used unsupported DISPLACE on a Curve and was corrected to a
GN mesh-output profile translation; that error and the initial taper diagnostic
are retained separately, with zero initial render trials. No downloads/model calls.

Proposal (inference; not implemented): store intended radius/section, curve-frame
orientation, path and section sample budgets, cap/weld requirements, and explicit
GN field links in a reusable sweep recipe. Validate output dimensions and topology
before visual LOD selection; do not infer correct geometry from a smooth-looking
material. No production sweep generator or knowledge MCP server is implemented.
