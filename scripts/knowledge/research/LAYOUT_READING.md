# Object identity, transforms, parenting and reusable assemblies

Batch 06A, 2026-12-06 JST. Ten whole-text articles (seven new and three revisits)
and all 20 supplied raster figures inspected. No SVGs on these pages. The revisits
are Object Origin, Duplicate Linked and Apply, already covered in earlier
construction/modifier research; they add no article count. This is a bounded local/static study,
not an exhaustive organization, animation or linked-library certification.

## Sources and reading observations

Offline manual root: `C:/Users/kinos/Downloads/blender_manual_v520_en.html`.

| Article | Important distinctions for code generation |
|---|---|
| `scene_layout/object/origin.html` | Object origin and geometry can move separately. Geometry-to-Origin, Origin-to-Geometry, cursor and uniform-density center-of-mass operations differ. Origin colors are theme/selection dependent, not a robust programmatic identity check. |
| `scene_layout/object/properties/transforms.html` | Transforms, local-axis dimensions, delta channels and Parent Inverse have different roles. Interactive locks do not prevent Python assignments. A transform panel is not a full world-space pose report. |
| `scene_layout/object/editing/duplicate.html` | Default duplicate copies mesh but can retain materials/other dependencies. Preferences can change duplication behavior; a new Object name does not prove complete data independence. |
| `scene_layout/object/editing/duplicate_linked.html` | Separate object transforms with shared mesh. Edit-mode changes propagate; shared Action can still drive separate objects to equal transforms. Single-user copies are needed for independent data edits. |
| `scene_layout/object/editing/parent.html` | One parent per object, directional influence, Parent Inverse, Keep Transform, clear-parent variants; bone/relative/vertex cases and nonuniform-scale shear caveat. |
| `scene_layout/collections/introduction.html` | Objects reside in the blend database; scenes reference objects through collections. One Object may belong to multiple collections. Nesting organizes, not copies, its members. |
| `scene_layout/collections/collections.html` | Logical grouping differs from parenting; visibility has collection and View Layer scopes. Offset applies to collection instances. Move/link/unlink differ; a newly created collection need not be linked to the active scene. Exporters/Line Art/custom properties were read, not exercised. |
| `scene_layout/object/properties/instancing/collection.html` | An Empty locates a collection instance. Source collections can remain outside the scene. Making instances real creates Objects but does not guarantee independent meshes/materials or local external-library data. |
| `scene_layout/object/editing/relations/make_single_user.html` | Object, Object Data, Material, object animation and data animation dependencies can be separated individually. Do not copy all dependencies blindly. |
| `scene_layout/object/editing/apply.html` | Apply transforms, deltas, visual transform, visual mesh, visual objects and Make Instances Real have different effects. Realization can preserve hierarchy with explicit options. Parent Inverse application is another operation. |

The collection Venn raster has overprinted labels in the original PNG, confirmed
by opening the source separately. It was inspected, but those damaged labels are
not treated as authoritative text; the article's multiple-membership statement and
the independent API probe establish that behavior. Older-looking Array/parenting
screenshots illustrate concepts; they do not prove present-day operator defaults.
No linked example blend, external file or dependency asset was downloaded.

## Identity and sharing: do not infer from names

`obj.copy()` gives another Object with its own transform but the same mesh data.
Link it explicitly into the intended collection. For a unique local mesh use
`copy.data = obj.data.copy()`. Mesh material slots still refer to the same Material
unless those dependencies are copied or intentionally overridden separately.
The manual's duplicate-operator preference semantics are not equivalent to every
Python `.copy()` call. Our tests use explicit data-API copies, not Shift-D/Alt-D.

In the actual probe, two Objects shared one mesh (`users=2`), while a third used a
copied mesh. Raising one original vertex from 1 to 1.3 changed both shared users;
the copied mesh stayed at 1. A separate Material copy was then assigned to the
unique mesh. Membership/identity is checked by actual datablock identity, not
names or rendered resemblance. Library-link state and shared local data are
different concepts; no external-library behavior was tested here.

For this project, retain distinct Object identities for each prop. When independent
mesh edits are promised, make that prop's mesh single-user too; make materials
independent only when independent material edits are required. Shared meshes remain
useful as a deliberate intermediate reuse mechanism. An evaluated instance is not
already a separately editable scene Object for each depicted prop.

## Transform space and parent assignment

For our ordinary unconstrained object-parent fixture:

`child.matrix_world = parent.matrix_world @ child.matrix_parent_inverse @ child.matrix_basis`

This scoped relationship explains why assigning `child.parent` alone need not
preserve the existing world placement. The tested helper updates the View Layer,
copies the child's world matrix, sets the parent and its inverse, restores world
matrix and updates again. It requires an invertible parent transform. Singular
zero-scale parents, constraints, bone/vertex parenting and animated evaluation
need a separate strategy; this is not a universal matrix recipe for all objects.

An ordinary rotated/uniformly scaled parent preserved all child world vertices
with error 0. Moving that parent by .5 Blender unit in X moved all child vertices
by .5 (maximum error about 1.2e-7). Clearing only Parent Inverse kept the parent
assigned and moved the child. These operations are not synonyms for unparenting.
The test calls a data-API helper; operator `parent_set` defaults were inspected
but its full mode behavior was not independently exercised.

Nonuniform parent scale (2,1,1) and a child Z rotation of pi/4 produce shear.
Saving world matrix, clearing the parent and assigning that world matrix back
lost exact shape: maximum vertex displacement about .16455 Blender unit. A
standalone Object's location/rotation/scale cannot represent that shear exactly.
Do not promise exact unparent preservation for arbitrary hierarchies. Plan clean
assembly roots/transforms before introducing rotations; any bake-to-mesh repair
needs its own evaluated-geometry and normal checks and was not tested here.

`Object.lock_location=(True,True,True)` did not stop direct Python assignment to location X.
Locks assist interactive editing; they are not enforcement of a scene invariant.
Delta transforms, alternate rotation modes and dimensions were read, not swept.
Bone parenting follows the selected bone and its ancestors, not unrelated bones.
Bone Relative preserves child placement after edit-bone moves differently from
ordinary Bone parenting; its option is per bone and affects all that bone's
children. Vertex parenting uses one point or a three-vertex frame and follows
mesh deformation. Those mechanisms and their supplied diagrams were reviewed,
but no armature/vertex-parent execution was performed. Reusing the ordinary
Object-parent helper for them is not supported by this evidence.

## Origin and apply are not the same operation

The tested origin helper compensates geometry and matrix together:
mesh coordinates are translated by minus a chosen local pivot, and the world
matrix is postmultiplied by the pivot translation. It refuses multi-user meshes.
On a rotated/nonuniformly scaled but unparented unique mesh, all world vertices
were preserved within about 6e-8 Blender unit. Changing shared mesh coordinates
without compensating all other users would move their geometry unintentionally.
Shape keys, other mesh users, constraints and parented rebasing are not certified.

The door fixture starts as a .9 x .06 x 2 Blender-unit closed leaf. These are
original illustrative dimensions, not manual building specifications; assume
1 Blender unit = 1 m only when scene-unit configuration explicitly establishes it.
Rebase to the left edge before a pi/4 Z rotation to keep that edge at its hinge.
Rotating around the unchanged center instead shifts both door edges relative to
the frame. The six-object fixture is intentionally simple: no bevel/hardware,
collision solver, complete room, material-detail or reconstruction-quality claim.

Apply Scale on a unique local unparented/unmodified mesh reset scale to (1,1,1)
and preserved world vertices exactly in the probe. Location/rotation were explicitly
disabled. The source Apply page contradicts itself: its summary says scale resets
to 1, but a later Scale paragraph says 0. The actual probe supports 1. Do not copy
that 0 into generated code. Applying Location changes the origin to world zero;
it is not a neutral substitute for selecting a hinge origin.
Transform Apply RNA defaults Location/Rotation/Scale to true, so pass intended
flags explicitly. `isolate_users` and `corrective_flip_normals` exist; their
multi-user/negative-scale effects were not tested. No UI confirmation is needed
for our already unique synthetic mesh.

## Collection membership and instance realization

One actual Object was linked into two collections without creating another Object.
Unlinking one left it in the scene. Unlinking the last removed it from the scene
while it remained in `bpy.data.objects`; relinking restored scene membership.
Unlinking is not deleting a datablock. A collection itself can exist in the database
without a path from the scene root. Do not infer visibility from object existence.
Collection visibility, View Layer exclusion, Holdout and Indirect Only were read
but not rendered in this batch; multiple membership complicates visibility rules.

Our source collection is not linked to the scene and contains two local mesh
Objects with a parent relation. Its `instance_offset=(1,0,0)` and Empty location
`(1,0,0)` cancel in the simple unrotated fixture. Depsgraph enumeration yielded
two `is_instance=True` entries at expected matrices. Original owner/self entries
are not counted as separate generated props.

`bpy.ops.object.duplicates_make_real(use_base_parent=True,use_hierarchy=True)`
created two actual Objects with matching world matrices, preserved the tested
internal parent relation and parented the new root to the former instancer. Direct
instancing became NONE; generated instance count became zero. **Meshes stayed
shared with source Objects (`users=2`)**. Matched before/after renders were pixel
identical in decoded RGB at this fixed seed/settings. That establishes this
fixture's appearance, not identity or independence in every scene.

The short Collection Instancing page says parent relations do not carry over;
the more detailed Apply page exposes hierarchy options. Treat the short statement
as default/limited guidance: explicit flags demonstrably preserved this simple
local hierarchy. Defaults for both flags are false. Recursive instancing and
external linked-library localization remain pending. Large realization can
create costly Object counts; no speed/memory claim was measured here.

Visual Geometry to Objects is documented as preserving shared evaluated structure
and original objects, with different behavior from realization and without
per-instance custom attributes. Its operator exists in runtime; no execution test
was performed. Visual Transform, visual mesh conversion, animation-to-deltas,
armatures, exporter/Line Art and Parent Inverse Apply remain documentation-only.

## Evidence boundary and MCP implications

`Object.users_collection` works as a Python property but is not in this runtime's
`Object.bl_rna.properties`. An initial schema-only lookup failed read-only; the
corrected record separates Python-property existence from RNA descriptors. Do not
declare an API missing just because it is absent from an RNA-property enumeration.

Evidence: `evidence/layout_rna_5_2_0.json`, `layout_probe_5_2_0.json`,
`layout_renders_5_2_0.json`; source `src/vrecon/scene/manual_layout.py` and unchanged
ResearchScene helper. Six Cycles CPU renders at 480x400, four threads, fixed 32
samples, seed 0, CPU OIDN/AgX; three comparison sheets inspected. Temporary source
collections and operator-created Objects were explicitly owned and removed.

MCP retrieval must carry sharing scope and transform preconditions, not only an
instruction such as “duplicate” or “keep transform.” Three new recipe metadata
records attach source/evidence references, actual runtime and unresolved scopes.
They are local data preparation; no knowledge server or provider/model integration
is implemented. A visually unchanged result does not prove separate mesh editability.
