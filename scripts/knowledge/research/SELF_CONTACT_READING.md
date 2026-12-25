# Cloth self-contact and role-specific vertex groups

Batch 08B, 2026-12-06 JST. Four new entire-text articles plus a whole-text Cloth
Collisions revisit. All 18 image occurrences inspected (16 unique rasters), with
no SVGs. Earlier records are retained; rereading Collisions adds no article count.

## Reading boundary

New pages under `modeling/meshes/properties/vertex_groups/`:
`introduction.html`, `vertex_groups.html`, `assigning_vertex_group.html` and
`vertex_weights.html`. Revisited `physics/cloth/settings/collisions.html` from 08A.
The new pages explain membership/weights, creation/deletion, UI assignment and
selection behavior, group locks, filtered weight views and normalization/copy.
No linked regression blend, character or outside asset was downloaded.

The Assign/Select operations are additive in membership/selection: they do not
implicitly clear existing members/other selection. This is different from the
numeric meaning of Python `VertexGroup.add(..., 'REPLACE')`; our direct calls set
specified weights explicitly. A vertex can belong to several groups. Deleting
a group removes assignments, not mesh vertices. Copying groups to another mesh
requires matching indices; visually similar topology is not sufficient evidence.

The Vertex Weights article distinguishes bone-deform weights, which typically
sum to one, from other uses. Do not normalize unrelated physics pin/exclusion
groups together as if they were a bone-influence partition. The panel's Paste
Weight is not the clipboard Copy operation; Normalize/Copy respect the current
filter and lock state. Active-vertex UI display is not a complete mesh audit.
Screenshots include older-looking Object Data controls; they were inspected for
concepts, not treated as proof of the current UI layout or Python behavior.
The Panel page's Remove from All Groups entry says “even locked” yet also says
unavailable for locked groups. That internally ambiguous operator wording was not
resolved by a UI/operator test; our direct Python add result has its own scope.

## One connected folded-strip fixture

This is one Cloth mesh, not two Cloth Objects colliding with each other. A lower
horizontal panel is fully pinned at Z=.6 m; a semicircular fold of radius .12 m
connects it to the upper return panel at Z=.84 m. Both panels span approximately
1.4 x .8 m. The strip has 333 vertices/288 quads, unit object transform and explicit
METRIC scale_length=1. There are no external physics collider Objects. Object
collision participation is false, isolating the tested self-contact mechanism.

Gravity is (0,0,-9.81), 24 fps, frames 1..36 evaluated sequentially. Angular
bending, mass .02 per vertex, bending stiffness .05 and other spring/damping values
are original fixture controls in `manual_selfcontact.py`, not calibrated fabric
parameters. The lower 135 vertices have pin weight 1. Quality is normally 8 time
steps and 8 collision iterations; self friction 5 and impulse clamp 0 (disabled).
There is no pressure, dynamic rest mesh, sewing, character or moving pin.

## Independent diagnostics and what they do not prove

Raw upper vertices inside X=[-.6,.6], Y=[-.3,.3] are sampled relative to the fixed
lower plane Z=.6. We record signed vertical gaps and count values below -.001 m.
The sampled population changes when the sheet moves; these are conditional
subsets, not matched-vertex clearance statistics or closest-surface distances.

A separate check intersects upper grid edges with the known lower plane and
counts hits strictly inside its rectangle, excluding borders. These are specific
upper-edge/lower-panel intersections. They are **not** a general all-triangle
self-intersection detector, continuous-time collision proof or clearance test.
Zero edge hits alone is insufficient: the no-self-contact flap ends entirely below
the lower panel and therefore has no final crossing edge in this test.

All lower pinned vertices stayed fixed exactly. At frame 36:

| Self setting | Time steps / collision iterations | Distance m | Conditional samples | Minimum signed vertical gap m | Samples below plane | Interior edge hits |
|---|---:|---:|---:|---:|---:|---:|
| Off | 8 / 8 | .015 inactive | 93 | -.44267 | 93 | 0 |
| On | 8 / 8 | .015 | 82 | .02709 | 0 | 0 |
| On, wide | 8 / 8 | .060 | 23 | .18710 | 0 | 0 |
| On, both budgets low | 2 / 1 | .015 | 79 | -.01527 | 4 | 13 |
| On, steps only low | 2 / 8 | .015 | 74 | .02923 | 0 | 0 |
| On, iterations only low | 8 / 1 | .015 | 81 | .02789 | 0 | 0 |
| On, all faces excluded | 8 / 8 | .015 | 93 | -.44267 | 93 | 0 |

The regular On setup kept this sampled upper region above the lower plane. Low
steps and low iterations separately did not produce sampled failures at this
frame, while lowering both did. Do not conclude that any one tested number is a
universal safe minimum, or infer a universal monotonic ranking from these controls.
The two single-budget controls are numeric only; they were not separately rendered.

Wide distance caused strong lifting/crumpling and left fewer samples in the
measurement footprint. The conditional mean rose from about .06425 to .45954 m,
but it is not a matched-population average. The matched overview pair confirms
the gross shape change. Distance is a solver/contact scale, not desired geometric
fabric thickness, and its interaction with fold/mesh spacing matters. Exact cause
of every wrinkle/instability was not isolated; no literal two-times-distance law
or pressure interpretation is claimed.

A repeat of the regular On simulation matched every final vertex exactly in this
runtime. Full-weight exclusion on all vertices gave an exact final vertex match
to the Off result. Thus a self-contact enable flag alone does not establish that
the intended regions participate. Partial triangle exclusions, zero exclusion
weights, friction/clamp sweeps and other topologies remain untested.

## Vertex-group data-API probes

- One vertex had weights 1 in two independent groups, with sum 2. This was
  accepted; unrelated physics masks are not automatically normalized.
- Adding a membership with weight zero returned 0 through `group.weight(index)`.
  Removing that membership made the lookup raise RuntimeError. Membership at
  zero and absence are distinct data states; their effect is consumer-specific.
  No zero-weight self-exclusion behavior is inferred from this data-only probe.
- Deleting a group left all three mesh vertices intact.
- With `lock_weight=True`, direct Python `group.add(..., .25, 'REPLACE')` still
  changed the stored weight to .25 without error. The manual's locked UI behavior
  is not an enforcement boundary for arbitrary generated Python operations.
- In this Cloth pin-reference probe, renaming the group updated
  `settings.vertex_group_mass` automatically. We still explicitly assigned/read
  back the final name. This is not a guarantee for every modifier, operator or
  historical string-based reference; preserve earlier feature-specific evidence.

The collision RNA exposes `vertex_group_self_collisions` and
`vertex_group_object_collisions` separately and describes excluding triangles
whose vertices are all in the group. Full-mesh exclusion was exercised; the exact
partial-face/zero-weight rules are still documentation-only here. Pin group and
exclusion group have different roles even when the same vertices belong to both.

## Visual evidence and rendering boundary

Eight final Cycles CPU renders: four ordinary oblique controls, two side views,
and a matched regular/wide overview pair. Source simulated poses were extracted
as evaluated static meshes before rendering, with .003 m Solidify for display,
no display Subsurf and explicit scene/View Layer context. This keeps the raw
simulation diagnostic distinct from display thickness/smoothing. Two material
colors identify lower/upper regions of the same connected mesh.

Four final comparison sheets were inspected. The side view makes small overlap
hard to judge reliably; numerical edge checks detected 13 crossings in the joint
low-budget case despite its superficially plausible rendered fold. Images alone
cannot certify no self-contact failure. The first wide oblique framing clipped
the lifted fold; that one trial is retained/excluded and replaced by a matched
overview pair showing the complete result. Nine physical renderer invocations,
eight final diagnostic images in this batch.

Evidence: `evidence/selfcontact_rna_5_2_0.json`, `selfcontact_probe_5_2_0.json`,
`selfcontact_renders_5_2_0.json`, `selfcontact_final_state_5_2_0.json` and the framing
trial record. New code reuses unchanged owned-scene, Cloth sampling/evaluation
and static extraction helpers. No timing/memory/convergence, garment/animation,
cross-version identity or production contact certificate is claimed. Original
Scene/file/three Objects/Linear Rec.709 were preserved with all owned data removed.
