# Surface construction close reading — Blender 5.2

Date: 2026-12-05. Whole articles and every supplied figure were read for the
15 pages listed in the ledger's 03B entries. Subdivision Surface was reread;
its six figures were already reviewed in 02A. This record paraphrases the
source. Documentation review, RNA inspection, evaluated geometry and rendered
appearance are separate evidence levels. Unchecked links remain unchecked.

## Subdivision Surface: density and shape are different decisions

Source: `modeling/modifiers/generate/subdivision_surface.html`.

- Simple increases density without Catmull-Clark rounding. Catmull-Clark changes
  shape; support loops/creases can retain intended edges. More levels alone do
  not preserve a box's dimensions or make unsuitable topology suitable.
- Viewport and render levels are separate. All this batch's ordinary Subsurf
  specimens explicitly use level 2 for both; displacement density uses Simple 5.
- In the original 1.4 × 0.9 × 0.8 box probe, Simple retained bounds and volume
  about 1.008; Catmull-Clark reduced volume to about 0.309. A separate 56-vertex,
  54-quad supported cage retained the bounds and volume about 0.998. The cage
  has support coordinates 0.08 from each edge: diagnostic construction, not a
  manual rule for every panel. This compares different source topologies.
- Smooth shading is separate from geometric subdivision. The diagnostic box
  deliberately retains flat polygon shading, making surface sampling visible.
- The runtime exposes `use_adaptive_subdivision`, `adaptive_space`,
  `adaptive_pixel_size`, `adaptive_object_edge_length` on the Subsurf modifier.
  Inspect current RNA rather than assuming old object-level Cycles properties.
  Adaptive subdivision, camera dependence, instance behavior, memory/performance
  and production settings were not exercised here; retain the earlier limits.

## Displace and common modifier options

Sources: `modeling/modifiers/deform/displace.html`,
`modeling/modifiers/common_options.html`.

- Displace samples a Texture datablock and moves existing vertices. A material's
  ShaderNodeTexNoise is a different system; it is not assigned to `.texture`.
- With no texture, the documented white value 1 is used. It is not a disabled
  modifier. The Z-axis probe with strength 0.4 and midlevel 0.5 moved all four
  points +0.2; midlevel 1 moved none; strength -0.4 moved them -0.2.
- Basic scalar offset is `(texture_value - mid_level) * strength`, modulated by
  a valid group weight. Direction and coordinate space still determine where
  the offset goes. Tested direction Z, local texture coordinates, identity scale.
- Direction options include Normal, Custom Normal, X/Y/Z and RGB to XYZ. Axis
  local/global choices, custom normals and color-vector displacement were read
  and RNA-inspected, not demonstrated with arbitrary transforms in this batch.
- Texture coordinates can be Local, Global, Object or UV. An Object reference
  changes sampling as the target moves relative to it; parent appropriately if
  the field must follow. Documentation says missing reference/UV falls back to
  Local. Vertex UV selection uses the first encountered face's UV, so seams
  need scrutiny. These coordinate corner cases remain runtime-pending.
- A vertex group masks intensity; inversion reverses its influence. The manual
  warns that renaming can break the name reference. Direct API rename confirmed
  it: group became RenamedMask while `modifier.vertex_group` stayed Mask. The
  tested missing name displaced all four vertices, instead of only two. Setting
  the field to the new group name restored the intended mask. No claim is made
  about every interactive rename path or other modifiers' reference handling.
- The Clouds slab compares four source vertices with Simple level 5 either
  before or after Displace. Both dense outputs contain 1,089 vertices and 1,024
  faces, but only subdivision before displacement samples the field densely.
  Before: Z range [-0.111752, 0.085694]; after: [-0.044278, 0.015059].
- Render-only presentation adds identical Solidify thickness 0.1 after the
  stack, then independently rests each specimen's evaluated minimum on the
  floor. This is not a comparison of absolute height or one continuous surface.
  No smoothing is added to hide the sampling. Numbers are diagnostic choices.

## Legacy texture datablocks are still relevant to modifiers

Sources: `render/materials/legacy_textures/introduction.html`,
`render/materials/legacy_textures/types/clouds.html`, `.../types/blend.html`.

- The procedural legacy field is evaluated in 3D; the documentation warns that
  these textures lack filtering. Old material-UI terminology on the introduction
  page must not be copied as current shader-node API instructions.
- Noise Basis changes the pattern, not merely its seed. All ten source swatches
  were inspected: Blender Original, original/improved Perlin, Cell Noise,
  Voronoi F1/F2/F3/F4, F2-F1 and Crackle. Their visible structures differ.
- Nabla concerns derivative sampling; it is not a universal relief-height knob.
- Clouds exposes basis, soft/hard noise, grayscale/color, Size and Depth.
  Actual code uses `bpy.data.textures.new(name,'CLOUDS')`, `noise_scale=0.4`,
  `noise_depth=2`, assigned to `DisplaceModifier.texture`. Those are illustrative
  local-field settings, not physical stone size or equivalents of shader Noise.
- Blend offers linear and nonlinear progressions and orientation; it is useful
  as a controlled field, not evidence that every gradient should be a material.
  This page and its panel were read; no Blend runtime example was constructed.
  The source enumerates Linear, Quadratic, Easing, Diagonal, Spherical,
  Quadratic Sphere and Radial. Horizontal/Vertical rotates progression by a
  quarter turn. Its Stencil/Mapping/No RGB prose uses legacy material concepts;
  do not invent equivalent current node properties from those labels.

## Material displacement and the Displacement shader node

Sources: `render/materials/components/displacement.html`,
`render/shader_nodes/displacement/displacement.html`.

- Bump changes shading normals; true displacement moves the rendered surface;
  the combined method can use both scales. Fine geometry is required for true
  shape detail. A node connection alone does not establish true displacement.
- Runtime RNA confirms `material.displacement_method` with `BUMP`,
  `DISPLACEMENT`, `BOTH`, plus `max_vertex_displacement`. The default inspected
  method is BUMP. Explicitly choose the method when implementing a recipe.
- ShaderNodeDisplacement accepts Height, Midlevel, Scale and optional Normal;
  its space property distinguishes object/world behavior. Connect its output
  to Material Output Displacement. Do not feed a scalar height directly into a
  normal socket and call that geometric displacement.
- For image-based true displacement the manual recommends adequate precision
  (16/32-bit); cubic interpolation can reduce visible stepping. These are source
  recommendations, not new image-format or performance experiments here.
- The documented Cycles limitation concerning unique displacement per instance
  remains untested. The example image compares silhouette effects, but the
  example's older UI labels are not a substitute for the actual runtime schema.
- This batch renders modifier displacement, not shader true displacement.
  Prior wood tests exercised Bump shading. Adaptive/true material displacement,
  alternate-engine support and instance behavior require a later Cycles batch.

## Screw: an editable radial profile

Source: `modeling/modifiers/generate/screw.html`.

- Align a connected profile consistently relative to the intended rotation axis;
  the alignment illustration matters. Revolving a misaligned profile produces
  a different solid, not a normal problem that smoothing will repair.
- Axis, Angle, Screw offset, Iterations, viewport Steps and Render Steps are
  separate controls. Python `angle` is radians: this closed revolution uses
  `2 * math.pi`, zero screw_offset, one iteration and Z axis.
- Axis Object may establish axis/position; Object Screw derives pitch from it.
  These object-reference modes, partial turns, helices and multiple iterations
  were read, not tested. No universal spring recipe is claimed.
- Merge applies at the axis with zero screw offset; threshold must be appropriate
  to scale. The original 13-point XZ profile includes outer wall, lip, inner wall
  and two axis endpoints at different Z, forming actual vessel wall thickness.
  With 48 steps and merge: 530 vertices, zero boundary/nonmanifold edges.
  Without merge: 624 vertices, 96 boundary edges despite the same visible bounds.
- `use_normal_calculate` orders connected edges; Flip reverses orientation.
  Smooth Shading controls generated shading and does not increase silhouette
  resolution. The 8-step silhouette is visibly faceted even with smooth shading;
  48 steps is rounder at this camera, not proof it is enough for every closeup.
- Stretch UVs maps existing UV coordinates over 0–1; UV production/stretching
  on the lathed specimen has not been validated. Generated smooth shading does
  not preserve the source's per-face smooth/flat choices, according to the page.
- No Boolean, imported vessel, or external reference mesh was used.

## Skin: graph, radii, roots and data lifetime

Sources: `modeling/modifiers/generate/skin.html`,
`modeling/meshes/editing/mesh/transform/skin_resize.html`.

- Skin builds a surface from an edge graph; the source describes input faces as
  ignored. Radius is per vertex with two components, so a branch need not have
  a circular section. Skin alone produces a faceted base; Subsurf can round it.
- The instance API is `mesh.skin_vertices[0].data[i].radius`, `.use_root` and
  `.use_loose`. A preliminary `hasattr(bpy.types.Mesh,'skin_vertices')` returned
  false even though real mesh instances expose the RNA collection. Do not infer
  removal of an API solely from that class lookup.
- Choose a root for each connected component; roots affect output orientation.
  Loose marking changes junction treatment. Branch smoothing and symmetry
  influence generated topology; symmetry is not a Mirror operation.
- The positive-X chain with X symmetry enabled remained entirely at X=0.45–0.55.
  It did not create an opposite branch. This does not characterize all junctions.
- The original eight-vertex branch has one explicit root and XY radii 0.18 down
  to 0.04. Raw output: 88 vertices/90 faces; Skin then Subsurf 2: 1,410/1,408.
  Both had no boundary/nonmanifold edges in this specimen. Subdivision rounded
  tips and reduced bulk; it did not demonstrate production-quality plant anatomy.
- Removing the Skin modifier in the direct API probe removed its skin layer
  (zero layers), and re-adding did not preserve the custom radii. This agrees
  with Skin Resize's warning. Rebuild saved radii/root flags intentionally.
  Final subdivision probes restore the same radii after that lifetime test.
- Create Armature is a separate operation with side effects: adds an armature,
  groups and an Armature modifier after Skin, changing editing context. It was
  deliberately not invoked. Rigging, animation and difficult junctions pending.

## Classic curve geometry and structure

Sources: `modeling/curves/properties/geometry.html`, `.../shape.html`,
`modeling/curves/structure.html`.

- Poly segments are straight. Bezier handle modes Free/Aligned/Vector/Automatic
  control tangents; NURBS uses rational weights. Handle theme colors are not API
  identifiers. NURBS shape weight and soft-body goal weight serve different jobs.
- 2D constrains the curve to local XY and supports planar fill; 3D allows spatial
  paths and twist controls. A filled cyclic outline, a swept tube and a ribbon
  are different constructions. Geometry examples include half/open profiles.
- `resolution_u` samples the path; `render_resolution_u=0` uses the viewport
  setting. `bevel_resolution` controls cross-section refinement. Increasing one
  does not necessarily fix facets controlled by the other. The curved comparison
  holds path settings at 12 and compares native profile resolution 0 versus 3.
- `bevel_depth` and each control point's radius both affect cross section.
  Straight probe with depth 0.08 and radius 1 spans X ±0.08; radius 2 spans ±0.16.
  The sampled circular profile's Y extremum differs slightly from the ideal radius.
- `fill_mode='FULL'` selects a full cross section; it does not imply welded end
  closure. `use_fill_caps=True` adds end faces. The evaluated native straight tube
  had 40 vertices/26 faces and 40 boundary edges because caps used separate vertices.
  Diagnostic weld at 1e-5 on a temporary BMesh reduced it to 20 vertices and zero
  nonmanifold edges. This is not a blanket recommendation to weld nearby props.
- Custom bevel curves should lie in local XY; their modifiers are ignored per
  source. Profile mode repeats/mirrors a profile quarter and presets depend on
  profile resolution. Extrude adds another geometric dimension, not merely radius.
- Taper Object is a graph, with Override/Multiply/Add interactions with point
  radius. Map Taper relates the graph to the generated portion. The three mode
  images were inspected; exact arbitrary taper evaluation is runtime-pending.
- Bevel Start/End factors have Resolution/Segments/Spline mapping semantics,
  not interchangeable meanings of physical length. The source's tilt example
  demonstrates cross-section rotation. Twist, partial sweeps, custom profiles,
  taper, 2D holes, NURBS and deformation options remain documentation-only here.

## Curve to Tube: official node asset

Sources: `modeling/modifiers/generate/curve_to_tube.html`,
`modeling/geometry_nodes/generate/curve_to_tube.html`.

- The actual implementation is the installed official `Curve to Tube` node
  group assigned to a NODES modifier. Attempting to create a native
  `GeometryNodeCurveToTube` node failed as undefined in this runtime. Its page
  title/image name is not sufficient evidence for a built-in node-type identifier.
- Load only that node group from the installed Geometry Nodes Essentials blend;
  no sample geometry or third-party asset is appended. Record library hash.
- Assign inputs through the actual typed `modifier.properties.inputs` wrapper,
  resolving interface inputs by name and socket type. This is the same verified
  5.2.0 API used for Array; do not assume old modifier ID properties work.
- Scale interacts with curve radius. Profile offers Round or Custom, Object or
  Geometry input, profile resolution and smooth shading. Resampling offers
  Evaluated/Auto/Count/Length with corresponding controls. Preserve the editable
  source path rather than destructively converting it for every adjustment.
- Caps has Flat/Round/Custom, start/end object or geometry inputs, resolution,
  smooth/merge/alignment and extrapolated-radius controls. Runtime includes a
  separate Caps Resolution input: inspect the asset instead of deriving all cap
  tessellation from the prose's profile-resolution description.
- UV Map has enable/name, U/V parameter choices Length/Factor/Index and curve
  radius handling. UV continuity, custom profiles/caps and material propagation
  on complex graphs are pending; the source notes are not runtime guarantees.
  Factor is normalized 0–1 along path/profile; Length follows physical path
  length/circumference; Index uses sample indices. Flat caps are n-gons, Round
  caps use a half-circle shape; Smooth changes the body/cap transition.
- The straight Scale 0.08, 16-profile, Count 32, flat-cap probe produced 512
  vertices/498 faces with zero boundary edges; disabling Caps left 32 boundary
  edges. Unlike the native capped specimen, this result was already welded.
- Native bevel depth is zero before the tested Tube asset. Combining pre-existing
  native bevel/extrusion with this asset is not validated. Duplicate cap input
  labels require socket-type-aware resolution, even though only flat caps are
  exercised here. Scene units can change UI display of the same Scale value.

## Evidence and limits

RNA and asset interface: `evidence/surface_rna_5_2_0.json`.
Final passing numeric probes: `evidence/surface_probe_5_2_0.json`.
Thirteen sequential Cycles CPU renders: `evidence/surface_renders_5_2_0.json`.
All four original comparison sheets and ten source noise swatches were visually
inspected. Tiny renders assess controlled mechanisms, not film reconstruction
quality, production settings, arbitrary topology, timings or memory scaling.
Signed volume from an open/nonmanifold mesh is not physical volume. The inherited
helper's curve instance records do not count independent editable scene props.
