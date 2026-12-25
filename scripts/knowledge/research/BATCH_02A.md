# Batch 02A — Modifier reading, controlled renders, and first cards

Date: 2026-12-05. Status: modifier portion complete; the wood/Area-light portion
of the representative pilot remains for Batch 02B. Overall manual research is
still in progress.

## Reading coverage

- Bevel and Solidify: full text and all **21 figures** reviewed, including UI
  panels, width definitions, vertex-only examples, custom-profile orientation,
  miters, intersections, boundary modes, creases, and thickness clamping.
- Related articles read in full: Weighted Normal, Apply, Clear, Mesh Structure,
  Editing Normals, Subdivision Surface, Bevel operation, Modifiers Introduction,
  and object Shading.
- Together with the two main pages, that is **11 articles whose full text was
  read**. Nine also have all their figures reviewed. Mesh Structure and the
  Bevel operation still have figure review pending, explicitly tracked.
- Documentation review is separate from exhaustive API/geometry validation.
  An article can be fully read while some documented corner cases remain untested.

Details: `MODIFIERS_READING.md`, `PREREQUISITES_READING.md`, and
`reading_ledger.json`. Page hashes tie the ledger to the supplied manual.

## What was rendered and inspected

The original code in `src/vrecon/scene/manual_render.py` created isolated
temporary scenes through the connected Blender MCP. It rendered **13 PNGs**:

- Five front-view box cases: no bevel; one-segment flat bevel; three-segment
  smooth bevel; three-segment smooth bevel with Harden Normals; and the latter
  plus Weighted Normal/Face Influence.
- Four front-view Solidify cases: a folded panel with nonuniform scale versus
  the same base world-space dimensions encoded directly in geometry; and
  Simple versus Complex Only Rim on a single quad.
- Four rear views: smooth/hardened bevel, and scaled/unit-scale Solidify.

All used **Blender 5.2.0 LTS, Cycles CPU, 32 samples, 480 × 400 pixels, four
threads, AgX**, the same material/light setup per comparison, and no new assets.
The intentionally enlarged 60 mm bevel/thickness makes the mechanism legible;
it is not a recommendation for every real object. The ground sits below the
specimens deliberately to expose lower boundaries. These diagnostic pictures
are not finished room scenes or contact-quality examples.

The two folded panels have the same base surface in world space. For the
nonuniform case, local height is divided by three and object Z scale is three;
this isolates modifier-space effects instead of comparing different-size objects.
Front/rear cameras differ while lighting stays fixed.

Every completed call cleaned up its own data and asserted that the original
active scene and file path were preserved. No existing project was saved.
After the final render, an optional supplementary RNA query found Blender
unavailable; its process log reported a normal quit. No cause is inferred and
no additional API result is claimed from that failed query.

## Visible findings

1. **Bevel changes edge geometry and highlights.** The one-segment version reads
   as a flat chamfer; the three-segment version gives a rounded transition in
   these views. Smooth shading alone leaves broader face shading than the
   Harden Normals version. This is one regular box, not a universal optimum.
2. **Weighted Normal is conditional.** After Harden Normals, adding Weighted
   Normal/Face Influence gave no obvious additional visible benefit in the
   front comparison. There is no basis here for requiring it after every bevel.
3. **Scale changes thickness by direction.** In both front and rear views, the
   nonuniformly scaled folded panel has a visibly thicker horizontal boundary;
   the vertical panel does not thicken by the same amount. Encoding dimensions
   directly at unit scale avoids that particular discrepancy.
4. **Only Rim is mode-dependent.** Simple retains a sheet plus perimeter;
   Complex leaves an open rectangular rim. A script cannot choose this property
   solely by interpreting its UI name.

All three generated comparison sheets were visually inspected:

- `runs/manual_5_2/experiments/modifiers_02/bevel_comparison.png`
- `runs/manual_5_2/experiments/modifiers_02/solidify_comparison.png`
- `runs/manual_5_2/experiments/modifiers_02/rear_comparison.png`

Portable image paths, dimensions, settings, geometry counts, source-code hash,
and PNG hashes are stored in `evidence/modifier_renders_5_2_0.json`.

## Important reading findings

- Apply Scale normally preserves base appearance by baking into data; Clear
  Scale can resize it. Shared meshes, children, constraints, and rigs make an
  automatic repair more complicated than setting `scale=(1,1,1)`.
- Face-orientation recalculation explicitly does not reset custom split normals.
  The earlier general instruction to "recalculate bad normals" was too broad.
- Keep Sharp and Face Influence are independent Weighted Normal controls.
- Smooth shading does not improve a faceted silhouette. Subdivision can instead
  shrink/round the intended furniture shape without support loops/creases.
- Adaptive subdivision's Pixel mode has alternate-view and instance limitations;
  the manual recommends Object space for instances. Runtime validation is pending.
- The Apply page has an apparent wording error saying applied scale is zero in
  one option description; its introduction correctly specifies one. The research
  notes preserve the discrepancy instead of silently turning it into advice.
- Some manual illustrations show older interface layouts. Actual API identifiers
  require runtime evidence, even when the offline package is labeled 5.2.

## Artifacts and corrections

- `cards/hard_panel.md`: 26 lines; dimensions/LOD values explicitly labeled as
  inference, with mechanism-level evidence and untested production-size limits.
- `cards/shell_panel.md`: 27 lines; thickness, scale, closure, mode, and material
  semantics, with separate documentation and experiment evidence.
- `MODIFIER_PITFALLS.md`: 12 initial pitfalls, eight render questions with repairs,
  and four reusable mechanism proposals. These begin deliverables B/C/D.
- `MANUAL_NOTES.md`: conditional normal treatment and Solidify caveats added.
- `GUIDE.md`: numeric ranges labeled as craft heuristics; matched cameras take
  precedence over presentation-camera suggestions; detail follows importance.
- `make_comparisons.py`: recreates the comparison sheets using the project's
  already installed NumPy/OpenCV. No new dependency was installed.

## Verification and limits

- All 13 individual image files decode at the expected resolution and have
  recorded SHA-256 hashes. The comparison generator ran successfully.
- Rendering and geometry evaluation exercised the added code in the actual
  connected 5.2.0 runtime. The earlier extractor's four tests remain the relevant
  extraction checks; this batch did not change extraction logic.
- The original size proposals in the cards were not rendered at those exact
  dimensions. The tests establish mechanisms, not universal production settings.
- Complex nonmanifold stress cases, detailed profile API/presets, non-right-angle
  threshold behavior, animated/shared-data scale repairs, adaptive subdivision,
  and production-resolution LOD decisions remain explicitly unvalidated.
- No film reconstruction, V2V, paid service, download, external Claude session,
  or paused plain-Claude comparison experiment was started.

## Next

Continue Batch 02B: read the procedural wood input chain and Area-light behavior,
inspect their figures and constraints, verify Python node/socket identifiers,
and make controlled texture-direction and shadow-softness comparisons. Keep the
advanced modifier questions in the ledger rather than marking them solved.
