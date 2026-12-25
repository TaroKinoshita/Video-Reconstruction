# Actual Cloth: pins, object contact, temporal evaluation and static poses

Batch 08A, 2026-12-06 JST. Twelve new whole-text articles and all supplied raster
figures inspected: 18 page-image occurrences, 15 unique images (three examples
appear on both Introduction and Cloth Modifier). No SVGs here. Earlier 04C cloth
work used analytic folds/shaders; this is the first actual Cloth simulation batch.

## Reading map

| Source relative to offline manual root | What code must preserve |
|---|---|
| `physics/cloth/introduction.html` | Spring-based deformable mesh, modifier order, automatic cache, sequential time evaluation and initially nonpenetrating geometry. |
| `physics/cloth/settings/physical_properties.html` | Mass, air, bending models, stiffness/damping, internal springs and pressure are distinct controls; mesh resolution changes their interpretation. |
| `physics/cloth/settings/shape.html` | Weighted pins, sewing edges/force limits, shrinking, dynamic rest mesh and mutually exclusive rest shape key. |
| `physics/cloth/settings/collisions.html` | Cloth participation plus collider physics, object/self distance, iterations, impulse clamps, exclusions and collection filter. |
| `physics/cloth/settings/cache.html` | Reset stale cache after changes; simulation topology/levels must match intended evaluation. Warning says cached-simulation editing does not currently work. |
| `physics/cloth/settings/property_weights.html` | Vertex groups can vary structural/shear/bending/shrink controls; maximum values differ from base settings. |
| `physics/cloth/settings/field_weights.html` | Cloth responds to effectors; weights are another input to the simulation. |
| `modeling/modifiers/physics/cloth.html` | Cloth is a modifier container; subdividing after it improves displayed surface without the same simulation vertex increase. |
| `physics/cloth/examples.html` | Shape/sculpt by simulation; pinned armature workflow, gradual pose changes, animated goal limitation, wind/soft-body examples. |
| `physics/collision.html` | Collider modifier after deformations, normals/culling, margins and friction; recalculate after changed deflection. Particle/soft-body settings are not automatically Cloth controls. |
| `physics/particles/emitter/cache.html` | Unified cache overview, positive frame range, start-before-playback, stale changes, memory/disk differences and topology caveats. |
| `physics/baking.html` | Temporary versus protected baked cache, naming, external paths/index, disk requirements, cache steps and scoped bake/free operations. |

No linked regression blend, script or external asset was downloaded. Examples are
source illustrations, not our performance or feature evidence. The manual's
suggestion to subdivide “about eight” is not a mandate for eight Subsurf levels.
Choose simulation topology from the actual mesh/feature requirements and budget.

## Mechanical and geometric prerequisites

Surface springs resist tension, compression, shear and bending. Angular and
Linear bending are different models; the latter is described as old. Stiffness
is not damping. The runtime mass property explicitly describes **each vertex**
and has RNA unit MASS. A fixed per-vertex mass across different resolutions does
not preserve total mass or establish measured fabric density. Our .03 setting,
stiffness/damping and air settings are original fixture choices, not a cotton/silk
preset, calibrated constitutive model or convergence benchmark.

Simulation should see sufficient surface topology before Cloth. Display smoothing
and thickness can follow it. The fixture uses unit object transforms, a quad
grid and no initial collider penetration. A separate Solidify modifier's .004 m
is display thickness; it is not the Cloth collision distance. We do not claim
that every final fold is free of triangle intersections or a certified closed solid.

Our scene explicitly uses METRIC/scale_length=1, gravity (0,0,-9.81), 24 fps and
positive cache frames. The surface spans 1.8 x 1.8 m at initial Z=1.2 m. The local
box collider is .9 x .9 x .7 m. Render simulation grid: 17x17 vertices/16x16 quads;
numeric probes also use 13x13 and 9x9 meshes. These are small mechanism fixtures,
not equal-mass density comparisons or fully detailed curtains/table settings.

## Pins, rest state and weighted properties

Create a vertex group with explicit weights and assign the current group name to
`cloth.settings.vertex_group_mass`. The tested last row has weight 1. At frame 24
its maximum displacement is 0; the corresponding free row moved more than .5 m.
Other vertices remain simulated. `pin_stiffness` is a target constraint setting,
not the fabric's ordinary bending stiffness. The rail in render fixtures is a
visual support marker; the vertex group provides the actual constraint.

Sewing springs are loose edges not belonging to faces. Their zero maximum-force
setting means unbounded force and is warned against for far-separated endpoints.
Shrinking can be negative for growth. Dynamic Mesh recomputes the rest shape from
upstream deformation each frame; a specified Rest Shape Key is an alternative,
not an option to combine with Dynamic Mesh. These features were read but not run.

For garments, the example puts Cloth below Armature, pins weighted regions and
enables collider physics on the character. Begin from bind pose and move gradually;
teleports can break simulation. The documented animated pin goal limitation is
that increasing a previously unpinned zero goal cannot create springs on the fly.
No character, moving pin, Armature, Dynamic Paint or sewing test was performed.
Property Weight groups and force-field/gravity weights were read; only the
ordinary gravity weight of 1 was explicitly assigned in our fixture.

## Object contact and self-contact are separate

The cloth has `use_collision`; the other mesh needs a COLLISION modifier and
appropriate normals. Our collider has outer thickness .01, cloth distance .01;
the solver uses quality=8 and collision_quality=6. At frame 24, center Z was
.81510 m with contact and .67661 m with participation disabled on an otherwise
identical table fixture (table top .7 m). This verifies a selected center/contact
difference, not settled equilibrium or absence of all penetrations.

The Collision article's Friction prose refers to self-contact even though it is
in the collider panel. Runtime distinguishes `object.collision.cloth_friction`
from `cloth.collision_settings.self_friction`; do not conflate their ownership.
RNA also says collider `thickness_inner` is used only by soft bodies, despite the
combined panel/diagram. It was set in the fixture but no Cloth effect is claimed.

Cloth self-contact has separate enable, distance, friction, clamp and exclusion
controls. It adds work. All our renders/probes have self-collision **off**. This
batch fully reads its settings but does not certify folded self-contact, tight
fold distances, garments, high-speed deformation or self-intersection detection.
Collision collections/exclusion groups, culling/normal overrides, friction sweeps
and collider stack changes remain untested. The article's old “shared layers”
wording is not a verified modern collection-routing rule.

Larger collision distances can reduce clipping but visibly inflate the cloth or
make it appear suspended. More time steps/iterations are another tradeoff, not a
guarantee of correctness. Existing instructions to edit a cached result conflict
with the dedicated Cache page's warning that cache editing is not working. We
follow recalculation/static-mesh extraction instead. The linked issue's current
tracker status was not independently researched and is not asserted here.

## Time, cache and reproducibility

Every sequential frame was explicitly set/evaluated, including frame 1. A direct
jump from 1 to 24 stored only two frames, set `is_frame_skip=True` and reported
“not exact since frame 1.” Its center Z=.61099 differed from the sequential free
case's .67661. The exact numerical difference is a fixture outcome, not a general
error estimate. Two fresh sequential free runs matched all vertices exactly in
this runtime. No cross-version/CPU/thread/scene-scale repeatability is certified.

With `use_disk_cache=False` and an unsaved blend (`bpy.data.filepath=''`), our
temporary Cloth cached 16 frames in memory. Scoped `ptcache.bake_from_cache()`
returned FINISHED and set `is_baked=True`. Scoped `ptcache.free_bake()` returned
FINISHED and cleared that flag, while cache info still reported 16 memory frames.
Freeing bake does not mean all stored bytes disappear immediately. We then changed
gravity to zero and mass to .031, tagged the owner, returned to frame 1 and
evaluated 1..16; vertices matched the original flat geometry exactly. This
sequence is checked; automatic invalidation for each possible isolated change
is not. No Bake All/Delete All or unrelated physics system was touched.

The Cloth Collision page's blanket save-file prerequisite is too broad for this
tested memory workflow. General Baking correctly attaches save-first to Disk
Cache. Disk/external/library-override storage, file persistence/reopen, cache names
across multiple physics systems and full `ptcache.bake` execution remain pending.
The shared cache docs include Particle Edit behavior; do not assume it applies to
Cloth merely because the cache system is shared. External paths need name/index
agreement, disk paths need write access, and unnamed multiple caches can collide.
Larger cache step may interpolate differently; it is not a lossless compression.

## Render context failure found and corrected

The initial six render trials supplied a scene argument while the user's active
scene remained separate. Dynamic Cloth appeared in its initial flat shape even
though evaluated simulation samples had deformed. Frozen geometry displayed the
pose. Adding an explicit `bpy.context.temp_override(scene=test_scene,
view_layer=test_scene.view_layers[0])` around the render resolved this fixture's
mismatch. The final records check scene frame before/after render (1 or 36).
The exact internal renderer/cache cause beyond the context-dependent failure was
not isolated; this is not a blanket claim that Blender ignores scene arguments.

All six final corrected images were inspected. Initial trials and their original
source are retained separately in `runs/.../drape_08/initial_unscoped/`; their six
invocations are excluded from **final diagnostic** counts and recorded explicitly.
No failed visual result is presented as supporting the pin/contact mechanisms.

Render meshes use Cloth → Subsurf level 1 (viewport=render) → Solidify .004 m.
Selected frame 36 was sequentially evaluated and converted to a protected memory
bake before display modifiers/rendering. After rendering, some caches report
both `is_baked=True` and `is_outdated=True`; a baked flag alone does not certify
freshness against current inputs. Exact invalidating events were not isolated.
The checked final pose/frames and frozen comparison support these fixtures only.
Production needs configuration/source/cache provenance rather than a flag-only test.

## Static editable pose

Before adding display modifiers, `bpy.data.meshes.new_from_object(evaluated,
preserve_all_data_layers=True,depsgraph=...)` extracts a new mesh at the chosen
simulation frame. A new Object receives the saved world matrix, no Cloth modifier,
then the same display Subsurf/Solidify stack; the source is retained but hidden
from rendering. In the numeric fixture, extracted world vertices match exactly.
The final simulated/frozen frame-36 RGB images are pixel identical.

This is a static local mesh extraction, not preservation of future dynamics,
constraints, editable rig/shape keys or every arbitrary attribute. Retain source
construction and apply only after choosing the pose. No destructive modifier apply
or project-file save was needed. Final shapes remain distinct Objects for editing.

## Pressure and internal springs: read, not certified

Internal springs extend surface behavior toward volumetric soft-body-like objects.
Length zero means no creation-length limit; opposite-normal checking and group
weights affect connections. Pressure can be negative; holes may leak pressure and
generate drift/propulsion. Excluding nonmanifold faces with groups is documented,
not independently validated. Target Volume zero removes volume-dependent pressure
changes. Pressure Scale is ambient pressure (kPa); Fluid Density is kg/litre and
adds a hydrostatic gradient, with negative values modeling buoyancy. The contained
fluid is not actually simulated and volume is not automatically preserved.
The source's suggested density/size/scale estimate is not our calibrated preset.
Pressure, closed cushions/balloons, internal springs and real fluid behavior remain
for later work; this batch's flat open sheet cannot certify them.

Evidence: `evidence/drape_rna_5_2_0.json`, `drape_probe_5_2_0.json`,
`drape_renders_5_2_0.json`, `drape_final_state_5_2_0.json`, plus the initial-render
issue record. Six final Cycles CPU renders, 480x400, four threads, fixed 32 samples,
seed 0, CPU OIDN/AgX. No timing/memory benchmark or real fabric calibration claimed.
Original Scene/file/three Objects/Linear Rec.709 were preserved; all owned research
objects, collections, meshes/materials/images/node groups and temporary caches removed.
