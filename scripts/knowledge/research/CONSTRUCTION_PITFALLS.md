# Construction pitfalls, visual questions, and mechanism proposals

## Pitfalls

| ID | Trigger / symptom | Response | Evidence scope |
|---|---|---|---|
| C01 | Mirror uses the wrong center or reflects the wrong portion | Inspect origin, reference-object axes, selected axes and source side before adding detail | Mirror/Object Origin; external-plane numeric probe |
| C02 | Clipping is enabled but the seam remains split | Distinguish Edit Mode constraints from Merge and existing out-of-range vertices | Numeric seam probes and rendered gap |
| C03 | Merge tolerance is treated as one-sided plane distance | Compare mirrored-pair distance under the tested transform conditions; do not silently double the tolerance | Identity-scale three-distance probe |
| C04 | New Array code uses native ArrayModifier fields | Distinguish native legacy `ARRAY` from the official `NODES` asset and inspect its real interface | Installed asset/RNA inspection and render cases |
| C05 | GN input ID-property write fails in 5.2.0 | Resolve interface sockets and assign the typed wrapper's `.value`; inspect mode on reused modifiers | Direct old-write failure and Count=9 successful geometry probe |
| C06 | Duplicate input labels select the wrong control | Resolve by name plus socket type/identifier; reject ambiguity | Asset's two Randomize Scale controls |
| C07 | A supposedly constant world spacing grows after object scale | Inspect owner/local transforms and representation; construct intended source dimensions at unit scale for new static parts | New/legacy scale probes |
| C08 | Mesh-only QC reports instanced geometry missing | Inspect dependency-graph instance output; an empty mesh component can still render visible copies | Four-instance probe / five-copy rendered Line |
| C09 | Realize Instances is assumed to make independently editable props | Use a validated scene-object representation when semantic copies need individual transforms | Instance documentation; one-owner procedural assembly |
| C10 | Legacy extra offset or cap position is unexpected | Inspect additive Relative/Constant components and the one-step-before/after cap rule | Translation-sum and cap probes |
| C11 | Boolean hole appears filled despite valid evaluated geometry | Check helper cutter's render visibility; Wire is a viewport display choice | Visible-cutter versus hidden-cutter renders |
| C12 | Boolean cutter colors unexpectedly recolor the interior | Distinguish `INDEX` from `TRANSFER`, evaluated slot lists from original mesh slots | Exact material probe and front/rear images |
| C13 | Manifold solver is applied to an arbitrary open operand | Respect compatible topology and the specific Difference-with-plane exception | Documentation and one-plane probe, not general open-mesh validation |
| C14 | Old `FAST` solver spelling is copied into current code | Inspect enum; the observed identifiers are `FLOAT`, `EXACT`, `MANIFOLD` | 5.2.0 Boolean RNA schema |
| C15 | Appended official research groups survive cleanup | Track loaded groups/dependencies and their Fake Users; remove only owned unused research data | Initial inspection cleanup correction; final scoped cleanup |
| C16 | A caption is trusted without inspecting its actual image | Flag the supplied legacy Fractal image showing a Snap To panel; do not use it as geometry evidence | Original image viewed and hashed |

## Render-based questions and repairs

1. Is the intended symmetry seam continuous without doubling or a crack?
   If no, inspect plane placement, source side, pair distance, Merge and overlap.
2. Are repeat count, spacing, and orientation consistent with the intended scene?
   If no, inspect implementation, offset/count methods, bounds, and owner scale.
3. Do repeated parts have plausible clearance/contact instead of unintended overlaps?
   If no, reduce/restrict randomization or fix base dimensions/spacing; a seed is not a collision solver.
4. Is the intended opening visibly open from the opposite side too?
   If no, inspect cutter depth, hidden helpers, geometry, and other blocking objects.
5. Are curved boundaries smooth enough at the intended delivery view?
   If no, adjust real cutter/source geometry, not just normal smoothing.
6. Are the opening's side faces assigned the intended material?
   If no, inspect source slots and Index/Transfer semantics.

Image checks cannot establish per-object editability or watertight topology.
Separately inspect the scene-object structure, instance representation, and mesh
data. In particular, zero nonmanifold edges on a zero-vertex mesh is not a solid
validity certificate when the visible geometry resides in instances.

## Reusable mechanism proposals

These are proposals, not new production endpoints or film-scene quality results.

- **Version/implementation adapter:** detect native versus asset Array and the
  supported GN input API; resolve interface names/types and reject unrecognized
  capabilities rather than silently substituting a legacy workflow.
- **Representation contract:** identify which repeated semantic parts require
  independent object transforms, shared mesh edits, or instance-only rendering.
  Choose that representation before counting geometry or realizing copies.
- **Transform-aware construction:** construct new static parts at intended
  dimensions with identity scale; preserve existing human edits/locked transforms
  instead of automatically applying or clearing every object's scale.
- **Seam and operand preflight:** distinguish source topology, symmetry plane,
  merging, and Boolean solver compatibility. Keep explicit exceptions narrow.
- **Dual validation:** inspect visible geometry from multiple views and separately
  inspect structural/editability contracts; neither vertex counts nor a single
  source-camera render establishes the other.
- **Scoped asset ownership:** record official asset provenance and temporary
  groups before/after loading; preserve existing groups and avoid a global purge.

Sources and exact limits are retained in `CONSTRUCTION_READING.md` and the ledger.
