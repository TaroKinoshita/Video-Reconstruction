# Blender 5.2 manual: the basics that matter for building scenes in code

Read once at the start; for anything else, look the page up for the task at hand:
`python -I -X utf8 scripts/knowledge/manual.py find "$K/manual" WORDS` then `... show "$K/manual" PAGE`.
The manual describes the interface; option names map to bpy properties (check with `dir()` if unsure).
Pages read for these notes (2026-12-05): mesh structure, normals, modifiers (intro, bevel, subdivision, solidify,
weighted normal, array, mirror, boolean, displace), transforms, origin, collections, linked duplicates,
Principled BSDF, noise, Voronoi, texture coordinates, displacement, bevel node, lights, world,
colour management (views), cameras, geometry-node instances, reducing noise.

## Shape
- Keep the base mesh simple and editable; add detail with the modifier stack (non-destructive). Order matters, top to bottom:
  mirror before subdivision, bevel before weighted normal. Do not apply modifiers unless needed (editability is a project rule).
- Hard objects (furniture, doors, frames): Bevel modifier, with explicit `offset_type` and a suitable edge selection.
  Millimetre widths and 2-3 segments are craft heuristics (inference), not universal manual prescriptions.
  Try `harden_normals=True` and inspect the render before adding Weighted Normal. In the 5.2.0 box comparison,
  a following Weighted Normal gave no obvious additional benefit. If using Bevel face strength, enable
  Weighted Normal's `use_face_influence`; `keep_sharp` alone does not read those strengths.
- Soft or organic objects: Subdivision Surface. It rounds everything: hold edges with extra loops or edge creases.
  Viewport level at or below render level. Inconsistent face orientation can stop smooth subdivision: recalculate it.
  This does not reset custom split normals; diagnose those separately (Editing Normals: Recalculate).
- Thin things (cloth, paper, leaves, walls from a plane): Solidify. Its thickness follows local coordinates:
  with non-uniform object scale the thickness differs per side. Put the size into the mesh, keep object scale 1.
  Zero thickness still creates coincident geometry. Only Rim differs between Simple and Complex.
  Even Thickness is approximate, not a guarantee. See `research/MODIFIERS_READING.md` and `research/BATCH_02A.md`.
- Symmetric things: model half, Mirror modifier (axis through the object origin; or a mirror object).
  Clipping is an Edit Mode constraint, not a substitute for Merge or correct seam placement.
- Repeats: distinguish native `ARRAY` (legacy) from the installed official Array Geometry Nodes asset (`NODES`).
  The new asset has Line/Circle/Curve/Transform and randomization; it is not configured through ArrayModifier fields.
  In tested 5.2.0, use `getattr(modifier.properties.inputs, interface_socket.identifier).value`; direct modifier ID-property
  writes failed. Resolve actual names/types/identifiers, including duplicate Randomize Scale labels. See `research/CONSTRUCTION_READING.md`.
  Owner scale changed world spacing in both tested implementations. For independently editable books/chairs, use a suitable
  separate-object representation: Realize Instances creates geometry, not separate scene objects. Inspect instance output in QC.
- Holes and cut-outs: Boolean. Well-oriented closed solids are the reliable starting point; general nonmanifold results are not
  guaranteed. Manifold has the documented/tested Difference-with-plane exception. Actual solver enum: `FLOAT`, `EXACT`, `MANIFOLD`.
  Exact supports difficult overlaps; Manifold is documented as usually fastest on compatible geometry, not benchmarked here.
  Exact `material_mode` distinguishes Index mapping and Transfer. Hide helper cutters from renders deliberately; Wire display alone
  did not hide the solid cutter in the camera image. Keep the operand editable instead of deleting its data.
- Surface relief: Displace samples a Texture datablock, not a shader Noise node. Put sufficient density before displacement;
  a dense modifier afterward cannot recover unsampled relief. No texture evaluates white, so it can move the whole surface.
  Validate `vertex_group` after direct API renames; the tested stale name removed the intended mask.
  Bump changes shading normals; use actual displacement where silhouette/contact requires it. Material displacement is a separate
  path: inspected `material.displacement_method` defaults to `BUMP`. Selected true/Both and adaptive geometry renders are now
  checked on 5.2.0 Cycles CPU: a known plane's shading-position Z moved as expected, while Bump left it unchanged.
  Object-space displacement scales with the owner; World-space ignores owner scale for the offset, not the original mesh transform.
  Viewport mesh evaluation does not certify render-time shader displacement. See `research/DISPLACEMENT_READING.md`.
- Rounded panels: distinguish Simple (density) from Catmull-Clark (shape smoothing). Support topology retained the test box's
  footprint; an unsupported cage shrank. Screw uses radians in Python and separate `steps`/`render_steps`; smooth shading does
  not round a polygonal silhouette. Skin radii/root flags need explicit restoration if its modifier is removed.
- Cables: classic curve path resolution differs from bevel section resolution. Native Fill Caps can look closed while evaluated
  cap vertices remain separate. The official Curve to Tube node-group asset (`NODES`) is another path; a native node identifier
  inferred from its title did not exist in the tested runtime. See `research/SURFACE_READING.md` and the five surface cards.
- 07A adds direct built-in GN Curve to Mesh controls: stored radius .5 alone (Scale=1) did not change section;
  explicit Radius -> Scale produced the intended half-sized section. Keep field links with the recipe.
- Taper Override/Multiply/Add differ. The tested ascending-X graphs varied radius, while descending order stayed
  constant despite the source's instruction; inspect endpoint response rather than copying that advice blindly.
- Custom bevel profile uses local XY; pi/2 tilt swapped the test rectangle's widths. An evaluated profile modifier
  translation was ignored by the legacy bevel, as documented. See `research/CURVE_SWEEP_READING.md` and three cards.
- 07B separates evaluated source resolution from output sampling. Count=13 on a tested Bezier path moved by
  up to .03147 m between source resolutions 2/32. A Length=.35 m target on a 1.2 m line gave .4 m intervals.
- Stored/interpolated control tangents were not equivalent to direct sampled tangents. The sampled Rotation
  aligned prototype local Z with Tangent and X with Normal; omitting it preserved positions but not alignment.
  Normal method and tilt control roll. See `research/CURVE_FRAMES_READING.md` and its two cards for limits.
- 07C checks a straight per-spline interval policy: capture floor(L/d), Trim Length to N*d, then Count=N+1.
  The .35 m fixture spacing held within 2e-6 m while omitting the tail; global Curve Length gave wrong
  per-spline spacing. This is not arbitrary analytic curved arc or animated identity certification.
- Actual cyclic-square Trim produced an open section despite the source warning. Opening first changed
  length/factor meaning; Endpoint Selection selected first/last cyclic controls too. Reverse/Trim order matters.
  Profile reversal preserved positions but flipped signed volume. See `research/CURVE_TRIM_READING.md`.
- 07D separates bend radius from profile thickness. Poly Fillet Count controls path silhouette; Bezier mode
  did not convert POLY input, while actual Bezier input responded to evaluation resolution.
- Limit Radius removed a tested backtracking connector but left a zero edge/render seam; a smaller feasible
  radius removed both selected defects. Inspect output clearance, not just the checkbox.
- Equivalent Position/Offset handles matched; wrong offsets overshot despite correct endpoints. Arc Resolution
  counted points rather than the source's stated edges in tested open cases. See `research/CURVE_BENDS_READING.md`.
- 07E distinguishes Join Geometry from endpoint welding. A tested mesh All-merge bridge yielded one POLY path;
  Connected mode/one-side selection did not join loose components. A degree-three mesh split into three splines.
- Auto handle edits changed both sides to ALIGN and moved the opposite side; Vector left became FREE while
  right stayed VECTOR. Hidden Position default assignment differed from an explicit vector-field link.
  Preserve source controls, prop separation, attributes and ordering. See `research/CURVE_JOIN_READING.md`.
- 07F separates point path_id, path_order and persistent sample_id. Points to Curves needed an explicit
  point cloud and Group ID/Weight; sorting alone still connected groups. Input permutation changed spline
  numbers, while stored IDs remained associated with points. Old-source index sampling after sorting
  mismatched five of six IDs. See `research/POINT_PATH_READING.md` and its single compact card.

## Objects and organisation
- Object origin = where the object is and what it turns around. Put it where it makes sense to edit
  (a chair at the floor centre, a door at its hinge). Location/rotation/scale are the editable handles; keep scale 1.
- Same part several times (table legs, wheels, glasses): linked duplicates share one mesh (`obj.data` shared),
  each with its own transform. One edit changes all; still separate objects.
- Collections only organise (no transform). Group by role (structure, furniture, props, lights, people).
  A collection can be excluded per view layer, made a holdout, or "indirect only" (lights the scene, not seen).
- Many copies of small things: instances (geometry nodes Instance on Points, or collection instances).
  Geometry is stored and processed once per unique mesh; realize only when each copy must differ.
  Realization still does not create separate object transforms. A zero-vertex evaluated mesh can have visible instance output;
  inspect dependency-graph instances as well. Linked Actions can drive separate objects to equal animated transforms.

## Material (Principled BSDF, based on OpenPBR)
- Inputs used most: Base Color, Roughness (0 mirror .. 1 matte), Metallic (0 or 1), IOR (1.5 glass),
  Subsurface Weight (skin, wax, milk; Random Walk (Skin) for skin in Cycles), Transmission Weight (glass, liquid),
  Coat (varnish, lacquer, car paint), Sheen (cloth fuzz, dust), Emission Color/Strength, Thin Wall (paper, leaves, curtains).
- For broadly reflecting opaque/diffuse surfaces, the noise guide suggests avoiding near-1 color components and trying 0.8 or below.
  This is not a universal shader-color cap: pure-white Transparent/Glass has a documented role in untinted transmission.
  Gray Transparent attenuates straight-through light; it is not the same as a bounded absorbing glass interior.
- Noise texture: Detail = octaves; texture Roughness is distinct from Principled Roughness. The manual's integer-grid
  example (Scale 1, Detail 0, Distortion 0) produces constant 0.5; do not generalize this to every fractal type/configuration.
  Inspect coordinate/scale alignment; offset or change scale, or consider White Noise for discrete per-object values.
  The 0-1 range requires the appropriate noise type/settings (normalized fBM in the tested material).
  Slightly tilted planes show banding: rotate the coordinates by an odd angle.
- Voronoi: cells (stones, tiles, hammered metal); Distance to Edge gives grout lines.
  Feature changes active outputs: N-Sphere Radius exposes Radius, not active Distance. Check socket activation, not just existence.
  Generated normalizes each bounding box; identity-scale Object coordinates retained similar cell spacing on different-width meshes
  in the 5.2.0 comparison. A 2D XY pattern ignores Z and stretches onto vertical sides. Bump joints do not create geometric gaps
  or separate editable tiles. See `research/MATERIAL_READING.md` and `research/cards/cell_surface.md`.
- Metallic selects a material model; Roughness controls reflection spread. A rough metal is not the same as a rough dielectric.
  Coat Roughness/Normal are separate from base Roughness/Normal; matched spheres verified a smoother coat on a rough base.
  Object Info Color can drive a shared material from each separate object's `obj.color`. Random through a bounded ramp also
  varied five linked objects, but persistence across renames/rebuilds was not tested. See `research/MATERIAL_PITFALLS.md`.
- Glass: choose a complete transmission/reflection model and distinguish a bounded solid from a Thin Wall sheet and straight-through
  Transparent BSDF. A plane with a thick dielectric is not an entry/exit solid. A low Cycles `transmission_bounces` limit made the
  test glass black; `transparent_max_bounces` is a different control. Absorption belongs on Material Output Volume with proper bounds.
  EEVEE Thickness is an approximation: unlinked default 0 still uses the documented automatic fallback; explicitly linking zero is
  different. Only API state was checked for EEVEE. See `research/GLASS_READING.md` and the four glass/transparency cards.
- Fabric surfaces: Principled Sheen Weight/Roughness/Tint control a reflection layer; they do not create fibers, folds or hems.
  Translucent BSDF gives diffuse transmission, unlike straight-through Transparent. The backlit mixed-sheet experiment is a static
  analytic shape, not a Cloth simulation or calibrated material. See `research/CLOTH_NORMAL_READING.md`.
- RGB normal maps need deliberate Non-Color interpretation, matching OpenGL/DirectX convention, and the same UV layer for image sampling
  and tangent derivation. Actual 5.2 properties include `NormalMap.space`, `.convention`, `.base`, `.uv_map`. The normal tests altered
  highlights while leaving the mesh at four vertices/one face. Fix silhouette geometry separately; don't use strength to hide encoding errors.
- Texture coordinates: Generated (0-1 over the undeformed bounding box), Object (stays with the object; good for
  procedural wood and stone), UV (needs a UV map), Window/Camera for screen-space effects.
- Bevel shader node rounds edges in shading only, Cycles only, about 20% slower: prefer the Bevel modifier.

## Light
- Point (bulb), Spot (cone; Blend softens the cone edge, not the shadow), Area (window, screen, tube; size affects shadow softness),
  Sun (direction only, location ignored). Compare apparent source extent and distance, not size alone.
- Explicitly record `light.normalize`: True keeps total output consistent when size changes; False makes larger emitters
  emit more at the same numeric energy. The 5.2.0 size/normalization render confirmed this distinction.
- With Normalize enabled, power is radiant watts, not bulb electrical watts: candle 0.05 W, 800 lm LED 2.1 W, 1000 lm bulb 2.9 W,
  PAR38 flood 4 W (area disk), fluorescent tube 4.5 W (area rectangle), car headlight 22 W.
  Sun strength: clear 1000, cloudy 500, overcast 200, moon 0.001 (W/m2). Then set exposure, as a camera would.
- Light colour: use Temperature (Kelvin). At equal power green looks brightest, blue darkest.
- World: background colour, sky or HDRI (Environment Texture node). A world volume blocks the sun and world light:
  for fog put a volume in a box around the scene.
  World illumination and camera-visible background can be separated with a deliberate Is Camera Ray branch; that is an art control,
  not surrounding editable set geometry. Rotating the tested environment moved shadows/reflections. Disabling
  `world.cycles.use_shadows` removed contact shadows and made unchanged objects appear floating.
  Current tested Sky enum is `MULTIPLE_SCATTERING`; sun angle properties take radians and aerosols use `aerosol_density`.
  Keep exposure separate from sky power. See `research/WORLD_READING.md` and the three environment/sky/sampling cards.
- Daylight interiors: portals can help sample environment light through openings, but cost more per render and are not
  a universally faster or brighter emitting window. Benchmark for the scene; portal performance is not yet validated here.
- Detailed wood/Area-light reading, verified 5.2 socket names, and render limits: `research/WOOD_LIGHT_READING.md`.

## Camera and picture
- Focal length vs field of view; to match a measured camera set sensor fit and sensor width together with the lens.
  Include output and pixel aspect. In the 480 × 400 HORIZONTAL-fit probe, `camera.angle_y` alone differed from the rendered
  vertical FOV; use actual view_frame/native projection. A lens/distance change can match one depth plane but alter near/far proportions.
- Lens shift moves the frame without tilting: verticals stay vertical (architecture). Rotating the camera tilts them.
  This assumes an already level camera: shift preserves the current orientation and cannot remove arbitrary existing convergence.
- Clip start/end bound what is visible directly; keep a sensible range.
- Depth of field: focus object or distance, f-stop (lower = more blur).
  Focus Object overrides manual distance; record the active mechanism rather than a stale numeric distance value alone.
- Colour management: view AgX for realistic renders (Filmic is deprecated), Standard when the look must stay as authored,
  Khronos PBR Neutral to keep base colours faithful. False Color view checks exposure. Exposure is in stops.
  Neutral's source color-fidelity goal has specific well-exposed product/gray-lighting conditions; it is not guaranteed by its name.
  Exposure scales before the view; Gamma is additional correction afterward. Linear EXR and encoded PNG bytes are different data.
  The one-render chart verified view/exposure exports without changing source linear samples. Record the full color pipeline;
  don't repaint materials to compensate for a view mismatch. See `research/CAMERA_COLOR_READING.md` and the three camera/color cards.

## Render quality (Cycles)
- Difficult rare bright paths can cause noise. Path budgets must distinguish diffuse, glossy, transmission and Transparent steps.
  No-caustics, Filter Glossy and clamping change the image as well as noise; benchmark accuracy/convergence rather than stacking them blindly.
  Low clamps can remove intended highlights. Zero disables clamping; indirect-only clamping can preserve direct highlights better.
  Current material emission sampling is `material.cycles.emission_sampling` (NONE/AUTO/FRONT/BACK/FRONT_BACK), not a universal old MIS checkbox.
  Weak emitters may waste sampling effort, but the best choice depends on their contribution. Denoising cannot restore omitted light paths.
- World sampling uses `world.cycles.sampling_method` (NONE/AUTOMATIC/MANUAL) and a separate importance-map resolution.
  A matched 16-sample, seed-0, undenoised fixture looked less coarsely noisy with Manual than None; this is not a universal speed claim.
  Scene Light Tree, adaptive ray sampling, denoising and adaptive geometry subdivision are distinct mechanisms.
  Record sample cap, `use_adaptive_sampling`, threshold/minimum and denoising together. Threshold/minimum zero can mean automatic,
  not zero noise/work. CPU Guiding, Light Tree optimization, EEVEE and repeated-seed convergence remain untested here.

## For level of detail (LOD)
- Subdivision viewport/render levels, bevel segments and array counts are the knobs that scale detail with importance.
- Cycles adaptive subdivision supports PIXEL targets or OBJECT edge length via Subsurf `use_adaptive_subdivision`,
  `adaptive_space`, `adaptive_pixel_size`, `adaptive_object_edge_length`. The manual requires/recommends OBJECT for instances.
  Scene `dicing_rate` multiplies the target; `max_subdivisions` caps refinement; offscreen rate affects shadows/reflections.
  Selected modes were rendered, but instances, animation and memory/time were not tested. No old `cycles.feature_set` exists here.
  Adaptive geometry and adaptive ray sampling are different. See `research/cards/adaptive_subdivision.md`.

## Object identity, assemblies and editable reuse
- Separate Object transforms do not imply independent mesh/material edits. `obj.copy()` shares mesh;
  copy `obj.data` explicitly when independent geometry is required. Mesh copies can still share materials.
- Collections organize membership without a transform relationship. Unlinking the last scene membership
  removes an Object from that scene, not necessarily from `bpy.data.objects`.
- Ordinary keep-world parenting needs explicit matrix/inverse handling. Nonuniform parent scale with child
  rotation can create shear: unparenting and restoring `matrix_world` did not preserve exact shape in our probe.
- Put a door's origin on its hinge before opening; compensate unique mesh coordinates to preserve closed placement.
- Make Instances Real with explicit parent/hierarchy flags preserved a tested simple local assembly's matrices
  and appearance, but meshes remained shared. Realization and data independence are separate checks.
- These are local static 5.2.0 probes and selected Cycles CPU renders, not library/animation/recursive certification.
  See `research/LAYOUT_READING.md`, `research/LAYOUT_PITFALLS.md` and the three corresponding cards.

## Geometry-node placement, identity and output
- Random Value uses ID or falls back to Index. Establish identity before deletions, or store the required field
  values before changing topology. A shared field node is evaluated in each consumer's geometry/domain context.
  Five survivors kept exact values with pre-deletion IDs; all five changed under Index fallback in the local probe.
- Distribute Points needs faces. Random has no minimum spacing; Poisson controls centers, not full object collisions.
  In this runtime Poisson uses Density Max and Density Factor, while Density is the active Random socket.
- False Local Space in Rotate/Scale Instances means modifier-owner coordinates; it is not automatically world space.
- Realize Instances node produced one owner mesh, not separate scene Objects. Make Instances Real created Objects
  but retained the active GN output in the tested setup: explicitly stop the generator to avoid duplicate geometry.
  Then copy required meshes for independent editing. The local repair produced 24 unique prop meshes at matched matrices.
- These are fixed-input 5.2.0 local/static probes and selected Cycles CPU renders. Upstream semantic identity,
  topology/version changes, arbitrary slopes, libraries/animation and performance remain pending.
  See `research/SCATTER_READING.md`, `research/SCATTER_PITFALLS.md` and the three corresponding cards.

## Actual Cloth simulation and editable static poses
- Cloth pinning uses a vertex group referenced by `settings.vertex_group_mass`; full-weight edge pins stayed fixed
  in the local probe. The support Object alone does not provide that constraint.
- Cloth participation and a separate mesh COLLISION modifier are both needed for the tested table contact.
  Collision distance is not display thickness. All 08A self-collision was off; tight folds/garments remain pending.
- Evaluate sequential positive frames from cache start. A 1→24 jump flagged an inexact/skip cache and differed from
  the sequential pose. Mass is per vertex, so changing mesh density with fixed vertex mass changes the mass model.
- Memory caching/bake-from-cache worked with an unsaved file; disk/persistence need separate handling. Free Bake
  cleared protected state without instantly emptying memory info. Recalculate deliberately after input changes.
- Explicitly align render scene/View Layer/frame context: scene-argument-only rendering showed the initial pose in
  the first trials; the corrected context produced the simulated pose. Baked and outdated can both be true.
- Extracting a mesh from the evaluated pose before display modifiers gave an independently editable static Object.
  Selected vertex and final render comparisons matched exactly; this does not retain future dynamics/rig behavior.
- See `research/DRAPE_READING.md`, `research/DRAPE_PITFALLS.md` and three actual Cloth/cache cards. Earlier analytic
  sheen/normal cloth fixtures are different evidence, not prior simulation tests.
- 08B adds actual self-contact in one connected folded strip: regular On kept selected upper-region samples
  above the pinned lower plane; Off/all-excluded ended below it. Wide distance strongly lifted/crumpled the fold.
  Joint low time/collision budgets produced 13 known-plane edge intersections, while isolated lower-budget
  controls did not at the sampled frame. These partial checks are not a general collision certificate.
- Physics pin/exclusion weights are independent roles, not necessarily a bone-weight partition. Direct Python
  changed a locked group's weight; zero membership and absence differed. The tested Cloth pin reference followed
  a rename, but consumer references still need readback. See `research/SELF_CONTACT_READING.md` and its two cards.
- 08C adds a known closed, seam-pinned zero-gravity cushion shell. Pressure changed bulge/shape but did not exactly
  conserve signed volume; increasing force did not make every displacement monotonic at the sampled frame.
  Pair `use_pressure_volume` with `target_volume`: changing the stored target in automatic mode had no effect.
  A custom measured initial target did not exactly reproduce solver-auto shape, despite similar signed volume.
- Internal springs with eligible length altered response; a short creation limit matched the no-spring control.
  Check length/normal/diversion eligibility before increasing stiffness; actual spring counts were not measured.
  These are raw pre-display measurements, not calibrated foam/fluid/contact behavior. See `research/CUSHION_READING.md`.
- 09A checks local library data boundaries: Append can preserve Mesh/Material sharing; reuse-enabled imports
  kept these shared despite distinct Collections/Objects. Mesh copying alone did not isolate Materials.
- Local Collection-instance owners and override Objects can move while their Meshes remain linked.
  Actual Edit Mode entry failed despite a successful operator poll; Object-only locality does not certify
  independent geometry editing. See `research/LIBRARY_READING.md` and its two cards; persistence remains pending.
- 09B separately checks saved-file persistence in fresh background processes. Ordinary Append retained geometry
  but lost external PNG pixels with originals absent; explicit image.pack() plus save retained both.
  Low-level load(link=True, pack=True) retained noneditable linked-packed geometry, not external image bytes.
- A transform override retained its complete location array after source changes; missing source left the
  override Object with a missing zero-vertex Mesh. Inspect usable dependencies, not Object existence alone.
- Catalog UUID/preferred import metadata persisted; Browser catalog display/save/merge remains untested.
  See `research/CATALOG_PACKING_READING.md` and its two cards for scope and packing checks.
