# Field context, repeatable scatter and editable output

Batch 06B, 2026-12-06 JST. Fifteen whole-text articles and all 20 supplied raster
figures inspected: thirteen new articles plus Instance on Points and Realize
Instances revisits. Those two were already read in Batch 03A and add no article
count. No SVGs on these pages. External examples/assets were not downloaded.

## Reading map

All paths below are relative to `modeling/geometry_nodes/` in the offline manual.

| Source | Conditions that must accompany generated code |
|---|---|
| `fields.html` | A field is evaluated at its consumer's geometry/domain; reconnecting one field to two changed geometries need not produce equal values. Capture/store preserves a value at a chosen stage. |
| `point/distribute_points_on_faces.html` | Needs faces; transfers attributes and generates IDs. Random and Poisson have distinct density/minimum-distance behavior. Normal alignment leaves one rotational degree of freedom. |
| `utilities/random_value.html` | Random Value depends on ID and Seed. Without ID attribute, default identity falls back to Index. Constant ID can intentionally produce one shared value. |
| `geometry/write/set_id.html` | Creates/writes `id`; unselected new entries default to zero. Set identity before operations whose surviving elements must retain values. |
| `geometry/read/id.html` | ID attribute is optional; missing ID means Index fallback. The node does not create identity automatically. |
| `geometry/read/input_index.html` | Index is current internal order, repeatable for unchanged inputs but not a persistent semantic identifier through topology/version changes. |
| `instances/rotate_instances.html` | Local Space chooses instance axes/pivot; false means modifier-owner coordinates, not arbitrary world coordinates. |
| `instances/scale_instances.html` | Local/owner space and center determine both size and possible displacement of origins. |
| `instances/instance_on_points.html` | Point-domain geometry, attribute/ID transfer, nested transforms, Pick Instance wrapping and Object Info support for lights; Metaballs unsupported per source. |
| `instances/realize_instances.html` | Real geometry does not mean separate scene Objects. Domain/type propagation, source attribute precedence, special ID combination, depth/selection and volume limits matter. |
| `input/scene/object_info.html` | ORIGINAL/RELATIVE and As Instance affect reference/transform semantics. Output is evaluated geometry; not a guarantee of preserved editable source structure. |
| `attribute/store_named_attribute.html` | Evaluates a field on chosen geometry/domain and names it. Built-in attribute types/domains cannot be arbitrarily changed; names may collide. |
| `geometry/read/named_attribute.html` | Attribute lookup is context-dependent; Exists is available to distinguish a missing attribute. |
| `geometry/operations/delete_geometry.html` | Explicit domain/mode; deleting instances differs from deleting mesh faces/vertices. |
| `utilities/math/compare.html` | Explicit type and operation; vector modes and epsilon have different meanings. Actual INT equality is used for our deletion selection. |

## Field context: a node is not a cached array

Input nodes describe data to retrieve; the consuming data-flow node determines
where it is evaluated. The Fields figures trace one Position field through one
Set Position, two sequential consumers, and an explicitly captured original
Position. The second consumer can see geometry changed by the first. Merely
reusing a Random Value node does not freeze its results before a deletion.

The Fields text appears to reverse the invalid-link direction: its visualization
shows a field output connected to Grid's single-value Vertices X input in red.
It also shows a constant Integer feeding a field-capable input, which is valid.
Our constant-ID input test independently confirms a constant can feed Random
Value's ID field. Do not prohibit all constant-to-field connections based on that
sentence. An actual field-to-single-value workflow requires deliberate sampling/
statistics; those linked nodes were not fully reviewed or executed here.

Store Named Attribute writes the result at that geometry stage. In this batch it
creates diagnostic `probe_scale` on the POINT domain for evaluated-mesh readback.
This name is private to our temporary fixtures; it is not a Blender built-in.
Named Attribute is read fully, but its own Exists/missing-name behavior was not
executed. Capture Attribute was considered from the Fields explanation, not
counted as a separately reviewed or runtime-certified node.

## Identity and deterministic variation

Our six original mesh vertices are equally spaced at X=-1.25 through 1.25.
Set ID stores the original Index before deleting the first point. Random Value
FLOAT range [.6,1.4], Seed=17 is stored after deletion. Compare uses INT/EQUAL
against current Index=0, and Delete Geometry uses POINT/ALL. Numeric results:

- Identical graph/input/seed re-evaluation is exactly equal in this runtime.
- With Set ID before deletion, all five survivor values match their original
  location's values exactly (maximum difference 0).
- Without IDs, all five survivor values change after the first point is deleted.
- Storing the random value before deletion also preserves all survivors, even
  without IDs. That is a saved attribute, not a live field evaluated afterward.
- Changing the seed changes the sample set; an explicitly connected constant
  Integer ID=42 gives the same random value on all six elements.

The RNA ID socket displays a numeric default of zero even when its documented
implicit ID/Index fallback applies. Do not equate that schema default with an
explicitly connected constant ID. The constant-ID control uses an actual Integer
node connection; fallback controls leave the input unlinked.

Render controls show unchanged survivors in the ID case and reassigned sizes
under Index fallback. These are size markers, not six finished reconstruction
props. Fixture ranges, count and seeds are diagnostic choices, not universal
variation presets. Node input units remain explicit; uniform scale is a factor.

Setting ID from Index immediately before deletion preserves that established
ordering. It does not create persistent semantic identities across arbitrary
upstream topology changes, regenerated meshes or future Blender algorithms.
Cross-run serialization/rebuild identity, collisions, negative IDs, frame changes,
other Random data types and cross-version reproducibility are not certified.
Distribute Points' documentation promises consistent IDs for surviving points
under deformation/density changes; that stronger behavior was read, not directly
measured by our fixed-plane identity test.

## Surface placement and space

The flat emitter is 2.6 x 2 Blender units with one face (area 5.2 square units).
The source describes density per square metre; our numerical fixture has unit
object transforms and Blender-unit geometry. Establish scene units, owner scale
and coordinate-space behavior before interpreting settings as a physical density.
No nonunit scene-scale/owner-transform sweep was performed.

Random Density=18, Seed=7 produced 94 points, with the same positions on repeat.
Seed=8 changed positions (also 94 in this fixture; this is not an exact-count rule).
Closest center distance for Seed=7 was about .00672: Random gives no spacing
guarantee. Poisson Density Max=18, Density Factor=1, Distance Min=.34 produced 24
points; measured minimum distance was .34145. Raising Density Max to 72 produced
31 points with that minimum still respected. Counts are outcomes, not targets or
a completed saturation/performance experiment. Poisson spacing limits centers,
not collisions of differently shaped/scaled props or nested geometry.

Actual runtime calls the Poisson multiplier socket **Density Factor**; the manual
describes it as Density in places. `Density` is the active Random socket and is
unavailable in Poisson mode. Select method first and then inspect active sockets.
Distance Min=0 is documented to behave like Random's unfiltered candidate process;
that special case was not independently tested here.

The source mesh is a .14 x .1 x .3 Blender-unit local box, bottom origin at Z=0,
outside direct scene membership. Object Info ORIGINAL/As Instance references it.
Point Rotation feeds Instance on Points, followed by local Z rotation .4 radians
and local uniform random scale [.7,1.25], variation Seed=13. These separate seeds
separate placement from size variation in this fixture; no full decorrelation
study or artist distribution policy is claimed.

Only flat surface alignment was rendered. On sloped faces a normal defines one
axis, leaving yaw/twist undetermined; authored asset axes/pivots and an additional
orientation policy are required. Smooth/custom versus Legacy Normal behavior is
documented but not tested. With Local Space false, Rotate/Scale Instances use
modifier-owner coordinates; it is unsafe to call that world space for transformed
owners. Only Local Space true, zero center/pivot was exercised here.

## Three different output representations

With 24 Poisson instances, the owner evaluated mesh had zero vertices/faces,
yet depsgraph contained 24 generated instances. Empty mesh statistics do not prove
empty visual output or a valid closed reconstructed object.

Realize Instances inside GN produced one owner mesh: 192 vertices, 144 faces,
zero generated instances, still only one actual scene mesh Object. It did not
produce 24 separately editable prop Objects. Instance attributes propagate under
documented rules: base-geometry attributes take precedence, complex types win
merges, IDs combine specially, compatible float/vertex attributes can remain vertex
groups, and only the first volume component survives multiple volume instances.
Depth/selection/nesting/volume/attribute-conflict behavior was read, not swept.

Make Instances Real on the GN owner created 24 actual Objects sharing source mesh.
**The modifier remained enabled and still generated 24 instances.** This differs
from the previous collection-instance fixture, where direct instancing became
NONE. Do not generalize that earlier result to a persistent Geometry Nodes graph.

The explicit repair disables viewport/render flags on the retained GN modifier,
hides the emitter owner from rendering, and gives each created Object a copied
mesh. The owner remains a construction root; its parent transform still affects
children, so its placement is retained. Result: zero generated instances, 24
unique prop meshes, source mesh users=1, copied world matrices matching original
instances within 1.5e-7. Materials remain deliberately shared. This is a local
static Object Info reference workflow, not an external-library or animation bake.

Three matched renders inspect GN instances, one realized mesh and separate Objects.
They retain the fixture's visible arrangement. Decoded image differences are
recorded; visual similarity alone does not establish identity, unique meshes or
preserved arbitrary attributes. No automated contact/collision solver, arbitrary
GN-to-prop extraction system or production quality/performance improvement exists.

## API, figures and evidence limits

5.2 Rotation inputs are `NodeSocketRotation`, while some source illustrations and
prose use Euler/vector language. Fixed Euler triples in radians were accepted by
their default-value interface in the tested controls. Vector-field conversion was
not assumed or tested. Generic RNA data-type enum lists can be broader than a
node's meaningful supported choices; only the assigned FLOAT/INT combinations
and active sockets exercised here are verified.

Twenty raster source figures include the direction-comparison example and five
Fields diagrams. The Compare illustration deletes faces whose normal direction
is within 32.9 degrees of an Object Info location direction; it is not our runtime
INT deletion experiment or a degree-valued Python rotation API proof.

Evidence: `evidence/scatter_rna_5_2_0.json`, `scatter_probe_5_2_0.json`,
`scatter_renders_5_2_0.json`, `scatter_final_state_5_2_0.json`. Seven Cycles CPU
renders at 480x400, four threads, fixed 32 samples, seed 0, CPU OIDN/AgX; three
comparison sheets inspected. New `manual_scatter.py` reuses unchanged owned-scene
and instance-enumeration helpers. Original Scene/file/three Objects/working space
were preserved; no owned research node group, collection or other data remained.

MCP metadata must retain evaluation stage/domain, identity fallback, density
mode/units, exact tested scope and output editability. Merely returning “use
randomness” or “realize instances” would omit essential correctness conditions.
