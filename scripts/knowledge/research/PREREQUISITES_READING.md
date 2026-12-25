# Modifier prerequisites and related-page reading

Date: 2026-12-05. Full article text was read for all pages listed below. Figure
coverage and unresolved advanced API questions are tracked separately in the
ledger; text reading alone does not imply a complete page review.

## Transforms: Apply and Clear

Sources: `scene_layout/object/editing/apply.html`,
`scene_layout/object/editing/clear.html`.

- Applying transforms transfers them into object data, resets object channels,
  and normally preserves the base object's appearance. Modifier, constraint, and
  parenting results can nevertheless change because they depend on those channels.
- Clearing scale resets it to `(1, 1, 1)` without baking it into the mesh. It can
  resize the object. Do not interchange Apply Scale and Clear Scale in an
  automatic thickness repair.
- Apply Location moves the origin to world zero; it is inappropriate as an
  indiscriminate fix for a door whose hinge must remain its editing pivot.
- Shared object data must be made single-user before applying transforms. A
  direct mesh-coordinate bake also requires deciding whether shared users should
  change; copying data can intentionally break a linked-edit relationship.
- Applying transforms to an armature does not update pose locations, animation
  curves, or constraints. Prefer settling transforms before rigging/animation;
  never use the static-panel remedy blindly on measured characters.
- Apply Properties can adjust curve radii, font size, and envelopes. Corrective
  Flip Normals addresses negative scale. Their Python operator properties have
  not yet been verified in this research; do not invent API names.
- Transform-to-delta operations preserve channels for later animation but do not
  establish that all effective transforms affecting thickness have disappeared.
  Reset Values controls whether the primary channels are cleared. Animated
  Transform to Deltas moves animation, whereas Visual Transform captures the
  evaluated constraint result. These are distinct operations.
- Visual Geometry as Mesh freezes evaluated geometry and changes editability;
  it is not the default solution for this project.
- Visual Geometry to Objects preserves the original and shared geometry, but
  currently drops per-instance attributes. Make Instances Real instead removes
  direct instancing and can create very many objects; recursive hierarchy
  preservation has limitations. These are later library/instancing research topics.
- Parent Inverse application is another distinct operation; do not clear child
  origins merely to normalize scale. Clear Origin can move a child to its parent.
- Clear Delta is separate from resetting primary transforms.
- Documentation discrepancy: Apply / Options / Scale says the equivalent value
  is zero, while the introductory explanation correctly says one. This appears
  to be a wording error; code must use identity scale one. No evidence supports
  treating zero scale as the applied state.

## Mesh structure, orientation, and custom normals

Sources: `modeling/meshes/structure.html`,
`modeling/meshes/editing/mesh/normals.html`.

- An origin is an object editing pivot, not a mesh vertex. Edges without faces
  do not provide a rendered surface. Triangles are planar; arbitrary quads/ngons
  need not be. Quads suit subdivision/deformation but are not an unconditional
  requirement for every static background prop.
- Smooth shading interpolates normals; it does not round a silhouette or add
  geometry. A smooth fan groups neighboring face corners through smooth edges.
  Custom split normals are stored as a `custom_normal` face-corner attribute.
- Free normals are object-space direction vectors independent of fan topology;
  they do not automatically update during deformation. Do not substitute them
  for deformation-aware normals on moving people merely for performance.
- Simplify can disable custom split normal computation. A missing shading effect
  may be a render setting, not a failed modifier assignment.
- The page's limited importer claim concerns its listed importers; no broader
  current import-format conclusion has been independently verified here.
- Loops stop at poles because continuation is ambiguous. Crease/detail generators
  must not assume a selected edge loop traverses an entire arbitrary mesh.
- Editing Normals / Flip and Recalculate change face orientation but explicitly
  do not change custom split normals. Recalculate does not require a closed volume.
- Corner selection matters: vertex/edge selection includes neighboring corners;
  combined face selection can restrict affected corners. Code targeting vertices
  cannot automatically be assumed to target the intended custom-normal subset.
- Set from Faces averages selected face directions; Keep Sharp can preserve
  corners on sharp edges. Point to Target has invert/alignment/interpolation modes;
  it is not equivalent to recalculating outward orientation.
- Merge applies smooth shading and clears sharp marks for selected regions.
  Split applies flat shading and sharp marks. Both also change custom normals.
  Avoid these operators when only face orientation was meant to change.
- Average respects sharp-separated groups. Face Area and Corner Angle weighting
  differ; threshold groups near-equal weights. Copy/Paste Vector can replace or
  offset a direction; Smooth Vectors blends neighboring normals; Reset Vectors
  returns selected corner normals to defaults. They solve different problems.
- Set Face Strength labels weak/medium/strong; those labels affect Weighted
  Normal only with Face Influence enabled. Default face strength is medium.

## Weighted Normal

Source: `modeling/modifiers/normals/weighted_normal.html`.

- Modes weight by face area, corner angle, or their product. The output changes
  per-corner custom normals, not mesh shape or silhouettes.
- Weight controls bias; Threshold rounds near-equal area/angle contributions.
  Do not infer the behavior solely from a UI label or increase both indiscriminately.
- The page describes weight 50 as uniform, while its mode description and the
  Editing Normals page describe a neutral area/angle-weighted average. RNA calls
  50 neutral. Interpret 50 as neutral bias, not proof that Face Area mode ignores
  face areas. A dedicated numeric weighting probe remains pending.
- Keep Sharp preserves sharp-separated normal groups but does not stop smoothing
  inside a group with multiple faces. Face Influence chooses stronger face labels
  over weaker ones; a strong face can dominate a mixed-strength corner.
- Vertex Group restricts affected vertices; inversion changes the selection.
- In the inspected renders, adding Weighted Normal after Harden Normals did not
  give an obvious improvement on this simple regular box. This does not establish
  redundancy on irregular topology, imported custom normals, or other materials.

## Modifier stack and subdivision

Sources: `modeling/modifiers/introduction.html`,
`modeling/modifiers/generate/subdivision_surface.html`.

- Modifiers evaluate top to bottom. Added modifiers start last; an asset/node
  modifier category does not change this ordering. Pin to Last constrains movement.
- Viewport visibility and render visibility are separate. On Cage displays moved
  edit positions while the editable source remains the original mesh; snapping
  and gizmos need not use that displayed cage.
- Applying a nonfirst modifier can ignore the intended stack order. Applying
  shared-data modifiers requires a single-user decision. Shape-key capture is
  limited to topology-preserving cases and currently meshes.
- Curves/text/surfaces ordinarily become mesh-like geometry before modifiers;
  Apply On Spline changes which representation receives the preceding stack.
- Catmull-Clark changes geometry and rounds it; Simple primarily increases
  resolution. For noncoplanar faces, even Simple may change the surface; the
  manual recommends triangulating when coplanar faces are required.
- Viewport and render subdivision levels are independent. High levels consume
  RAM/VRAM; viewport greater than render can hide a final-render regression.
- Limit Surface and Quality concern placement accuracy. Larger quality values
  do not guarantee visible improvement; crease accuracy can depend on quality.
- UV smoothing and geometric boundary smoothing are separate controls. Their
  corner/boundary options can change pattern continuity even if geometry looks good.
- Use Creases uses stored edge weights; Use Custom Normals interpolates existing
  custom normals. These are different sources of edge appearance.
- Support loops and crease weights retain intended shapes. The manual's cube
  comparison shows substantial shrinkage/rounding without support; this is why
  increasing subdivisions is not a generic repair for box-shaped furniture.
- Inconsistent neighboring face orientation can make affected regions subdivide
  as Simple. Recalculate/Flip face orientation is the relevant prerequisite fix;
  custom-normal editing alone is not the same operation.
- Adaptive subdivision is Cycles-only. Pixel-space adaptation is view-dependent;
  the page warns about multi-view inconsistencies and instancing based on the
  original object's position. Object-space adaptation is recommended for instances.
  This is important for alternate-view reconstruction, but its API/runtime behavior
  has not been tested yet. Do not mark adaptive subdivision validated by this batch.

## Shade Smooth, Shade Auto Smooth, and Shade Flat

Source: `scene_layout/object/editing/shading.html`.

- Smooth/Flat set face shading and can remove Smooth By Angle modifiers.
  Keep Sharp controls whether sharp-edge data is preserved.
- Shade Auto Smooth adds Smooth By Angle and pins it last. Thus invoking a
  convenience shading operator can alter a carefully ordered modifier stack.
  Its Blender 5.2 operator identifiers and the legacy Mesh API remain unverified
  in this batch; use directly verified polygon shading for the diagnostic renders.
- The illustrated silhouette remains faceted after smoothing. Adding mesh detail
  and changing normals must remain separate decisions in the knowledge cards.

## Cross-reference scope and source cautions

The Bevel Edit Mode operation page was read in full as related explanation, not
used to replace the nondestructive modifier workflow. It reinforces that width
can be a compromise across multiple selected edges and Loop Slide can change it.
Sample Even Lengths distributes points by profile arc length; Sample Straight
Edges controls straight vector-handle segments. Advanced profile API mapping
and preset construction remain pending.

Some illustrations in this 5.2 manual package show older interface layouts.
Their geometry examples remain useful, but a screenshot's controls/defaults are
not sufficient evidence for current Python identifiers. No linked external sample
`.blend` was downloaded or executed.
