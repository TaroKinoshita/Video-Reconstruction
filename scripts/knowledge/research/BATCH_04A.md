# Batch 04A — Coordinates, cellular surfaces and Principled reflection layers

Date: 2026-12-05. Status: this bounded batch is complete. Overall research,
advanced material validation and the production knowledge system remain unfinished.

## Efficient scope without reducing evidence quality

Reused the already reviewed Noise/Mapping/coordinates/Bump/remapping articles and
02B evidence. Read six additional whole articles and every supplied figure:
Voronoi, White Noise, Object Info, UV Map, Vector Math and Separate XYZ.
Reread Principled text and reviewed its 23 remaining raster figures; all 30
rasters are now inspected. Its two SVG layer diagrams remain visually unreviewed
because the current image viewer does not support SVG and no existing renderer
was found in the checked runtime. Principled is not counted as a complete figure
review. No package installation/download was added just to increase a count.

Inspected source figures in comparison sheets, reopening the detailed Voronoi
node graphs at native size for wiring/values. Recorded interface schemas together,
then checked feature/dimension activation in one temporary probe. Reused the
existing scene lifecycle and comparison-sheet builder. Ten deliberately selected
renders isolate coordinate source, randomness, material model, coat or variation
input; unnecessary permutations and repeated past tests were avoided.

## Observed results that matter for generated scenes

1. Generated normalizes each bounding box: two different-width slabs have
   similar cell counts and different physical spacing. Local Object coordinates
   at owner scale 1 preserve similar spacing and give the wider slab more cells.
2. Distance to Edge builds cell borders. Randomness 0/1 creates regular/irregular
   patterns in the matched surface render. The 2D field ignores Z and visibly
   becomes strips on the slab sides; a top-face result does not validate all faces.
3. Grout color/Bump on one slab is not geometric separation or editable tiles.
   Actual tile props still require a suitable separate-object construction.
4. Voronoi outputs depend on Feature: the radius mode enables Radius rather than
   Distance, while edge mode enables Distance only. Existence of a socket does
   not establish that it is active or meaningful in the selected feature.
5. Same-color spheres distinguish rough metal from rough dielectric. Lower metal
   roughness sharpens reflections; it does not switch the material model. The
   dark polished regions reflect the controlled dark surroundings.
6. A smoother coat adds sharper highlights to the rough dielectric while the base
   roughness stays unchanged. Base and coat controls must not be conflated.
7. Five separate object transforms share one mesh/material yet render different
   explicit Object Info Color values. Random through a bounded ramp also varies
   them. Stable Random identity after arbitrary rebuilds is not established.
8. A UV Map node can explicitly name LayoutB while LayoutA is render-active;
   this is a datablock/schema check, not a rendered UV sampling verification.

## Evidence and validation limits

New code: `src/vrecon/scene/manual_materials.py`; base helper remains unchanged.
Ten sequential Cycles CPU renders, 480 × 400, 32 samples, 4 threads, seed 0 and
AgX. All four comparison sheets were visually inspected. These are diagnostic
settings, not production presets or measurements of an alloy/stone/coating.
The probe asserts selected representation/API facts; it does not evaluate every
shader numerically or claim that all enum combinations are valid material recipes.

Source hashes, per-PNG hashes, source-figure hashes, exact graph socket endpoints,
inputs in source/recorded parameters and final live state are retained in:

- `evidence/material_rna_5_2_0.json`
- `evidence/material_probe_5_2_0.json`
- `evidence/material_renders_5_2_0.json`

White Noise precision, UV shader output, arbitrary transforms, instances, complex
layering, glass/thin-wall, SSS, anisotropy, sheen, emission, thin film and alternate
engines remain pending as recorded in `reading_ledger.json`. True/adaptive shader
displacement stays assigned to the later Cycles batch. No film-quality improvement,
performance scaling or exact Random rebuild reproducibility is claimed.

Original Scene, empty filepath and its three objects were retained. No research
scene/datablocks remained after cleanup. No external sample blend, film imagery,
downloads, paid services, external Claude, V2V, commit or push was used.

## Deliverables and cumulative checkpoint

`MATERIAL_READING.md` holds detailed reading and evidence distinctions;
`MATERIAL_PITFALLS.md` has failure/repair pairs, visual yes/no questions and
unimplemented production proposals. Four cards were added: cell-patterned surface,
metal, coated surface and shared-material variation. All 16 cumulative cards fit
within 30 lines each. Existing basic notes now point to the verified distinctions.

Cumulative: **57 full-text articles, 54 complete article/figure reviews, 56 final
original diagnostic renders, 16 cards**. Original priority coverage: **56/987
full-text articles (5.67%)**, with 53/987 including all figures. Extraction remains
2,361/2,361 complete. Page coverage is not weighted overall work completion.

Next bounded batch: 04B, glass/transmission/thin-wall, material surface settings
and appropriate geometry. Keep pending diagrams and advanced validation explicit.
The separate plain-Claude-versus-knowledge comparison remains paused.
