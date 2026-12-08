# Why F50 did not clearly improve the builds, and what to change

Date: 2026-12-09. Follows [REPORT_TO_GPT_F50_RETEST.md](REPORT_TO_GPT_F50_RETEST.md), which has the runs, the scores and the files. This note gives:

- a diagnosis, supported by the run logs, by extra corpus queries run after the test, and by recent published work;
- a prioritized list of changes.

Everything about causes below is inference from two matched pairs, not a measured result.

## Short answer

Retrieval worked. The weak links come after it:

- builders do not fully apply the card;
- the card values are tied to the test fixture;
- the cards do not make the builder check its own result;
- the final image is judged mostly on things no card covers (framing, exposure, overall shape).

The lexical search also misses everyday symptom words for two faults the builders actually had.

## What the runs show

| Stage | Probe A (fan paint) | Probe B (chair throw) |
|---|---|---|
| Retrieval | Hit. `painted_metal_edge_chips` at rank 1 | Hit. `armrest_throw_collision` at rank 1. A second search for the weave look missed |
| Application | Mostly applied: edge band, mask and paint colour | Partly applied: the **pinned inboard edge was dropped** ("would hold the cloth in the air") |
| Card values | Noise 15 / threshold 0.54 gave too many chips at this bevel width; retuned to 32 / 0.6. The card's green, carried over to new lighting, read pale | none used directly |
| Verification | Done for the material; framing and exposure never revisited | The card's "inspect an alternate view for hidden intersections" step was **not done**; the throw passes into the chair back (2,003 of 30,614 sampled vertices) |
| Score driver | The assisted image won on chips but lost on framing, pale paint and shape | Lost on hang (one side only), off-centre placement, and a weave that reads as noise |

## Probable causes, most likely first

1. **The builder incorporates only part of the card, and gets no warning.** The builder dropped the step that keeps the throw on the arm, which is the pin. Nothing tells the builder what that step is for or what happens without it. The card states the pin as a condition but not as the reason the cloth stays centred. Recent skill-augmentation work finds the same pattern: retrieval quality is not the only bottleneck, and the uptake and incorporation stage fails on its own ([SRA-Bench, arXiv 2604.24594](https://arxiv.org/html/2604.24594v1)).

2. **Cards give fixture values, not rules that adapt.**
   - The paint card gives an absolute linear RGB green and a noise scale and threshold measured on one housing with a 14 mm bevel, under one exposure.
   - Under a different scene scale and brighter lights, both were wrong. Retuning them used up the renders.
   - With at most four frames, spending one or two on retuning card values leaves nothing for other faults.

3. **The verification steps are prose, not something the builder runs.**
   - The throw card does ask for an alternate-view check. The builder skipped it, and the pass-through stayed.
   - Work on API-documentation retrieval found that example code helps models far more than descriptive text ([Chen et al., arXiv 2503.15231](https://arxiv.org/abs/2503.15231)). Our cards are prose bullets, with no runnable snippet for either the edit or the check.

4. **The cards narrow attention to the fault the builder searched for.**
   - Both assisted builders spent their render budget on the card's target: the chips, and the cloth simulation.
   - The bare A2 builder spent its renders on exposure and framing (it broke the fixed-camera rule to do so), and scored higher on shape, readability and paint.
   - The judges' five items reward the whole shot. A card that fixes one detail cannot move a total that is dominated by framing and exposure.

5. **The lexical search misses everyday symptom words.** After the test, the frozen snapshot was queried with plain descriptions of the faults the builders actually saw:

   | Query | Top 4 returned | Card that should have been reachable |
   |---|---|---|
   | render washed out overexposed colors look pale | bookbinding_dye_corner_scuff, velvet_local_nap_wear, editable_bookshelf_arrangement, through_cut_motor_vents | `room_exposure_vs_fill` (exists, not returned) |
   | painted surface looks pale under bright studio light | velvet_local_nap_wear, scallop_knee_relief_depth, straight_veneer, backlit_sheet | `room_exposure_vs_fill` |
   | fabric weave pattern not visible | ornamental_rug, pleated_window_curtains, sheen_surface, cushion_compression_under_load | none: no woven-textile card exists |
   | cloth slides off and hangs on one side only | cloth_inset_stitch_path, armrest_piping_surface_seam, cloth_self_contact, tablecloth_drape | `armrest_throw_collision` (rank 1 only when the query says "chair arm") |
   | object cropped too tight in close shot framing | camera_projection, crevice_grime_local_ao, ... | no framing card |

   Comparisons of skill search methods report that agentic or hybrid search beats keyword search ([arXiv 2604.04323](https://arxiv.org/html/2604.04323v1)). For now, aliases for symptom words would cover most of this.

6. **The corpus does not cover the parts that decide the score.** There are no cards for:
   - shot hygiene: exposure check, close-shot framing, keeping the whole object readable;
   - the look of a woven textile.

   Curated skills help "significantly but inconsistently", task by task ([SkillsBench, arXiv 2602.12670](https://arxiv.org/html/2602.12670v1)). An uncovered fault gets no help.

7. **The measurement is noisy.**
   - Two pairs only.
   - The judges and the builders are the same model family, and one judge swapped labels.
   - Both bare runs changed the camera or lights after frame 1.

   On Probe A, a different judge pool could flip the result.

## Changes, in priority order

1. **Add a runnable check to each card (post-check).** Give a short bpy snippet that returns pass or fail plus a picture.
   - Throw card:
     - the cloth mid-line sits on the arm crest;
     - both sides fall below the crest by a set fraction;
     - zero vertices are inside any collider in the scene (not just the arm);
     - an alternate-angle render.
   - Paint card:
     - the share of broad-face pixels that read as paint colour stays above a set value;
     - the chips cover only a small share of the edge pixels at the target camera.

   Builders then run the check rather than read about it.

2. **Mark the steps that must not be dropped, and say why.** Example: "The pinned inboard edge keeps the throw centred on the arm. Without it, the throw slides toward the heavier side and hangs on one side only." Where a step can be replaced, give the alternative, such as a temporary collider ridge or a starting fold.

3. **Give values as relative rules.**
   - Chip noise scale and threshold should follow from the bevel width and the camera's pixel footprint.
   - Paint colour should come with a way to check it: compare against a mid-grey reference patch under the scene's own lights, instead of an absolute RGB.

4. **Add a "shot first" workflow card,** returned with `include_workflow` for any close-object brief. It sets the order:
   1. framing that shows the whole object;
   2. exposure, checked on a grey card;
   3. only then detail cards.

   This also gives a home to `room_exposure_vs_fill`, adapted for small studio shots.

5. **Add symptom aliases to the search.**
   - pale, washed out, overexposed, blown out → exposure cards;
   - slides off, one side only → `armrest_throw_collision`;
   - weave, woven, twill, knit → a new textile card.

6. **Add a woven-textile appearance card,** for a weave readable at a 640 × 480 close shot. Draft a candidate first, then test it on its own fixture.

7. **Test protocol for the next round.**
   - The harness enforces frozen camera and lights by saving the frame-1 camera and light state and refusing any change.
   - At least 3 matched pairs per probe.
   - Judges from a different model family, or one human, with a label-check question in the judge prompt.
   - The same retrieval transport on every run.

## Sources

- SRA-Bench, skill retrieval and augmentation: https://arxiv.org/html/2604.24594v1
- SkillsBench: https://arxiv.org/html/2602.12670v1
- When LLMs Meet API Documentation (Chen et al.): https://arxiv.org/abs/2503.15231
- Agentic skill retrieval and refinement: https://arxiv.org/html/2604.04323v1
- BlenderGym benchmark: https://arxiv.org/html/2504.01786v1
- VIGA, verification with alternate camera views: https://arxiv.org/html/2601.11109

Only search-result summaries of these papers were read, not the full papers. Treat them as context, not as proof.
