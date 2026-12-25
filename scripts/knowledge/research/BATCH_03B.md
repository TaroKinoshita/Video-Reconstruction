# Batch 03B — Subdivision, displacement and editable swept surfaces

Date: 2026-12-05. Status: this bounded batch is complete. Overall research and
the production knowledge system remain in progress.

## Scope and evidence

- Fifteen additional whole articles and every supplied figure reviewed: Displace,
  Screw, Skin, Curve to Tube modifier/node, classic curve Geometry/Shape/Structure,
  Common Modifier Options, material displacement, Displacement shader node,
  legacy texture Introduction/Clouds/Blend and Skin Resize.
- Subdivision Surface reread; its figures were already reviewed in 02A.
- RNA inspected on live Blender 5.2.0 LTS; official Curve to Tube interface
  inspected and exercised through typed modifier inputs.
- Original numeric probes and 13 sequential Cycles CPU diagnostic renders
  (480 × 400, 32 samples, 4 threads, seed 0, AgX), all four comparison sheets
  visually inspected. These are comparison settings, not production presets.
- Five English recipe cards added: supported panel, displaced slab, lathed vessel,
  Skin branching base and cable/tube. Cumulative cards: 12, each within 30 lines.

## Findings that change generated code

1. Density after Displace does not recover the sampled field: both 1,089-vertex
   outputs have different height range and visible relief depending on order.
2. No Displace texture means white, not no effect. Strength 0.4/midlevel 0.5
   translated the four-vertex Z specimen +0.2; sign and midlevel checks agreed.
3. Direct API vertex-group rename left Displace's string reference stale. Its
   absent group then affected the entire specimen; assigning the new name fixed it.
4. Simple and Catmull-Clark are different shape decisions. Support topology kept
   the example's box footprint, whereas an unsupported cage became rounded/shrank.
5. Screw needs actual angular samples and a correctly aligned thick profile.
   Smooth shading did not conceal the 8-step silhouette. Merging axis endpoints
   closed the evaluated test solid; disabling it left 96 boundary edges.
6. Skin uses per-vertex radius/root data on mesh instances. Symmetry did not
   generate mirrored limbs. Removing Skin deleted custom radii, as the manual
   warns; a rebuild must explicitly restore them.
7. Native curve Fill Caps added visual end faces but left separate cap vertices
   in the evaluated straight specimen. A temporary diagnostic weld established
   that coincident boundaries caused those edges; visible closure is not manifold
   connectivity. This distinction corrected an initially failing assertion.
8. Curve to Tube is an official node-group asset in this runtime. A native node
   identifier guessed from the page title failed. Its tested flat caps were
   already connected, unlike the native curve specimen. Typed inputs work;
   duplicate cap labels require socket types when selecting them.

The initial exploratory assertion-disabled run is not counted as passing
verification. Its Skin deletion/re-add sequence also changed radii; the final
source restores those radii before the subdivision probe. Final probes passed
with assertions enabled. Failures/corrections are retained in the evidence.

## Preserved state and limits

The original live Scene/filepath and three objects were retained. No research
scene, object, mesh, curve, texture, material, node group, light, camera or world
remained after cleanup. Installed official assets were loaded as procedural node
groups only; no imported model was used. Source/library/PNG hashes are retained.

Material displacement and adaptive subdivision received reading/schema checks,
not true-displacement rendering. Coordinate fallback/UV seams, custom caps and
profiles, taper/twist, difficult Skin junctions, armatures, helical Screw modes,
performance and arbitrary topology remain pending. A single front view does not
establish interior vessel quality or endpoint visibility from every direction.

The original helper reports signed volume even on open meshes; those numbers
are not physical volume. Curve-generated self instance records are not a count
of separately editable scene objects. Per-prop editability remains a separate
production contract. No film reconstruction quality improvement is claimed.

## Deliverables and next checkpoint

`SURFACE_READING.md` retains detailed options/source distinctions;
`SURFACE_PITFALLS.md` includes failure triggers, yes/no questions with repairs and
clearly labeled unimplemented mechanism proposals. `reading_ledger.json` stores
individual hashes, reading/figure statuses and remaining checks.

Cumulative: **51 full-text articles, 48 text-and-figure reviews, 46 final original
renders and 12 cards**. Within the original 987 priority pages: **50 full-text
articles (5.07%)**, of which 47 include all figures. Extraction is 100%; a single
overall work-completion percentage would conflate these different stages.
See `PROGRESS.md` for the persistent count explanation.

Next: Batch 04A, material fundamentals (Principled and coordinates/Noise/Voronoi),
including earlier pending figures as relevant. True/adaptive shader displacement
continues later with Cycles. The separate Claude comparison stays paused.
