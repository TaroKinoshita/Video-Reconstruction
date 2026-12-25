# Modifier pitfalls, checks, and proposed mechanisms

## Pitfalls

| ID | Trigger / symptom | Repair or decision | Source / evidence |
|---|---|---|---|
| M01 | Solidify has different world thickness by direction | Put intended static dimensions into source geometry; inspect effective object/parent transforms before any repair | Solidify / Thickness; scale probe and front/rear renders |
| M02 | "Clear scale" changes the reconstructed object's size | Use deliberate application/baking when appearance must be preserved; consider shared data, children, rigs, constraints | Apply / Transforms; Clear / Clear Scale; documented, not a hierarchy repair test |
| M03 | Zero thickness leaves doubled vertices/faces | Disable/remove the modifier deliberately when no shell is wanted; do not treat zero as a topology bypass | Solidify / Factor note; zero-thickness geometry probe |
| M04 | Only Rim unexpectedly leaves a cap or removes the whole sheet | Branch on Simple versus Complex semantics; use regular rim fill for a closed sheet | Solidify / Only Rim; geometry probe and rendered comparison |
| M05 | Inner/rim material changes on faces with different source slots | Compute a relative offset per intended source material scheme; check slot bounds | Solidify / Material Offset; three-slot geometry probe |
| M06 | Setting Keep Sharp does not activate face-strength weighting | Set Bevel face strength and following Weighted Normal `use_face_influence=True` when that strategy is intended | Bevel / Face Strength; Weighted Normal / Face Influence; RNA and evaluated geometry |
| M07 | Recalculate normals does not remove a custom-normal shading artifact | Diagnose face orientation and corner custom normals separately; reset/rebuild custom normals only when appropriate | Editing Normals / Recalculate and Reset Vectors; documentation only |
| M08 | Smooth shading leaves a visibly angular silhouette | Add sufficient geometry where required; smoothing changes normals, not silhouette | Shading / Shade Smooth; manual's flat/smooth figures |
| M09 | "More subdivision" rounds furniture into the wrong shape | Add deliberate support loops/creases or use another modeling approach; do not increase levels as a generic fix | Subdivision Surface / Control; manual's support-loop figures |
| M10 | Adaptive displacement changes between alternate views or instances | Evaluate Object-space adaptation for instances; validate every delivery camera | Subdivision Surface / Adaptive Subdivision / Limitations; documented, runtime test pending |
| M11 | Applying a later modifier changes a carefully constructed stack | Preserve nondestructive evaluation or apply in a deliberately checked sequence; decide single-user behavior | Modifiers Introduction / Apply warning; documentation only |
| M12 | A screenshot's value or UI label is treated as a universal API/default | Verify RNA and actual object settings in the target runtime; retain version-specific evidence | Older layouts in supplied figures; schema inspection |

## Render-based questions

Each question is a yes/no question. Fix every relevant "no", then render again.
Some failure causes need geometry/setting inspection; pixels alone cannot prove
the underlying cause or certify manifold topology.

1. Do hard-object edges catch a plausible highlight without looking oversized?
   If no: check width interpretation, edge size, clamping, lighting/reflections,
   roughness, and delivery resolution. Avoid increasing segments first.
2. Do intended planar faces appear planar in both the front and alternate view?
   If no: inspect face shading, sharp groups, custom normals, and Bevel normals;
   add Weighted Normal only if it resolves the observed artifact.
3. Do rounded silhouettes stay smooth enough at the intended image size?
   If no: increase relevant bevel segments or source geometry locally; a normal
   modifier cannot repair a faceted outline.
4. Do horizontal and vertical panel boundaries have the intended thickness?
   If no: inspect effective scale, normals, corner topology, and Solidify mode.
5. Are both faces and the boundary of the intended closed sheet present?
   If no: inspect Only Rim, Fill, face orientation, and zero-thickness/weight cases.
6. Are shell and rim materials on the intended surfaces across mixed-material faces?
   If no: inspect relative source indices, offsets, slot bounds, and face orientation.
7. Does the back/side view preserve the intended shape and thickness?
   If no: fix actual geometry; do not conceal the problem with the source camera.
8. Does a lower-importance object retain its required silhouette and closure?
   If no: restore the geometry that matters before removing more detail.

## Reusable mechanism proposals

These are proposals, not implemented MCP features or proven quality improvements.

- **Scale-aware construction:** create physical dimensions directly in mesh data
  for new static panels. For existing linked/rigged/parented objects, report the
  transform dependency before choosing a repair; do not automatically clear scale.
- **Conditional normal strategy:** first render Bevel with suitable shading and
  Harden Normals; compare an optional Weighted Normal version only when broad
  faces show a problem. Keep the simpler version when no useful improvement is visible.
- **Shell contract:** distinguish a closed sheet, a one-sided surface, and a rim
  as desired outputs. Validate the appropriate generated geometry as well as
  front/rear renders. A label such as "Only Rim" cannot define the contract alone.
- **Projected-detail budget:** choose segments from visible curvature at all
  intended cameras, preserving physical dimensions and closure. Production
  thresholds require later testing; this batch does not prescribe universal LOD counts.

## Scope

Sources are the original manual pages referenced in `MODIFIERS_READING.md` and
`PREREQUISITES_READING.md`. Probe evidence and image paths are recorded in
`evidence/modifier_probe_5_2_0.json` and `evidence/modifier_renders_5_2_0.json`.
These are first entries for deliverables B/C/D, not their complete final versions.
