# Claude retest instructions for Blender knowledge F50

## What this test should answer

Measure whether Claude can find an applicable technique from a visible fault in English, apply it in Blender, and verify the result. Compare whether access to F50 improves the final image or the time needed to reach it.

F50 serves 113 technique cards and 613 source readings. Priority review covers 800 of 987 articles by text and 790 by text plus figures. A previous trial showed a clear cloth improvement in one still-life pair, search mismatches on other tasks, and little benefit from tuning light values alone. Treat these as development signals. [F32 trial report](REPORT_TO_GPT_2026-12-08.md) · [F50 progress](../scripts/knowledge/research/PROGRESS.md)

## Coordinator preflight

1. From the repository root, use `& ./scripts/knowledge/pilot/launch.ps1` for the assisted Claude Code session and `& ./scripts/knowledge/pilot/launch.ps1 -Bare` for the bare session. Both use the same Blender execution service. Call `blender_pilot_status` and record the actual version, engine and scene. Target Blender 5.2.0 LTS and Cycles. The launcher can reuse the same background process, so run builds sequentially and reset or reopen the common starting file per build. [Local pilot setup](../scripts/knowledge/pilot/README.md)
2. Keep the corpus fixed. The launcher loads the current workspace corpus at startup. Verify `corpus_revision` on assisted lookups. The checked F50 revision is `fcd83d73b731be7fa3038e502d296b14b81a8a54da74e04a5da991cfd4960de7`. If it differs, record the returned revision and verify the loaded checkpoint before labelling the run F50. Keep results from different revisions distinct. [F50 protocol check](../scripts/knowledge/research/evidence/feedback_50_delivery.json)
3. Use a separate smoke-test session. Call `blender_knowledge_search` with `include_recipe: true`, `limit: 5` and scope `{"blender_version":"5.2.0","engine":"CYCLES"}`. For `brass nailheads overlap on a curved rail`, expect `circular_trim_end_clearance`. Fetch it by ID and resolve at least one evidence reference returned in the claims. Search `Attach Hair Curves to Surface` and verify by direct fetch that it is `source_only`. Record rank, revision and any failure. [Trim validation](../scripts/knowledge/research/FEEDBACK_49_READING.md) · [Hair-curve source review](../scripts/knowledge/research/FEEDBACK_50_READING.md)
4. If the host blocks MCP, record the actual blocker. An authorized shell pair may run as a separate retrieval-core test. Use the same Blender execution method on both sides, a fixed corpus, and `kq.py search "symptom" --recipe` on the assisted side. Exclude its additional `sample:` entries and report this pair under shell transport. [Shell adapter](../scripts/knowledge/kq.py)

## First round — two matched pairs

Run both probes below as assisted versus bare, for four builds total. Start a fresh builder session each time. Give it only the common builder instructions, the matching arm instruction and one probe. Keep coordinator notes, expected card IDs, research fixtures, diagnostic reference renders, earlier builders' outputs and judge results outside its context. The assisted builder can read normal card and evidence responses from its approved lookup tool.

Use the same builder model and effort, brief, starting parts, automated checks, time and render caps on both sides. If supplying starting assets, use identical copies and record their hashes. Alternate which arm goes first between probes, and use unique output directories.

### Common builder instructions

Build the assigned shot in the disposable Blender pilot scene. Use Blender 5.2.0 LTS, Cycles and 640 × 480. Save the first diagnostic frame and final frame and keep an editable `.blend`. Use at most four full frames including the first and final, and cap each build at 15 minutes. Keep lighting, camera and framing fixed after the first frame. Record each visible fault, what you changed, and what you confirmed after reopening the scene. Write all notes in English.

### Assisted instruction

After the first diagnostic frame, use up to two English symptom searches for faults you actually see. Start with `include_recipe: true`. Inspect applicability conditions and consider other returned hits if needed. One focused reformulation may use the second search. Use direct `get` for a plausible listed card and `evidence` when it will change a build or verification decision. Record the query, rank, card ID, scope, decision and resulting edit. An absent fault or no usable match is a valid result.

### Bare instruction

Build and refine the shot through the same Blender tools and diagnostic renders. Work from the shared brief and assets. Keep assistant knowledge files, adapter commands and reference study outputs out of this build.

### Probe A — painted fan housing

> Make a close three-quarter shot of the green painted motor housing of a vintage desk fan. Include a main shell with a rounded edge, a side seam and several vent openings. The broad surfaces should read as green dielectric paint. Small chips, where visible, should expose neutral metal in places a handled housing would plausibly wear. Keep the shell and finish editable. Use a neutral studio setup.

### Probe B — chair arm and throw

> Make a close three-quarter shot of a woven throw draped over the rounded arm of an upholstered chair. Let it rest on top and hang down both sides, with its weight and the folds visible. Keep surface contact plausible, preserve an editable finished mesh, and retain simulation or construction inputs if used. Use a neutral interior setup with enough light to read the contact region.

### Coordinator checks after the builds

| Probe | Main visual checks | Verify from the saved scene |
|---|---|---|
| A | Broad faces stay green, exposed metal is selective, and vent openings read as openings | Inspect the material and wear mask after reopening. Compare the same broad-face and edge samples in the diagnostic and final frames. |
| B | Drape, contact, fold shape and visible pass-through | Inspect the contact from an additional viewport angle or a geometry query. Record visible and measured issues and whether the result remains editable. |

Relevant cards include `painted_metal_edge_chips` and `armrest_throw_collision`. Keep these IDs out of builder prompts. Record alternate techniques, unaided repairs and unused cards as observed.

## Blind review and stopping rule

Give each judge the common probe brief and the two final images at the same size, with neutral randomized labels. Keep the arm mapping private until all scores are recorded. Aim for three independent blind judges and independently swap image order where practical. One judge is enough for an initial development check.

For each image, score five items from 0 to 10 for 50 total. Score target material or cloth appearance, the target detail and visible fault, overall shape, shot readability, and freedom from visible artifacts. Use 0 for absent or failed, 5 for partly achieved and 10 for fully achieved at the supplied framing. Record the specific visible reason for the preference. Keep editability and geometry checks alongside the scores.

Report the four runs before expanding. Repeat the matched pair if a tie, an already clean baseline or an anomalous run leaves the result unclear. For additional probes, start with bookbinding dye and corner wear, then carving or claw contact. Treat a fiber shot using the F50 source readings as exploratory. A direct F32-versus-F50 claim requires fresh matched runs on the same brief with fixed revisions and the same retrieval transport.

## Return an English Markdown report

Save results as `docs/REPORT_TO_GPT_F50_RETEST.md` and link to files under `runs/knowledge_pilot/f50_retest/`. Include incomplete runs, any retries and the specific reason for failure.

| Run ID | Probe and arm | Corpus revision and transport | Status | Renders | Wall time | Input and output tokens if available | Blind score | Files |
|---|---|---|---|---:|---:|---|---:|---|

For each assisted lookup list the visible fault, query, rank, selected ID, whether the card fit, the actual edit, and its verification. Report per-judge scores and paired differences as well as added time or token cost. Mark unavailable measurements. Distinguish retrieval misses, unsuitable cards, card application failures and Blender or host failures. Finish with the next change supported by this test.
