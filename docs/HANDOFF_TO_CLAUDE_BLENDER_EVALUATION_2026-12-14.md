# Claude handoff for the Blender 5.2 knowledge project

## Read this first

The project tests whether an LLM reconstructs a target in Blender more accurately when it can retrieve and apply the project's knowledge. The eventual comparison uses the same model, effort, Blender version, starting assets, references, tools and budget in both arms. One arm gets the frozen knowledge MCP and its application guidance. The other gets the same production tools and common inputs. Keep the paired comparison last, after preparation and the assisted evaluation.

Work is paused for handoff. This file records the state and how to resume when requested. The current corpus revision is `38ec0a1d25addfdb0e6f8c3a9ca28d7522e737ac5d929f68a8b82db384861e15`. Do the evaluation in English. Save machine-readable outcomes and short human summaries by batch. Preserve original failures if you retry.

The GitHub handoff branch publishes the documentation. Links under `runs/` refer to generated assets in the working project, including the task bank, scores, Blender scenes and target images. Use the original local checkout or a separate copy of those artifacts to resume the evaluation.

## What exists

| Asset | Verified state |
|---|---|
| Saved English Blender 5.2 manual | 2,361 pages in the reading ledger. All complete extracted bodies can be paged through MCP. The delivery audit reconstructed them from 2,636 chunks. |
| Manual structure and figures | 9,677 individually addressable headings and 3,782 page-linked figure occurrences. The transport audit read representative original payloads of each of the five media types, plus the largest figure. SVGs have PNG previews. |
| Knowledge corpus | 114 work cards, five workflows, 182 registered claims and 455 evidence references. Some cards still need structured applicability or verification metadata. Treat a fixture claim as specific to its measured setup. |
| Evaluation bank | 28,381 English prompts in 622 batches of up to 50. It includes 1,956 application prompts. Each prompt has a separate evaluator source locator and initial pending status. |
| Final production exercise | A shared editable lighthouse maintenance room starter, two rendered targets, a scale and camera specification, a hinge-motion control and scoring criteria. A marine radio close-up is the second proposed scene. |

[Preparation guide](BLENDER_FULL_EVALUATION_PREPARATION.md) · [Task inventory](../runs/knowledge_pilot/full_knowledge_evaluation/inventory.json) · [Question bank](../runs/knowledge_pilot/full_knowledge_evaluation/tasks.json) · [Batch list](../runs/knowledge_pilot/full_knowledge_evaluation/batches.json) · [Evaluator key](../runs/knowledge_pilot/full_knowledge_evaluation/evaluator_key.json)

## What has actually been tested

- **Delivery.** All source and evidence locators resolve in the frozen corpus. A direct GPT-6.3 Astra session retrieved manual text, figures and evidence over MCP. The first CLI setup failed to expose the tools. Setting the manual server's `cwd` explicitly to the repository root fixed it. The four calibration answers then matched the references and Blender readbacks.
- **Evidence reading.** All **455 references** have a scored GPT retrieval and bounded readout. **453 passed on the first attempt**. In the two UV Warp misses, GPT returned evaluated values while the prompt requested source bounds. Both passed on a fresh recheck with the narrower source-bounds path. The original failures are retained. The final **455/455** applies to retrieval plus a bounded value or text readout. Interpretation of limitations, applying the technique and building a valid scene still require their own results.
- **Manual search and comprehension.** A title-plus-chapter lexical probe placed **2,011 of 2,361** pages in the first five. An exact title with explicit chapter filtering raised that to **2,314 of 2,361**. **47** were still outside the first five under the latter protocol. This is a title lookup probe. Two selected manual facts were also model-scored. The current figures do not establish symptom search accuracy on unfamiliar tasks or full comprehension.
- **Blender measurements.** Calibration verified Mirror and keyframe interpolation. Four further controls cover Array, Solidify, Simple subdivision and camera projection. GPT read the manual and predicted all four results correctly. The evaluator's Blender scripts built the fixtures. Independent builder execution of the practical tasks remains outstanding.
- **Earlier production evidence.** The old card-use retest favored the assisted fan and gave a near tie on the throw. Builder model, preflight and usage procedure changed together. In the separate 640 × 480 chair material diagnostic, fine yarn height made little difference to the whole frame when the broad pattern was fixed. The latest lighthouse targets were created for grading. No new bare-versus-assisted production pair has been built or judged.

[Execution summary](../runs/knowledge_pilot/full_knowledge_evaluation/execution_summary.json) · [Original UV errors](../runs/knowledge_pilot/full_knowledge_evaluation/evidence_batches/evidence-19/score.json) · [UV recheck](../runs/knowledge_pilot/full_knowledge_evaluation/evidence_batches/evidence-recheck-01/score.json) · [All-page title lookup audit](../runs/knowledge_pilot/full_knowledge_evaluation/manual_discovery_chapter.json) · [Previous production retest](REPORT_KUSE_RETEST.md) · [Chair material study](GPT_WOVEN_MATERIAL_VALIDATION_2026-12-14.md)

## How to access the knowledge

From the repository root use the dedicated pilot launcher when Claude Code is signed in. It starts the shared Blender service and loads the project-specific MCP configuration.

```powershell
& ./scripts/knowledge/pilot/launch.ps1
```

Claude Code had no active login at the most recent check available for this work. GPT's CLI completed the scored runs above. Confirm Claude's auth and tool discovery when resuming in Claude. The manual server runs through the repository virtual environment with arguments `-X utf8 -m vrecon.knowledge_mcp`. Its working directory is the repository root. For figures it expects the original archive at `Downloads/blender_manual_v520_en.html` under the user's home directory, or at `VRECON_MANUAL_ARCHIVE` if configured.

| Tool | Typical use |
|---|---|
| `blender_knowledge_search` | Search by the object and visible symptom. Use `include_recipe` or `include_workflow` when appropriate. For a known manual chapter use `manual_path_prefix`, for example `animation`. Check candidate relevance and scope. |
| `blender_knowledge_get` | Retrieve the selected card, required conditions, source IDs and exact evidence references. |
| `blender_manual_read` | Use a `source:` ID. Select `index`, `text`, `section` with zero-based `heading`, or `figure` with its index in `offset`. Follow `next_offset` when present. |
| `blender_knowledge_evidence` | Supply the exact registered `reference`. Optional `path` selects nested keys or indices and records the selected path. Keep record identity and parent context when a decision requires them. |

Inspect the whole frame, then treat each fault separately. Match version, scene scale, geometry, material and intended use before applying. Calibrate fixture values on a disposable part. Preserve a matching baseline and run relevant geometry and image checks after the edit. The `kuse` gate returns exit code 2 for an unresolved review. A passing gate with no plans supplies no application evidence. [Pilot setup](../scripts/knowledge/pilot/README.md) · [Card application](KNOWLEDGE_USE.md) · [Unknown-scene transfer](BLENDER_TRANSFER_2026-12-14.md)

## Resume in this order

1. **Finish task preparation.** Use the readiness file and batch list. The 1,956 application prompts still need fixed input states, reference outputs and tolerances or an explicit environment requirement. There are prior evidence candidates for 218. Reuse a candidate only after confirming its exact scope. The six confirmed Blender controls are starting points for fixed tasks. For theory, diagrams and troubleshooting, decide the required observable or source-backed answer before asking the model.
2. **Finish calibration across formats.** Use a small set containing text, figures, tables, code, application and unsupported inputs. Validate response schemas, evidence receipts, Blender readbacks and fail/review paths. Track token counters and retries. The direct MCP CLI calibration and evidence runner are reusable.
3. **Complete assisted coverage.** Work in bounded batches by chapter, with separate statuses for discovery, interpretation and execution. Keep prompt, receipt, raw answer, score and unresolved reason. The evidence reading is already complete at its bounded scope. Start with task prerequisites and application criteria, then fill the unscored concepts and builder trials. Use the exact source section when search misses, and record the discovery miss separately. Avoid repeating a completed lookup just to increase a count.
4. **Only then run the comparison.** Freeze reference images, corpus revision, score weights, tolerances, builder budget and paired input hashes. Use independent fresh builder sessions for each arm. Supply only the shared public package to builders. Keep the generator, evaluator key, earlier examples and other arm's files out of the inputs. Verify tool access and record any leakage before accepting a run. Blind and randomize the pairs before judging.

[Readiness counts](../runs/knowledge_pilot/full_knowledge_evaluation/readiness_summary.json) · [Per-task readiness](../runs/knowledge_pilot/full_knowledge_evaluation/readiness.jsonl) · [Application controls](../runs/knowledge_pilot/full_knowledge_evaluation/pilot/application_controls.json) · [Whole-corpus plan](BLENDER_FULL_KNOWLEDGE_EVALUATION.md)

## Final scene and how to report a difference

The lighthouse room combines cabinet geometry and painted wear, a checked canvas drape, a window with exterior depth, a practical lamp, and a radio with visible openings, markings and an animated service hatch. The main and auxiliary reference images are targets shared by both builders. Score the same crops, contacts, openings, hinge states and overall shot quality for both arms. The shared starter uses Blender 5.2.0 LTS, Cycles, 960 × 540 and a 24 fps timeline. Reuse the same actual caps for both arms.

Show anonymized matched renders and the same detail crops, then reveal which arm used the corpus. Report paired score changes, wins, ties, objective failures, time, renders and token counters. The current pilot rule for a practical advantage is a median gain of at least five points out of 100, wins in at least two of three lighthouse pairs, and no added critical failures. Repeat on the radio close-up if judging transfer. A few pairs support a pilot finding. Whole-corpus task coverage assembles the individual skills for this final integration scene.

[Scene brief and scoring](BLENDER_FINAL_SCENE_BRIEF.md) · [Shared inputs and hashes](../runs/knowledge_pilot/full_knowledge_evaluation/final_scene/shared_inputs/inputs_sha256.json) · [Main target](../runs/knowledge_pilot/full_knowledge_evaluation/final_scene/reference_main.png) · [Auxiliary target](../runs/knowledge_pilot/full_knowledge_evaluation/final_scene/reference_oblique.png)
