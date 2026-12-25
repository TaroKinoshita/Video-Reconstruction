# Closed cushion shells: pressure, target volume and internal springs

Batch 08C, 2026-12-06 JST. Three new whole-text/figure articles plus a whole-text
Cloth Physical Properties revisit. All 39 image occurrences inspected (34 unique
rasters), no SVGs. Revisit adds no article count; earlier ledger record retained.

## Reading and geometry prerequisites

Sources: `modeling/meshes/editing/edge/subdivide.html`,
`modeling/meshes/editing/face/grid_fill.html`,
`modeling/meshes/editing/face/fill.html`, and
`physics/cloth/settings/physical_properties.html`.

Subdivide adds topology according to selected edges and face type. Cuts count is
cuts per edge, not Subsurf levels: one cut gives two segments, two cuts three.
Whole quads subdivide into a grid; partial-edge selections can create triangles/
ngons depending on corner and Create N-Gons options. Subdividing edges of an ngon
does not necessarily create interior surface sampling. Smoothness changes shape;
Fractal/Along Normal/Seed move points and are separate from mere topology growth.
Thirty unique figures were inspected for smoothing, corner rules, fractal changes
and partial/full triangle/quad/multiple-cut examples. No every-option operator
matrix was executed.

Grid Fill creates quad patches from roughly rectangular edge loops/opposing sides
or patches of faces. Equal opposing vertex counts are preferred, not universally
required. Span/Offset affect grid layout, Simple Blending changes interpolation.
The source explains that a loop/chains error can mean missing connections between
selected edge chains. Fill instead triangulates a closed boundary and can preserve
interior holes; its two figures show remaining holes in the filled planar region.
Neither a successful Fill nor a visually filled face proves a closed pressure shell.
Grid Fill and Fill were read, not individually operator-tested here. BMesh's
`subdivide_edges(..., use_grid_fill=True)` used below is not a test of the separate
UI Grid Fill operator or arbitrary hole repair.

## A bounded closed-shell fixture

Create a unit BMesh cube, subdivide all edges with cuts=7/grid fill, then set
geometry dimensions .8 x .6 x .12 m directly in mesh coordinates. Recalculate
consistent normals and verify topology before adding Cloth. Actual result:
386 vertices, 384 quad faces, zero boundary/nonmanifold edges, positive signed
volume about .057600002 m³. This is a known connected cube-derived shell; edge
counts and positive signed volume alone are not a general self-intersection or
solid-validity certificate.

The equatorial side ring has 32 full-weight pinned vertices at Z=0, representing
a fixed seam boundary for this mechanism test. No actual stitching, seam force
model, stuffing or support furniture is present. Unit transform, METRIC scale=1,
24 fps, zero gravity, no object/self collisions, no fluid density, dynamic mesh
or sewing. Every frame 1..24 is explicitly evaluated. Zero gravity isolates the
pressure/spring response; these are not loaded seat-cushion/contact experiments.

Cloth quality=8, mass=.01 per vertex, Angular bending, surface tension/compression
15, shear 5 and bending .3 are fixture controls. Topology is anisotropic at the
thin sides; no material/mesh-convergence calibration is claimed. A fixed per-vertex
mass is not a real foam/fabric density or a total-mass invariant across resolutions.

## Pressure requires mode and value provenance

Actual properties: `use_pressure`, `uniform_pressure_force`, `pressure_factor`,
`use_pressure_volume`, `target_volume`, `fluid_density`, `vertex_group_pressure`.
The source labels Pressure Scale in kPa and Fluid Density in kg/litre; RNA marks
these as unit NONE. Do not infer automatic unit conversions or a calibrated force
equation from a raw property value. Uniform Pressure is described in units of
Pressure Scale; this batch does not independently derive the solver's SI formula.

Regular control: Pressure enabled, uniform=.5, scale=.05, fluid density=0,
automatic initial volume (`use_pressure_volume=False`). The displayed target
property remains zero in that mode, but this is not a request for zero physical
volume or proof that volume feedback is disabled. A numeric control changed the
stored target to twice the BMesh initial volume while leaving automatic mode on;
every final vertex matched regular exactly. The inactive parameter must not be
returned by MCP without its mode flag.

With Custom Volume on, the source says Target Volume is used; zero removes the
volume-dependent response. We tested custom initial measured volume and custom
zero separately. Custom initial did **not** exactly reproduce automatic mode:
maximum corresponding-vertex difference was about .04268 m, despite very similar
signed volumes. Exact internal solver/volume-estimate causes were not isolated.
Do not treat an externally measured signed volume as a guaranteed substitute for
the automatic solver reference, or infer shape equivalence from similar volumes.
A separate fresh-build probe confirmed identical ordered initial mesh coordinates
for all eight controls, supporting these corresponding-vertex comparisons. This
does not establish semantic topology identity across different source algorithms
or Blender versions (`evidence/cushion_input_order_5_2_0.json`).

At frame 24, raw simulation mesh measurements were:

| Control | Signed volume m³ | Change vs initial | Bounding height m |
|---|---:|---:|---:|
| Pressure off | .0576000 | 0% | .12000 |
| Regular pressure | .0563969 | -2.09% | .18425 |
| Pressure + internal springs | .0570320 | -.99% | .12577 |
| Pressure + short spring limit | .0563969 | -2.09% | .18425 |
| Custom initial measured volume | .0564018 | -2.08% | .17391 |
| Custom target zero | .0513918 | -10.78% | .16804 |
| Strong uniform pressure=3 | .0665558 | +15.55% | .19584 |
| Changed inactive target, automatic mode | .0563969 | -2.09% | .18425 |

These are transient snapshots with unchanged surface topology and pins, not proof
of equilibrium or exact physical enclosed volume. The surface becomes thicker
while signed volume can decrease as shape changes elsewhere. Pressure does not
guarantee volume conservation. Larger pressure did not monotonically increase
every vertex's displacement; do not turn one snapshot into a universal tuning rule.

## Internal springs: enabled is not the same as effective

Runtime properties include `use_internal_springs`, `internal_spring_max_length`,
`internal_spring_max_diversion`, `internal_spring_normal_check`, tension/compression
stiffness and their maximum fields. The source says zero maximum length is
unlimited; the default angular diversion is about pi/4 radians. Our explicit
controls use maximum length .2 m, diversion 0, opposite-normal checking and
tension/compression stiffness/max=100. No stiffness-weight group is assigned.

With regular pressure, this setup reduced bounding-height change and altered
vertices relative to the no-spring result (maximum difference about .05023 m).
Limiting maximum creation length to .04 m instead produced an exact final vertex
match to the no-spring regular control. This supports checking connection eligibility
before increasing stiffness. Actual spring count/connectivity is not exposed or
counted here; identical output is not proof of exactly zero springs in all cases.
Length zero/unlimited, normal-check off, nonzero diversion and weighted maximum
fields remain documentation-only/untested configurations.

All seam pins stayed fixed exactly. Repeating the regular pressure case matched
every final vertex exactly in this runtime. No cross-version, thread-count, density
or long-duration reproducibility certificate follows.

## Rendering and editable geometry

Seven final Cycles CPU renders: five oblique controls and regular/internal-spring
side views. Four comparison sheets inspected. Custom-initial, short-spring and
inactive-target variants are numeric only. Evaluated poses were copied to new
static mesh Objects before adding display Subsurf level 1; there is no Solidify
because this shell is already closed. Raw volume/height measurements are before
display smoothing and are not measurements of the smoothed render mesh.

For presentation, each frozen Object is rigidly translated so its **raw** lowest
point is .005 m above the visual floor. This offset is recorded separately from
simulation. Floor contact is not simulated; display subdivision can change its
apparent gap. The scene is a diagnostic prototype, not a fully dressed sofa/cushion
asset with authored seams, piping, material patterns or compression under load.

Rendering uses explicit scene/View Layer context, 480x400, four CPU threads,
32 fixed samples, seed 0, CPU OIDN/AgX. All images show complete specimens; no
discarded/clipped render trial was needed this batch. Original simulation source
remains separate from static output during each fixture, then all owned data is
removed. Source/image/manual-figure hashes and numeric arrays are retained in
`evidence/cushion_*_5_2_0.json`.

## Read but still pending

The source permits nonmanifold pressure surfaces but warns about leakage/drifting/
propulsion; pressure groups can exclude regions and faces containing zero-weight
vertices from target-volume calculation. No hole, pressure-mask or leak test was
performed. Negative pressure/implosion, nonzero or negative fluid density, hydrostatic
gradients, incompressible-liquid approximations, weighted internal springs,
character dynamics and material/performance calibration remain pending. The
contained fluid is not actually simulated; no water/foam dynamics claim is made.
