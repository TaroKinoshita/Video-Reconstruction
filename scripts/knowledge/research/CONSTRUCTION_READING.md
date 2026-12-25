# Mirror, Array, Boolean, and editable repetition — detailed reading

Date: 2026-12-05. Full text and all figures were reviewed for the 12 articles
listed below. The glossary was consulted only for its Manifold/Non-manifold
definitions; the rest of that article is not marked read. Runtime observations
are scoped to Blender 5.2.0 LTS and the installed official Array asset snapshot.

## Mirror: plane, source side, and seam behavior

Source: `modeling/modifiers/generate/mirror.html`.

- Mirror uses local axes through the object origin, or the position/orientation
  of a separate Mirror Object. The selected axis is perpendicular to the plane.
  A shifted reference object therefore changes the result even if the source
  mesh vertices are unchanged. The external-reference probe checked translation,
  not every rotated/nonuniform/parented reference configuration.
- One active axis produces two total copies, two axes four, three axes eight,
  before coincident vertices are merged. Numeric probes verified 2/4/8 total
  copies of an off-plane eight-vertex solid. The manual's phrase "four mirrors"
  should not be read as four new copies plus the original.
- Bisect discards one side of geometry crossing a plane before mirroring. Flip
  changes which side is retained. Enabling two axes does not itself cut away
  already duplicated source geometry; Bisect or source modeling is a separate choice.
- Clipping constrains Edit Mode transformations at the plane. It does not repair
  an existing distant gap, and it is not equivalent to enabling Merge. In the
  probe, Clipping with Merge disabled retained duplicate seam vertices; an
  out-of-threshold source gap remained open with Clipping enabled.
- Merge compares a vertex to its mirrored counterpart. In the identity-scale
  threshold test, a source at distance 0.0004 from the plane had pair distance
  0.0008 and merged at threshold 0.001. A source at 0.00075 had pair distance
  0.0015 and did not merge. Do not equate one-sided plane distance and pair distance.
  Scaled/rotated threshold boundaries remain untested.
- The open half-box at the plane became a closed mesh after merging: 12 vertices
  and no boundary/nonmanifold edges in that specimen. A separated half-box had
  boundary edges. Edge checks alone do not prove an arbitrary mesh has no
  self-intersections or all required semantic parts.
- Bisect Distance is distinct from Merge Distance. Do not use a larger merge
  tolerance as a substitute for correctly positioning the symmetry plane.
- Flip UV reflects around the selected texture midpoint; offsets shift mirrored
  coordinates, while Flip UDIM reflects around each tile's center. RNA distinguishes
  `mirror_offset_u/v` (flip-center offset) from `offset_u/v` (UV displacement).
- Mirrored vertex groups require suitable left/right naming and an already
  existing, empty counterpart group. The modifier does not create that group
  automatically. UV/group behavior was read, not runtime-validated in this batch.
- Keep the modifier editable unless a later operation deliberately needs baked
  geometry. A separate reference Empty can avoid moving a meaningful object pivot.

## New Array versus Array (Legacy)

Sources: `modeling/modifiers/generate/array.html`,
`modeling/modifiers/generate/array_legacy.html`.

### Which implementation was found

- Native `obj.modifiers.new(name, 'ARRAY')` creates the **legacy** ArrayModifier
  with `fit_type`, `count`, relative/constant/object offsets, caps, and UV offsets.
- The newer Line/Circle/Curve/Transform Array is the installed official **Array
  Geometry Nodes asset**, assigned to a `NODES` modifier. It is not a new native
  ArrayModifier exposing a `shape` field. The inspected library is
  `5.2/datafiles/assets/nodes/geometry_nodes_essentials.blend`.
- The asset references a Randomize Transforms group. Both loaded groups have
  Fake User enabled in this snapshot. Removing the temporary object alone would
  leave them behind. Research cleanup cleared Fake User only on groups loaded
  by that research scope, then removed them in dependency order. Existing groups
  were preserved; no global orphan purge was run.
- Asset socket identifiers/defaults belong to this particular library snapshot.
  Resolve its actual interface rather than assuming `Socket_5` always means Count.
  Asset source hash and schema are recorded in the evidence files.

### Actual input API in this runtime

- Native NodesModifier does not support the old direct ID-property write:
  `modifier['Socket_5'] = 9` raised `id properties not supported for this type`.
  An earlier `.items()` inspection also failed for that reason.
- Inputs are accessed through typed wrappers:
  `getattr(modifier.properties.inputs, interface_socket.identifier).value`.
  Assigning Count 9 with this API produced nine copies in the geometry probe.
- Menu values are the inspected enum identifiers, such as `Line`, `Circle`,
  `Offset`, or `Count`, not guessed uppercase strings or arbitrary ordinal numbers.
- `NodeEnumItem.identifier` was not exposed in the initial menu inspection. The
  usable identifiers came from the wrapper value property's RNA enum items.
- Two controls are both named Randomize Scale: vector/axes and float/uniform.
  Resolve by name **and socket type**, rejecting ambiguous matches.
- The helper creates fresh modifiers with their default value-input modes. Reusing
  a modifier with attribute-driven inputs requires inspecting its mode too; merely
  assigning `.value` is not proof that an attribute-driven input now uses that value.
- This establishes the API in 5.2.0, not the exact release when it changed, nor
  compatibility with every other Blender/bpy distribution.

### New asset's placement controls

- Shape offers Line, Circle, Curve, and Transform. Line has Relative, Offset,
  and Endpoint spacing. Circle/Curve can determine count by Count or Distance.
- Relative depends on input bounding-box dimensions. Endpoint distribution and
  per-copy Offset have different meanings even if an exposed vector label is shared.
- Circle adds Central Axis, Full/Arc, Radius, Angular Distance, and Sweep Angle.
  Align Rotation follows the arrangement tangent/orientation; Local Rotation is
  an additional correction. Curve references a curve and has Per Curve count.
- Transform can use direct inputs or a reference object's transform, with a
  Relative Space option. Those controls are not all interchangeable with the
  legacy Object Offset. This batch rendered Line/Circle only.
- The page calls the Line Offset a fixed "world-space" distance. In the tested
  asset, owner scale X=2 changed Translation X=0.5 into world spacing 1.0; the
  identity-scale spacing was 0.5. Treat that wording cautiously: constant spacing
  still passes through the owner's transform in this tested setup.
- The asset default **Realize Instances is True** in this snapshot. Explicitly
  choose False when retaining instances is appropriate, rather than assuming the
  feature automatically keeps its efficient instance representation.
- With realization enabled, a four-copy box had 32 evaluated mesh vertices.
  Disabled, the mesh component had zero vertices but the dependency graph had
  four instances at X=0, 0.5, 1.0, 1.5. Rendered specimens with zero mesh vertices
  were visibly present. Mesh-only statistics must not classify them as missing.
- Merge requires Realize Instances. Neither realization nor merging creates
  independently transformable scene objects. A repeated assembly can still have
  a single owner object, violating the project's requirement if its semantic
  copies must be independently editable props.
- Randomization has position, rotation, scale axes/uniform, flipping, first/last
  exclusion, and seed controls. For fixed source/count/settings, reevaluating seed
  7 gave identical geometry; seed 8 changed it. No stable identity across arbitrary
  topology/count changes or animation flicker guarantee is established.

### Legacy details

- Fixed Count includes the original: Count 4 produced four eight-vertex copies,
  not four duplicates plus an extra original.
- Relative translation is input bounds times its factor. Constant translation
  is an additional component, not an alternative that automatically disables
  Relative. A 0.4-wide input with Relative X=1 and Constant X=0.1 had pitch 0.5.
- Object Offset also contributes an accumulated transform. The manual describes
  combining components; do not implement general affine transforms by adding
  transformation matrices elementwise. Only translation sums were probed here.
- Fit Length and Fit Curve use local sizes/curve length. Owner object scale did
  not change the Fit Length copy count in the probe. Curve object scaling and
  Fit Curve were documented but not runtime-tested.
- Fit Curve controls how many copies fit a length; it is not by itself a promise
  that legacy copies follow that curve. The tentacle figure uses Array **then
  Curve**. The newer Curve-shaped Array is a different workflow.
- Adjacent-copy Merge and First/Last Merge are separate; the latter also requires
  Merge and a suitable distance. Start/end caps do not support First/Last Merge.
- Caps are one step before/after the regular copies. For Count 3 at centers
  0/1/2 with pitch 1, the probe's cap centers were -1 and 3. Use that semantic
  rule rather than confusing the page's n+1 wording with count+1 from index zero.
- UV offsets are per duplicate. Multiple arrays compound geometry/count; not
  every repeated prop needs unique mesh data or a deeply nested stack.
- **Figure mismatch:** the supplied `array_example-fractal-2.png` path displays
  a Snap To settings panel, although its caption says it is an array fractal.
  The file was visually inspected and its hash recorded. It is not evidence
  for the claimed fractal geometry. No source file was altered or downloaded.

## Boolean: operands, solvers, surfaces, and materials

Source: `modeling/modifiers/generate/booleans.html`.

- Difference removes source volume, Union combines/removes interior faces,
  Intersect keeps shared volume. Operand may be an object or collection.
- A well-oriented closed manifold solid is the dependable starting point.
  Nonmanifold inputs can sometimes work but are not generally guaranteed.
  The Manifold solver has an explicit special case: **Difference with a plane**.
  This succeeded in the probe; it does not authorize arbitrary open cutters.
- Actual solver enum identifiers are `FLOAT`, `EXACT`, `MANIFOLD`. Do not copy
  the older `FAST` spelling into this runtime's solver field.
- Float's documented overlap limitation should not be interpreted as "no
  intersecting volumes ever work": it successfully cut the probe's ordinary
  overlapping closed solids. Coplanar/degenerate/self-overlap stress cases remain open.
- Exact supports difficult overlapping geometry at a documented performance cost.
  Manifold is described as usually fastest for compatible inputs. This batch
  did not benchmark those performance statements.
- Float with Collection does not support Intersect according to the page. An
  empty Collection with Exact has a self-intersection cleanup meaning; it is
  not necessarily a harmless missing operand. Neither case was runtime-tested.
- Exact material modes are `INDEX` and `TRANSFER`. Index maps operand slot numbers
  to the target, falling back to its first material for an out-of-range slot.
  Transfer carries the operand material to generated faces as needed.
- In the probe, Index assigned all 40 faces to slot 0; Transfer assigned 32 cut
  faces to the orange cutter material and eight faces to the blue wall material.
  Evaluated material slots and original mesh slots differ: the base wall still
  had one material slot after nondestructive evaluation. Do not assume evaluating
  Transfer permanently rewrites `wall.data.materials`.
- Self Intersection (`use_self`) and Hole Tolerant (`use_hole_tolerant`) are Exact
  options with cost/conditions. Hole Tolerant is not a default repair for all
  operations. Float Overlap Threshold is the actual RNA field `double_threshold`.
- All three solvers cut the original 32-sided closed cylinder through the wall
  with the expected polygonal-volume subtraction and no boundary/nonmanifold
  edges. That agreement is not a proof for arbitrary topology or a speed ranking.
- The plane Difference retained the positive-X half of this wall for the chosen
  plane orientation. Do not generalize which side remains without checking orientation.
- A nondestructive cutter remains a scene object. `display_type='WIRE'` controls
  its viewport display, not render invisibility. The visible-cutter diagnostic
  obscured the intended opening; `hide_render=True` hid it while the Boolean still
  used its geometry. Deleting its data would break a different dependency.
- The rendered hole is intentionally polygonal (32 sides). Remaining facets in
  a close view require an appropriate cutter resolution/surface strategy; normal
  smoothing alone cannot change the actual outline.

## Origins, linked objects, instances, materials, and display

Sources: `scene_layout/object/origin.html`,
`scene_layout/object/editing/duplicate_linked.html`,
`modeling/geometry_nodes/instances.html`,
`modeling/geometry_nodes/instances/instance_on_points.html`,
`modeling/geometry_nodes/instances/realize_instances.html`,
`modeling/modifiers/geometry_nodes.html`,
`render/materials/assignment.html`,
`scene_layout/object/properties/display.html`.

- Origin and geometry can move separately. Geometry to Origin moves geometry;
  Origin to Geometry moves the pivot. Origin to Center of Mass assumes uniform
  density. Origin indicator colors are theme-dependent, not a reliable data API.
- Linked duplicates share mesh/material data but keep separate object transforms.
  Shared Actions can nevertheless drive those transforms to the same animated
  values. Making mesh data single-user does not automatically make all other
  animation/material links independent.
- The probe created two distinct objects with the same mesh and different static
  locations. It did **not** exercise the full Alt-D operator or copy a modifier/
  animation stack; creating an object from shared mesh data does not duplicate
  an existing object's modifier configuration automatically.
- Data-linked material slots are shared with the mesh. Object-linked slots allow
  different materials while sharing mesh geometry. Face material indices select
  slots, whereas shader mixing is needed for smooth material transitions.
- Removing a material assignment does not necessarily delete its data-block;
  other users/Fake User can retain it. Do not globally delete materials to clear
  one diagnostic object's assignment.
- Instance on Points supports point-domain geometry. Point attributes propagate
  to instances. Pick Instances chooses one source reference, wrapping out-of-range
  indices; nesting also inherits parent transforms. Lights can be referenced via
  Object Info; Metaballs have the documented limitation.
- The Instances article documents an eight-level rendering/viewport nesting limit
  and warns against mixing GN instances with object-panel instancing. Those limits
  were read, not stress-tested here.
- Realize Instances may greatly increase memory/work. Its attribute rules include
  source-geometry precedence over instance attributes, type promotion, special
  ID handling, and only the first volume component surviving multiple volume
  instances. Realization depth/selection controls are distinct from scene objects.
- The Geometry Nodes modifier's inputs are per modifier even when the node group
  is shared. Output attributes do not work directly on instanced data. Bake
  storage/paths and Move to Nodes are separate concerns; Move to Nodes needs
  Group Input and Group Output with Geometry sockets. They were not runtime-tested.
- Viewport name/axes/wire/color/bounds options govern inspection. They do not
  substitute for camera render checks or render-visibility control.

## Terminology and evidence limits

Glossary sections consulted: `glossary/index.html#term-Manifold` and
`#term-Non-manifold`. The glossary's broad surface-count wording is informal;
do not implement a volume-validity check by counting an even/odd number of faces.
Boundary, nonmanifold-edge, orientation, self-intersection, and intended-volume
checks address different problems. A zero-edge count on an empty mesh also does
not certify a valid solid when its visible output consists of instances.

Exact schemas, input failures/corrections, small probes, and rendered evidence
are recorded under `evidence/construction_*` and `evidence/array_asset_5_2_0.json`.
The diagnostic code is original. Only the installed official procedural node group
was loaded; no downloaded model, external example script, or film texture was used.
