# Modifier reading notes — first pass

Status after Batch 02A: full text and all 21 figures reviewed for the two pages
below; relevant prerequisites and selected front/rear renders are recorded in
`PREREQUISITES_READING.md` and `BATCH_02A.md`. Advanced API/corner cases remain open.
These are detailed research notes; short recipes are under `cards/`.
Unless explicitly labeled otherwise, statements below summarize the supplied
manual, with source sections indicated. API names were inspected in Blender
5.2.0 LTS. Only selected assignments and behaviors have been tested.

Source paths below are relative to the supplied manual root. A page/section
reference distinguishes documented behavior from the probe's narrow observations.

## Bevel Modifier

Source: `modeling/modifiers/generate/bevel.html`.
SHA-256: `9c7af968933392f81c7e002fe588bd3b4989cac53703fc5e127f4f5ef1ee9439`.

### Purpose, selection, and dimensions

- The modifier is the nondestructive counterpart of Edit Mode's Bevel operation.
  It changes actual geometry; this page does not justify substituting a shader
  effect where a silhouette or editability requirement calls for geometry.
- Options / Affect: `affect='VERTICES'` rounds vertex neighborhoods without
  beveling whole edges; `EDGES` bevels edges and builds their intersections.
- Options / Width Type: `offset_type` distinguishes `OFFSET`, `WIDTH`, `DEPTH`,
  `PERCENT`, and `ABSOLUTE`. The same numeric value does not mean the same shape.
  Offset measures from the original edge to a new edge; Width spans the new
  boundary edges; Depth measures perpendicularly from the original edge to the
  new bevel face. Absolute differs from Offset at non-right-angle arrangements.
- Figure reviewed: the width-method diagram explicitly shows the three different
  measurement directions. Never record a recipe as only "width = 2 mm" without
  specifying its width interpretation. The 2 mm example here is an inference,
  not a dimension prescribed by this page.
- RNA distinguishes `width` from `width_pct`; Percent-mode code must account for
  that separate property. Enum existence was checked; Percent geometry is pending.
- Options / Segments: `segments` controls loops across the bevel surface.
  More segments are a geometric complexity choice, not a guarantee of better
  visible detail at a given camera distance (inference; later LOD validation).
- Options / Limit Method: `NONE`, `ANGLE`, `WEIGHT`, `VGROUP`. Angle avoids smooth
  regions according to the angle criterion; `angle_limit` uses radians in RNA.
  The manual's verbal angle convention should be checked on known dihedral angles
  before converting arbitrary imported crease rules into a threshold.
- Weight uses a chosen attribute. Defaults are `bevel_weight_edge` or
  `bevel_weight_vert` (`edge_weight` / `vertex_weight`). Attributes from earlier
  modifiers may be used even if not listed from the original mesh. Domain and
  type mismatches are interpolated automatically; they are not necessarily errors.
- Vertex Group selection requires both endpoints of an edge to belong to the
  group. Zero weight means no bevel. `invert_vertex_group` reverses influence.

### Profiles and intersections

- Profile / Superellipse: `profile` changes concavity/convexity; it has no effect
  with fewer than two segments. RNA describes 0.5 as round. This is a documented
  parameter meaning, not a production radius recommendation.
- Profile / Custom Profile: `profile_type='CUSTOM'` uses `custom_profile`.
  The curve starts at the lower right and ends at the upper left of its widget.
  Its shape is sampled using the segment count.
- Support Loops and Steps presets depend on segment count; changing that count
  requires reapplying the preset. Low segment counts cannot faithfully sample an
  arbitrarily complicated custom profile.
- Profile / Sampling: control points get samples first, then remaining samples
  are distributed. Straight-edge sampling is optional. The page recommends at
  least as many segments as control points, not a fixed universal segment count.
- Geometry / Miter Inner/Outer: Sharp introduces no extra edge vertices; Patch
  introduces nearby vertices; Arc joins nearby vertices with an arc.
  `miter_outer`: `MITER_SHARP`, `MITER_PATCH`, `MITER_ARC`.
  `miter_inner`: only `MITER_SHARP`, `MITER_ARC` in the inspected RNA.
  Do not assume every UI label can be assigned to both properties.
- `spread` controls non-sharp inner miter spacing. The manual's Miter Shape
  control remains active with miters; mapping every custom-profile UI control to
  writable curve properties is pending.
- Geometry / Intersections: `vmesh_method='ADJ'` is the API identifier for the
  UI's Grid Fill; `CUTOFF` creates cutoff faces. Custom profiles do not continue
  through a Grid Fill intersection exactly as the regular profile does.
  A three-way cutoff can omit the center face when inner vertices coincide;
  original vertex normals influence cutoff direction.
- Geometry / Clamp Overlap limits widths to prevent nearby overlaps. A requested
  width may therefore be reduced locally (inference from that behavior).
- Geometry / Loop Slide prioritizes sliding along unbeveled neighboring edges;
  turning `loop_slide` off may produce more even widths. Check the actual result.

### Shading and materials

- Shading / Harden Normals: `harden_normals` adjusts bevel-face normals to meet
  surrounding faces without changing those surrounding normals. A `custom_normal`
  attribute is created when needed. This attribute was observed in the probe.
  Appearance and smooth/flat face combinations still require visual testing.
- Mark Seam and Mark Sharp propagate seam/sharp-edge marking through bevels;
  `mark_seam` and `mark_sharp` are not substitutes for shading verification.
- Material Index: `material=-1` selects the nearest original face material;
  nonnegative values select a slot for bevel faces. This is different from
  Solidify's material-offset semantics.
- Face Strength is for a subsequent Weighted Normal modifier with
  `use_face_influence=True`. `FSTR_NEW` assigns medium strength to new edge faces
  and weak to new vertex faces; `FSTR_AFFECTED` also makes neighboring original
  faces strong; `FSTR_ALL` makes all remaining original faces strong too.
  `keep_sharp=True` alone does not activate Face Influence.

## Solidify Modifier

Source: `modeling/modifiers/generate/solidify.html`.
SHA-256: `8f3a2a8d1662c3ef29a81d48e322e57fe25c162e78206141673f6f14a43877dc`.

### Algorithm and boundary handling

- Purpose: give a mesh surface depth/thickness while retaining the base surface.
- Options / Mode: UI Simple maps to `solidify_mode='EXTRUDE'`; UI Complex maps
  to `NON_MANIFOLD`. Do not assign strings `SIMPLE` or `COMPLEX` to that property.
- Simple cannot handle edges with more than two adjacent faces, or a boundary
  whose neighboring normals fail to point in a consistent general direction.
  Recalculate inconsistent normals; a one-sided surface may need Complex instead.
- Complex handles nonmanifold cases and constructs manifold output, but costs
  more computation. Prefer Simple when its prerequisites are satisfied.
  Manifold output does not imply exact wall thickness or no visually bad result.
- Complex thickness mode (`nonmanifold_thickness_mode`): Fixed is analogous to
  Simple without Even Thickness; Even compensates at corners but can fail at
  vertices involving more than three faces; Constraints seeks an optimal solution
  and has a stated guarantee only up to three faces.
- Complex boundary mode (`nonmanifold_boundary_mode`): None leaves it unchanged;
  Round directs opening boundaries inward; Flat makes planar openings flat.
- Complex transfers original edge creases dynamically for downstream Subdivision.
  Its missing crease UI controls are intentional, not evidence that crease data
  cannot survive this mode.
- Figures reviewed: complex thickness comparison and clamp comparison. The former
  illustrates a successful Constraints example; it does not override the explicit
  limitations section that disclaims perfect results for every mesh.

### Thickness, groups, and rim

- Thickness is evaluated in local coordinates. Nonuniform object scale changes
  world-space thickness by direction. Applying or clearing scale is the manual's
  remedy; applying and clearing have different consequences for object appearance.
  Read the linked transform pages before choosing a remedy in a production tool.
- `offset` ranges from -1 to 1; zero centers the shell on the source surface.
  Inside/outside depends on face normals, not on camera direction.
- Simple Even Thickness (`use_even_offset`) and High Quality Normals
  (`use_quality_normals`) are optional, potentially slower approximations.
- Complex merge threshold merges degenerate geometry within the specified
  distance (`nonmanifold_merge_threshold`); its scene-scale implications need
  validation before choosing an automatic tolerance.
- Rim Fill (`use_rim`) builds connecting edge loops and faces. Disabling it can
  save work but may leave a shell unsuitable for a closed-object requirement.
- Only Rim (`use_rim_only`) differs by algorithm: Simple keeps the extruded
  surface and rim; Complex keeps only the rim. Verified on a single quad:
  Simple 5 faces, Complex 4. This is not a universal face-count formula.
- Vertex Group weights multiply thickness; absent membership is treated as zero.
  `invert_vertex_group` reverses the weights.
- Factor (`thickness_vertex_group`) sets the zero-weight floor: at 0, zero weight
  has zero thickness; at 0.5 it has half thickness; at 1 weights are ignored.
  A parameter named "Factor" must not be interpreted as the group's direct weight.
- Complex Flat Faces (`use_flat_faces`) uses each face's minimum vertex weight
  to keep new faces parallel to originals, with extra computation cost.
- A zero-thickness vertex is still solidified, potentially creating coincident
  geometry. Verified with zero global thickness: 8 vertices / 4 unique positions.

### Normals, materials, edge data, and limitations

- Flip Normals (`use_flip_normals`) reverses both the inner and outer surfaces.
- Material Offset (`material_offset`) is relative to each source face's material
  index and clamps to the available slots. Rim has a separate relative offset
  (`material_offset_rim`). Verified with three slots and source index 1.
- Inner, Outer, and Rim crease values (`edge_crease_inner`, `edge_crease_outer`,
  `edge_crease_rim`) are Simple-mode controls.
- Bevel Convex (`bevel_convex`) adds bevel weight to outside edges, enabling
  downstream weighted bevel selection rather than requiring arbitrary edge IDs.
- Thickness Clamp (`thickness_clamp`, documented range 0–2) limits offsets based
  on the shortest adjacent edge. Angle Clamp (`use_thickness_angle_clamp`) also
  considers angles. These controls can change the intended thickness locally.
- Shell and Rim output vertex groups identify generated geometry for subsequent
  modifiers (`shell_vertex_group`, `rim_vertex_group`). They describe vertex
  membership, not separate editable objects.
- Known Limitations / Even Thickness: final wall thickness is approximate and
  topology-dependent, especially where more than three faces meet. Complex with
  Constraints is the best stated option, but is still not universally exact.

## Existing-note reconciliation and remaining work

- Existing Solidify scale advice is supported, but needs the zero-thickness,
  mode-dependent rim, relative-material, and thickness-approximation caveats.
- Existing Bevel → Weighted Normal guidance needs a distinction between
  `keep_sharp` and `use_face_influence` when using face strength. This is not a
  finding that every beveled object needs an additional normal modifier.
- Neither page prescribes the existing Guide's universal 2–8 mm bevel range or
  a universally optimal 2–3 segment choice. Treat those as craft heuristics and
  label them as inference until justified for a specific object/LOD/view.
- Batch 02A corrected the existing notes with conditional Weighted Normal use,
  separate face-orientation/custom-normal diagnosis, Solidify caveats, and the
  distinction between craft heuristics and manual requirements.
- Pending: custom-profile UI/API mapping, non-right-angle threshold behavior,
  weighted attributes/domains, and irregular topology. The diagnostic render
  findings are limited to the cases recorded in `BATCH_02A.md`; they do not prove
  better reconstruction quality on film scenes.
