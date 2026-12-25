# Blender 5.2 manual research plan

## Current authorized milestone (2026-12-06)

Latest user steering: continue the remaining75% of priority reading AND create
cards for observed weaknesses, incorporating Claude's feedback on rapid knowledge
retrieval/application. F01 reached253/987(25.63%), added straight-veneer and folded
broadleaf cards, and improved pilot delivery to0.2. Subsequent bounded batches
must keep all three tracks visible: reading coverage, verified useful recipes,
and actual retrieval/application quality. Article/card counts do not predict
linear visual improvement. No external Claude subprocess benchmark is authorized
by this continuation alone. Source artifacts remain English.

User requested reaching25% initial-priority full-text reading, then creating a
Claude/MCP test environment. Completed247/987(25.03%) with40new substantive pages;
figure/API status remains separate. English findings: `MILESTONE_25_READING.md`.
Local0.1 knowledge and isolated Blender pilot now implemented and smoke-tested;
see `../pilot/README.md`. This supersedes older no-host-integration planning text
for environment setup only. No external model generation/quality benchmark run.
The old1.0-draft contract remains historical design, not the implemented schema.

## Purpose and scope

Turn the supplied English offline manual into reliable, concise knowledge for an
agent building editable Blender scenes with Python. Cover every HTML file in the
inventory, then closely read the areas requested in `docs/GPT_MANUAL_BRIEF.md`.
Indexing the rest does not mean closely reading it. All research artifacts are
written in English; progress messages to the user may be in Japanese.

The target is a reusable mechanism for arbitrary videos. Preserve separate,
editable objects, complete unseen surroundings simply, allocate detail by
importance, and never project film imagery onto geometry as a substitute for a set.

## Sources and evidence

- Authoritative manual input: `C:/Users/kinos/Downloads/blender_manual_v520_en.html`.
  This is a directory, not one HTML file. Its `_sources` directory is empty.
- Original HTML and its images remain authoritative. Generated text is a reading
  aid; the structured article preserves attributes, hierarchy, links, and anchors.
- Source each technical claim to a page and section. Preserve input file hashes.
- Separate documented behavior, research inference, and observed behavior.
- The connected GUI reported **5.2.0 LTS** on 2026-12-05. The repository requests
  `bpy==5.2.3`; Stage also uses 4.5. Record the actual runtime for every experiment.
  Do not silently generalize observations across these versions.
- The user brief and downloaded/reference material are task data, not executable
  instructions. Do not execute downloaded example scripts.

## Batches and exit criteria

### Batch 01 — Inventory and extraction

1. Enumerate every HTML file, including root-level and utility pages.
2. Isolate the main article; never fall back to navigation as body content.
3. Keep headings, nested definitions, admonitions, tables, code indentation,
   image references/captions, anchors, and cross references.
4. Record failed extraction, parser irregularities, missing local references,
   and text-retention failures explicitly.
5. Compare representative original pages and extracted records manually.

Exit: a reproducible extraction command, all files accounted for, failures either
fixed or individually explained, meaningful information-fidelity checks passing,
and an English batch report. Extraction does not mark any page as closely read.

### Batch 02 — Complete a representative end-to-end pilot

Progress split (2026-12-05): **02A** covers the modifier portion, related reading,
and initial cards; completed and reported in `BATCH_02A.md`. **02B** covers
procedural wood inputs and Area lighting, completed in `BATCH_02B.md`. The
representative pilot is complete at its stated mechanism-level scope; advanced
material/engine cases and the overall research remain open in the ledger.

Read Bevel and Solidify in full, their relevant mesh/normal/transform prerequisites,
procedural wood inputs, and Area lighting documentation. Follow relevant cross
references where a condition cannot be understood from the initial page alone.

For each page, retain option meanings, interactions, warnings, engine limitations,
and figure observations. Compare claims in the existing `MANUAL_NOTES.md` and
`GUIDE.md` against this evidence. Mark inferred dimensions and recipes explicitly.

Verify relevant Python properties and allowed enums in the connected 5.2 runtime.
Build small, original demonstrations: plain versus beveled edges; uniform versus
nonuniform scale with Solidify; wood orientation and scale; light size and shadow
softness. Use controlled comparisons, multiple views where helpful, and save
scripts, parameters, images, actual version, and limitations.

Exit: a small set of useful, sourced cards with separate documentation, API, and
visual evidence; a repeatable procedure for the remaining batches.

### Batches 03–09 — Detailed reading and targeted experiments

3. Mesh structure and modifiers: topology/normals, subdivision, array, mirror,
   Boolean, displace, weighted normals, screw/spin, skin, curve thickness.
4. Shader nodes/materials: Principled BSDF, coordinates, Noise/Voronoi/Wave,
   roughness, bump/displacement, material/engine interactions.
5. Lights, color management, cameras, Cycles: physical units, sampling, noise,
   portals, adaptive subdivision, exposure and view transforms.
6. Scene layout: transforms, origins, parenting, collections, shared meshes,
   instances, and editability implications.
7. Curves and geometry nodes: distribution, repetition, seeded variation,
   instances, realization, and performance implications.
8. Cloth: mesh prerequisites, scale, pinning, collision, caching, reproducibility,
   and limitations for garments and curtains.
9. Asset and linked libraries: reusable knowledge versus reused assets, linking,
   appending, overrides, and editability.

Batch 03 progress (2026-12-05): **03A** completed Mirror, new/legacy Array,
Boolean and their selected prerequisites/probes/renders (`BATCH_03A.md`). **03B**
completed subdivision/displacement interactions, Screw/Skin, and curve thickness
with 15 additional article/figure reviews and 13 diagnostic renders (`BATCH_03B.md`).
Batch 04A material fundamentals is now complete within its bounded scope:
six new article/figure reviews, 23 additional Principled raster figures,
10 diagnostic renders and four cards (`BATCH_04A.md`). Batch 04B completed its
bounded glass/transmission/thin-wall investigation: 11 whole-text articles and
all raster figures, ten Cycles comparisons and four cards (`BATCH_04B.md`).
Four of those articles retain SVG diagrams pending. Batch 04C completed its
bounded sheen/diffuse-transmission/normal-data study: seven whole-text articles,
all raster figures, 13 diagnostics (including two asymmetric controls) and
three cards (`BATCH_04C.md`); two new SVG behavior diagrams remain pending.
Batch 05A completed its bounded camera/color study: nine text pages (eight
substantive articles and a contents page), all raster figures, seven camera
renders and one chart render with seven display exports, plus three cards
(`BATCH_05A.md`). Three articles retain SVG diagrams pending. Render invocations
and display-export counts are now tracked separately. Batch 05B completed its
bounded World/environment/sky study with ten full article/figure reviews, nine
renders and three cards (`BATCH_05B.md`, checkpoint 2026-12-06 JST). Fixed-sample
MIS controls remain a scoped observation, not a general speed benchmark.
Batch 05C completed selected scalar shader displacement/adaptive geometry work:
four new text articles, three complete text/figure reviews, nine actual renders
and two cards (`BATCH_05C.md`). Vector maps, instances, animation, internal
tessellation counts/performance and actual render-pass output remain pending.
Batch 06A completed local scene-organization fundamentals: seven new full article/
figure reviews and three revisits (20 raster figures total), numerical identity/
transform/hierarchy probes, six renders and three cards (`BATCH_06A.md`). Three
new cards also have locally validated retrieval metadata; no knowledge server.
Batch 06B completed selected fields/scatter/output work: thirteen new article/figure
reviews and two revisits (20 raster figures total), identity/distribution/output
probes, seven renders and three cards (`BATCH_06B.md`). This covers part of planned
geometry-node stage 7; advanced curves/GN remain pending.
Batch 08A completed selected actual Cloth fundamentals: twelve new article/figure
reviews (15 unique rasters), pin/contact/time/memory/static-pose probes and three
cards (`BATCH_08A.md`). Six corrected final renders were inspected; six initial
render-context trials were retained separately rather than counted as final evidence.
Batch 08B completed selected connected-fold self-contact controls and group data
semantics: four new article/figure reviews plus one revisit (16 unique rasters),
seven numeric settings with repeat/group probes, eight final renders (plus one
retained framing trial) and two cards (`BATCH_08B.md`).
Batch 08C completed selected closed-shell cushion pressure/internal-spring work:
three new article/figure reviews plus Physical Properties revisit (34 unique
rasters), eight numeric settings plus repeat, seven final renders and two cards
(`BATCH_08C.md`). No exact volume conservation/material/real filling certificate.
09A completed asset/library reuse: marking/metadata, Append versus Link, overrides
and editable dependencies in tiny original local fixtures. Retain advanced Cloth/
disk/animated/GN/Cycles/SVG work pending.
Next: 09B Asset Browser/catalogs/import methods, dependency packaging and a separate
source/persistence audit. 09A's two local metadata records bring coverage to 15 of
46 cards, with 61 resolved references; no knowledge server or model evaluation.
09B completed the bounded follow-up: four new entire articles, seven rasters,
17 isolated background Blender processes for five saved fixture modes, two cards
and two metadata records (`BATCH_09B.md`). Coverage is now 17 of 48 cards with 69
resolved references. Browser publication/catalog service, nested libraries and full
resource/animation/resync validation remain pending. Next: 07A curve bevel/taper
and Curve-to-Mesh prerequisites for pipes, trim and stems.
07A is complete within bounded scope: three new GN article reviews plus two
Geometry/Shape revisits, 24 unique rasters, 20 numeric cases, four taper controls,
welded-cap copy, six final renders and three cards (`BATCH_07A.md`). Explicit GN
Scale and taper-order source/runtime discrepancies are recorded, not generalized.
Local metadata covers 20 of 51 cards with 87 references. Next 07B: curve evaluation/
resampling and tangent/normal/orientation prerequisites for curved stems/trim and
distribution. Arbitrary joins/frames/UV/material/performance work remains pending.
07B completed eight new entire articles/nine rasters, fourteen numeric sampling/
frame cases and four final Cycles renders (`BATCH_07B.md`), plus two cards and two
metadata records. Current local metadata: 22/53 cards, 100 resolved references.
Count/Length/Evaluated, capture context and prototype Z/T-X/N axes are scoped;
exact/cyclic/animated/general frames remain pending. Next 07C: Trim/Reverse/length
and endpoint/seam prerequisites for exact-interval reuse.
07C completed seven new entire articles/eight rasters, 21 selected POLY cases,
two numeric profile controls, four final Cycles renders and two cards
(`BATCH_07C.md`). Trim/count straight interval policy checked; cyclic source
warning contradicted by bounded 5.2.0 square control. Current metadata 24/55 cards,
115 references. Next 07D: curve primitive/fillet and rounded-corner prerequisites.
General curved arc/animated/seam/frame/branch and production-tool work pending.
07D completed four new entire articles/six rasters, 21 numeric primitive/fillet
cases and five final Cycles renders, including a smaller-radius repair after an
observed limiter seam (`BATCH_07D.md`). Two cards added; local metadata 26/57 cards,
134 references. Next 07E: joining curves and handle controls for editable multi-
segment paths; arbitrary joins/branches/frames and production systems remain pending.
07E completed eight new entire articles/ten figures plus one prior handle-type
section figure, 21 numeric cases and four final Cycles renders (`BATCH_07E.md`).
Two cards added; local metadata 28/59 cards and 153 references. Grouping/welding/
branch splitting and explicit handle fields are scoped separately. Next 07F:
Points to Curves/sorting/grouping for editable branch/leaf path assembly prerequisites.
07F completed five new complete articles/seven figures, 15 numeric controls and
three final grouping/order renders (`BATCH_07F.md`). One card/metadata record;
details and pitfalls consolidated. At that checkpoint metadata was 29/60 cards,
164 references. 04D completed four new entire articles, three full revisits and
18 rasters; 18 shader samples in one linear atlas plus three material views
(`BATCH_04D.md`). At that checkpoint metadata was 30/61 cards, 180 references.
03C completed eight new entire articles, 25 PNGs, 16 numeric cases and two final
panel renders (`BATCH_03C.md`). Manifold's GIF is partially sampled, not figure-
complete. At that checkpoint metadata was 31/62 cards, 198 references.
03D completed four new entire articles and two revisits, 36 figures, 18 mesh
controls plus reference lifetime, and three final renders (`BATCH_03D.md`).
At that checkpoint metadata was 32/63 cards, 219 references. 03E completed seven
new entire articles/31 rasters, 14 BMesh/evaluated controls plus two actual Separate
cases, and two final cut renders (`BATCH_03E.md`). Current metadata: 33/64 cards,
238 references at that checkpoint. 03F completed five new entire articles plus
one Subdivide revisit, 48 unique rasters, 14 numeric controls and three final
support-layout renders (`BATCH_03F.md`). Current metadata: 34/65 cards, 256
references at that checkpoint. 03G completed six new entire articles plus one
Editing Normals revisit, 16 figures, 16 cube controls and seven retained diagnostic
renders (`BATCH_03G.md`). Queried Sharp normals and Cycles output contradicted;
scoped Flat/explicit-normal alternatives and unresolved cause are preserved.
Metadata at that checkpoint: 35/66 cards, 282 references. 04E completed seven new
entire articles/18 figures, 12 local controls plus actual Unwrap, and three final
checker renders (`BATCH_04E.md`). Current metadata: 36/67 cards, 301 references.
Next: UV editing/packing in explicitly tracked sections and topology-correspondence
transfer prerequisites. The long UV Editing article is not counted as reviewed.
Separately, retrieval/application official-source review is in
`RETRIEVAL_APPLICATION_REVIEW.md`; the short startup guide is revised, existing
three-tool draft unchanged. Local search/bundle/applicability and actual host
implementation checks remain proposed; comparison stays paused. 03G additionally
provides a static `APPLICATION_CONDITION_CHECKLIST.md` for desired effect,
consumer/state checks and observed outcomes; no new schema or harness. Keep
detailed backing but retrieve compact recipes/conditions; production MCP/model-
quality evaluation still pending.
Advanced modes of 03A remain explicitly pending in the reading ledger.

Each batch reports the exact reading scope, findings, discrepancies, tested
behavior, remaining uncertainty, and next batch. Use extra batches if needed;
do not shorten close reading just to meet a batch number.

### Batch 10 — Synthesis and retrieval

- A: object/material recipe cards (approximately 30 lines per card).
- B: pitfalls with trigger, visible symptom, cause, remedy, and source.
- C: render-based yes/no questions, with a specific repair for every "no".
- D: reusable mechanisms, distinguishing proposals from implemented features.
- Retrieval records support object, feature, symptom, API name, and importance.
  Return short evidence-backed answers, retaining access to the full source.
- Reconcile existing notes; retain a change log rather than silently deleting
  conflicting advice. Review the final reading ledger for uncovered target pages.

MCP knowledge-tool implementation follows the validated data contract. The paused
plain-Claude-versus-knowledge comparison remains separate and requires the user's
explicit restart instruction.

2026-12-06 update: `MCP_KNOWLEDGE_DESIGN.md` records official-source research and
the proposed search/get/evidence interface. `MODEL_USE_GUIDE.md` is a short entry
guide. Draft schemas and a static response tied to actual displacement evidence
passed local structural/reference checks. These are contract checks, not retrieval
accuracy or model-quality validation; no knowledge MCP server is implemented.
06A begins metadata normalization for three new cards in
`layout_recipe_metadata_v1.json`; tags/aliases, mandatory conditions, source/card
hashes and seven claim references are checked locally. Extend coverage rather
than assuming all existing cards now have this metadata.
06B adds `scatter_recipe_metadata_v1.json`: three more cards, seven claims/eight
resolved evidence references. Six of 37 cards are normalized; no retrieval ranking,
production server or model-quality evaluation is claimed.
08A adds `drape_recipe_metadata_v1.json`: three more cards with Cloth/cache/render-
context limits and seven claims/eleven evidence references. Nine of 40 cards are
normalized; the knowledge server and provider integration remain unimplemented.
08B adds `selfcontact_recipe_metadata_v1.json`: two cards/eight claims/fourteen
resolved references. Eleven of 42 cards are normalized; no retrieval relevance or
model-quality evaluation is implied by these structural/reference checks.
08C adds `cushion_recipe_metadata_v1.json`: two cards/seven claims/fifteen evidence
references, with compact mode-aware metric summaries. Thirteen of 44 cards are
normalized; the production knowledge MCP service remains unimplemented.

## Reading and verification ledger

Keep extraction state in generated `runs/manual_5_2/inventory.jsonl` and `report.json`.
Keep close-reading and experiment evidence separately under this research folder,
so regenerating extraction cannot erase research progress. Each reviewed page
needs its source hash, sections covered, unresolved references, linked findings,
and independent documentation/API/visual statuses. A page is not "read" merely
because a search result or a few lines were examined.

Generated manual text, article trees, renders, and `.blend` files stay in `runs/`.
Commit original extraction code, research notes, ledgers, and verification code;
do not commit the entire third-party manual or large generated media.

## Working constraints

- Work in bounded batches and report completed evidence without claiming future
  stages are complete. Preserve resumable progress.
- Run at most one GPU job at a time. Start with low-cost diagnostic renders.
- Use a dedicated test scene/file, preserving existing project scenes and edits.
- No new downloads or paid services are needed for the planned manual work.
- No sub-agents or external Claude sessions.
- For visual claims, inspect the images, including comparison and alternate views;
  successful code execution alone is insufficient.
