# Batch 08A — Actual Cloth, support contact and repeatable static poses

Checkpoint: 2026-12-06 JST. This bounded investigation is complete. Overall manual
research and production reconstruction/knowledge systems remain unfinished.

## Reading and source boundary

Twelve new whole-text articles and all supplied figures inspected: Cloth
Introduction, Physical Properties, Shape, Collisions, Cache, Property Weights,
Field Weights, Cloth Modifier, Examples, general Collision, shared Particle Cache
and General Baking. Eighteen image occurrences, fifteen unique raster images;
three introductory examples repeat on the modifier page. No SVGs here. Earlier
04C cloth work was analytic folds/shaders, not a Cloth simulation.

Pressure/internal springs, moving/character pins, sewing and self-contact settings
were read carefully but not runtime-certified. No external regression blend or
script was downloaded. Cache editing guidance conflicts within the supplied
manual: the dedicated Cache page warns it is not working. The linked issue's
current status was not researched; our workflow uses replay/static extraction.

## Checked mechanisms

1. A full-weight pinned row stayed fixed exactly at frame 24. Without pins, the
   corresponding row moved more than .5 m. Corrected frame-36 images show the
   supported drape versus the falling unpinned panel.
2. With the same local box/table fixture, cloth collision kept center Z=.81510 m
   at frame 24; disabled contact yielded .67661 m (table top .7 m). Final drape/
   disabled-contact images show the intended side-of-support difference. This
   does not certify every contact triangle or a settled/calibrated fabric state.
3. Sequential evaluation versus jumping 1→24 differed. The jump stored only two
   frames, set `is_frame_skip=True` and reported inexactness; sequential cached 24.
   Two fresh sequential runs matched all vertices exactly in this runtime.
4. An unsaved-file memory cache was converted to baked/protected state with
   scoped `ptcache.bake_from_cache`, then freed with scoped `free_bake`. Memory
   frame info persisted after freeing. Changing gravity+mass/tagging/resetting to
   frame 1 and replaying produced the expected flat zero-gravity state exactly.
5. Evaluated mesh extraction before display Subsurf/Solidify produced a static
   Object with no Cloth modifier and zero numeric vertex error. Final dynamic/
   frozen frame-36 RGB images are pixel identical under the corrected context.
6. Runtime confirms per-vertex mass (unit MASS), separate object/self friction,
   and collider inner thickness described as soft-body-only. Do not copy generic
   panel prose into an assumed Cloth API effect.

## Render mismatch: retained failure and verified repair

The initial six render trials supplied a scene argument while another scene
remained active. Dynamic cloth looked flat despite deformed numeric samples;
the frozen extraction displayed deformation. Explicit temporary scene/View Layer
context around rendering resolved the mismatch. All final records retain intended
frame before/after render (1/36), and all six corrected images were inspected.

The six original trials, image hashes and source are retained separately with
`evidence/drape_initial_render_issue_5_2_0.json`. They are excluded from final
diagnostic counts. **Twelve actual renderer invocations in this batch: six initial
trials plus six corrected final diagnostics**, not six total physical renders.
Exact internal renderer/cache causation was not isolated beyond the checked
context-dependent failure; this is not a general Blender scene-argument bug claim.

Some caches show both baked and outdated after final rendering. A baked flag
alone is not evidence that every current setting is incorporated. Pose/frame and
frozen comparisons support these fixtures; a universal freshness manager is absent.

## Artifacts, settings and limits

English details: `DRAPE_READING.md`, `DRAPE_PITFALLS.md`.
Three new cards: tablecloth drape, pinned fabric panel, Cloth cache/static pose.
Code: `src/vrecon/scene/manual_drape.py`, with unchanged ResearchScene/LayoutScene/
update helpers. RNA/probes/frame arrays/cache state/source and figure hashes,
six final PNG hashes, comparisons and original-scene preservation are retained
under `evidence/drape_*_5_2_0.json` plus the initial-render issue record.

Final renderer controls: Cycles CPU/four threads/32 fixed samples/seed 0/CPU OIDN/
AgX/480x400. Simulation: 24 fps, METRIC scale_length=1, gravity -9.81, angular
bending, quality 8/collision quality 6, .01 contact distances, mass=.03 per vertex.
Numerical grids 13x13 and 9x9; display simulation 17x17 followed by level-1 Subsurf
and .004 m Solidify. These are fixture values, not production fabric presets.
All self-collision is off. No mass-normalized convergence or speed/memory benchmark.

Pending: actual self-contact, tight-fold/high-speed contact, distances/quality
sweeps, pressure/internal springs, dynamic rest/sewing/animated pins/characters,
collision filters/exclusions/normal overrides, disk/external/library/reopen cache,
full bake operator, general invalidation and production simulation policy.
No finished curtain/garment/cluttered room or automatic drape-quality system claimed.

Original Scene, empty filepath, three Objects and Linear Rec.709 working space
were preserved. No owned research scene/collection/object/data/image/node group
or active simulation fixture remained. No paid service, external model session,
downloaded asset, V2V, commit or push.

## Separate MCP preparation and cumulative checkpoint

`drape_recipe_metadata_v1.json` adds three local records: tags/Japanese aliases,
mandatory prerequisites, exact scope, source/card hashes, seven claims and eleven
resolved evidence references. Nine of 40 cards now have local metadata; no
knowledge server, retrieval ranking, provider integration or model-quality
evaluation has run. The separate plain-Claude comparison remains paused.

Cumulative: **130 full-text articles, 117 complete text/figure reviews, 124 final
diagnostic renderer invocations, 130 final display PNGs and 40 cards** (≤30 lines
each). Priority text **121/987 (12.26%)**, complete figures **109/987 (11.04%)**.
Six initial Cloth trials and the earlier retained wood trial are excluded from
these final counts. Page counts are not weighted overall work completion.
Extraction remains 2,361/2,361.

Next bounded batch: 08B actual self-contact in small folded-sheet fixtures,
with distance/quality controls. Keep the remaining pressure/dynamic/disk/library/
advanced GN/Cycles/SVG work explicitly pending.
