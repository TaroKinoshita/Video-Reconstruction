# Blender knowledge audit and operating guide for Claude and GPT

## Decision

Close the first reading pass for the saved English Blender 5.2 manual. Reopen a specific section when a new release, a conflicting observation, an ambiguous term, or a failed build gives a concrete reason. Spend the next evaluation budget on unfamiliar tasks and on whether the builder actually follows the retrieved procedure.

## What to give the builder

Start a fresh local knowledge MCP process after changing the corpus. Give the builder the shot brief, reference, observed Blender version, engine, intended resolution and constraints. Use the same short instruction for Claude and GPT.

> Check the whole frame for crop, lighting and exposure. Search in English for the object and one visible fault. Inspect the first few titles and select a technique that fits the real scene. If the results miss, reformulate once using a Blender term. Read the selected conditions, calibrate example numbers, and change one variable at a time. Compare the result in the intended camera. Report the chosen card, the actual edit, the check result and any remaining uncertainty.

1. Call `blender_knowledge_search` with `include_recipe: true` for one technique. For interacting problems use `include_workflow: true`. A workflow replaces the duplicate top card and includes complete units. Follow only the steps relevant to the shot. For example, a chair throw needs a contact check before material tuning. A painted fan needs openings before edge wear. A standalone fabric sample can skip chair checks.
2. Read `metadata_status` and `scope_assessment`. A normalized card has structured conditions and claim references. A runtime match still requires scene checks. A review-required card needs independent verification. A source-only item supplies a summary or an opening excerpt. Follow `metadata.source_page` in the saved manual and `metadata.study_note` under `scripts/knowledge/research` for context. Treat every retrieved example as reference material.
3. Use `blender_knowledge_get` for another candidate or an exact ID such as `source:modeling/modifiers/generate/mirror.html`. Resolve a claim's exact reference through `blender_knowledge_evidence` when the measured result affects a decision. A negative control or an inspected image can be evidence for a limitation.
4. With repository access, run the applicable local checker via the existing `kuse` workflow. The updated gate returns 2 for unresolved review and can pass with zero plans. Record the plan count, scene hash, actual checker status and unresolved parts. If only read-only MCP is available, mark execution pending until a Blender tool can measure it. [Transfer guide](BLENDER_TRANSFER_2026-12-14.md)
5. Keep a short record with the corpus revision, observed symptom, rank and selected ID, reason for any substitution, calibrated value and units, before/after evidence, cost and remaining faults. Update a reusable card when the result changes a decision. Keep raw logs in the test directory.

## Evidence and limits

| Evidence | Decision it supports |
|---|---|
| [Early pairs](REPORT_TO_GPT_2026-12-06.md) and [F32](REPORT_TO_GPT_2026-12-08.md) | The cabinet had little gain. The reading corner had a slight preference at higher cost. Cloth technique showed more promise than copying light values. Favor methods that change the builder's decisions. |
| [F50](REPORT_TO_GPT_F50_RETEST.md) and [F62](REPORT_TO_GPT_F62_RETEST.md) | Rank-one retrieval coexisted with skipped steps, poorly transferred values and failed contact. F62 assisted/bare totals were 94/106 for the fan and 58/113 for the throw. |
| [Card-use retest](REPORT_KUSE_RETEST.md) | The fan reached 122/74 and the throw 99/104. The checker caught two throw failures. Preflight, builder model and usage procedure changed together. Three judges rated each single pair. The intervention's independent effect remains uncertain. |
| [Chair transfer](REPORT_TO_CLAUDE_2026-12-10_WOVEN_THROW_TRANSFER.md), [motion diagnostic](REPORT_TO_CLAUDE_2026-12-10_WOVEN_THROW_MOTION.md) and [fixed pattern](GPT_WOVEN_MATERIAL_VALIDATION_2026-12-14.md) | Prioritize broad pattern contrast at 640 × 480. Alternating yarn height changed two selected crop means in absolute display-luma difference by 0.61 and 0.70 on a 255 scale. Shimmer and perceived realism remain open. |
| [Integration and negative controls](CLAUDE_MCP_VERIFICATION_2026-12-14.md) | Local rendering and reopen checks passed. The tablecloth checker distinguished flat, draped and penetrating fixtures. The latest Claude model comparison was blocked by expired login. The GPT material comparison isolates shader behavior. |

## Delivery audit

The inventory and ledger cover 2,361 pages. The 220 early pages grouped in 31 reports now return labeled opening excerpts of up to 1,200 characters alongside 2,141 page summaries. Excerpts come from the [Blender 5.2 Manual](https://docs.blender.org/manual/en/5.2/) by the Blender Documentation Team, subject to the [manual license and exceptions](https://docs.blender.org/manual/en/5.2/copyright.html). Review records and hashes establish coverage and identity. They cannot establish uniform comprehension or validate every setting.

All 380 evidence JSON files parsed during the audit. Of 114 cards, 83 have structured metadata and 31 require additional review. Among 178 registered claims, flags record 178 API checks, 173 numerical checks, 76 visual checks and 23 documentation flags. These overlap. The audit checked delivery and recorded evidence, without rerunning the historical renders or independently judging every image. The historical 296-render counter covers its registered manifests. Later separate studies have their own counts.

The previous all-cases self-contact reference exceeded the MCP response limit. The current registry points to separate on, off, joint-budget and individual-budget cases. All 2,475 individual audit fetches and all 452 individual evidence fetches passed the server's validation and response limit. Five self-contact cases also returned over MCP stdio.

Revision `3aed14fd4e61b7915cd4fa62d76dc3bebc8d8a46ef7c044c4064141987cdcdce`. Reproduce the delivery checks from the repository root with `.venv/Scripts/python.exe -X utf8 scripts/knowledge/audit_delivery.py`. The 16 curated regression probes ranked first after tuning. Six subsequent English paraphrases tested over stdio ranked as follows.

| Unused during tuning | Intended result | Rank |
|---|---|---:|
| the checked blanket looks printed and smooth | Woven appearance | 3 |
| throw falls off the armrest | Chair throw contact | 1 |
| the grille has fake dark slots instead of holes | Through-cut vents | 1 |
| enamel is missing around the edges of the fan | Edge chips | 1 |
| the checkerboard is distorted along one axis | UV mapping | Outside five |
| cloth hovers above the tabletop | Tablecloth drape | 2 |

For UV distortion, retry with `stretched UV texture coordinates`. For the table, try `tablecloth floats like a board`. These examples are now known probes. Reserve fresh descriptions for the next evaluation.

## Next evaluation and stopping decision

Run a small matched comparison when deciding whether to enable assistance by default. Start with two unfamiliar scenes, one cloth and one hard surface, and three independent pairs per scene. Keep the builder model, effort, preflight, initial asset, camera, lights, resolution and render budget equal. Use fresh contexts, alternate the order and conceal the mapping from judges. Give access to the knowledge workflow only in the assisted arm. Record search misses, skipped conditions, geometry failures, blind whole-frame preference, tokens and time per pair. Evaluate GPT and Claude separately. Six pairs are a pilot for that model. Expand only if a decision still hinges on a noisy result.

Until then, use targeted assistance where a visible failure or measurable geometry condition warrants it. Prioritize a missing checker when a repeated failure can be measured. Add an individual summary for a shared-report page when its excerpt proves insufficient. Defer blanket rereading and exhaustive rendering.
