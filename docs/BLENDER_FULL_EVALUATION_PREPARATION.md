# Full manual delivery and evaluation task bank

See the [execution status](BLENDER_FULL_EVALUATION_EXECUTION.md) for verified locators,
Blender calibration and the first assisted checkpoints.

## Manual delivery

The local knowledge MCP supplies four tools. Search and card retrieval are the compact entry points. Use `blender_manual_read` for the full extracted body or original image when a summary leaves a question unresolved.

| Request | What to send | What comes back |
|---|---|---|
| Page index | `{"id":"source:animation/actions.html","part":"index"}` | Headings, figure indices and a continuation offset |
| Article text | Same source ID and `"part":"text"` | A lossless slice of the extracted text. Repeat with `offset` set to `next_offset` until it is null. |
| One section | Same source ID, `"part":"section"` and zero-based `heading` | Exact extracted text from that heading to the next heading. Use `offset` to page inside the section. |
| Original figure | Same source ID, `"part":"figure"` and the zero-based figure index in `offset` | Metadata and the original media payload. SVG also includes a PNG preview when generated. |

Page text preserves the local extraction's headings, tables, code, captions and links. Source HTML hashes identify the edition. The body is a lossless delivery of the extracted text. The archive's interactive site, third-party links and externally hosted media remain outside its saved article and figure set. GIF payloads preserve their animation data. Check whether the consuming model client displays every frame when a test requires motion.

The server reads figures from the same local archive used for the manual review. Its default location is `Downloads/blender_manual_v520_en.html` under the current user's home directory. If the archive is moved, set `VRECON_MANUAL_ARCHIVE` to its root. Cached SVG previews are stored under the local extraction directory. The preview builder requires Python Playwright and local Chrome. [Manual attribution and terms](https://docs.blender.org/manual/en/5.2/copyright.html)

## Task bank

The generator writes four JSON files into `runs/knowledge_pilot/full_knowledge_evaluation`. `inventory.json` identifies the evaluated revision. `tasks.json` contains English prompts. `evaluator_key.json` contains the exact source locator, assessment rule and pending status for each task. `batches.json` groups tasks by chapter and type in 622 batches of 50 or fewer. Keep the evaluator file separate from the builder session. Supply only the selected evidence reference for evidence interpretation tasks, equally in both arms. Title and figure-order hints are appropriate for the generated source-comprehension tasks. Positive claims about blind symptom retrieval require distinct symptom-only descriptions.

| Task type | Count |
|---|---:|
| Page | 2,361 |
| Section | 9,677 |
| Figure occurrence | 3,782 |
| Code block, table or definition list | 9,625 |
| Blender application | 1,956 |
| Recipe, condition or claim | 509 |
| Workflow or workflow step | 16 |
| Evidence reference | 455 |
| Total | 28,381 |

Prompts use consistent templates populated with actual page, section, card and media locators. The evaluator references the original source for scoring instead of embedding answer prose or inferred measurements. Application prompts describe the fixture and readback to create in Blender. Comparing final behavior requires the evaluated builder to create those fixtures. All task outcomes start pending.

## Reproduce the preparation

```powershell
python -X utf8 scripts/knowledge/render_manual_svg_previews.py
.venv/Scripts/python.exe -X utf8 scripts/knowledge/audit_manual_delivery.py
.venv/Scripts/python.exe -X utf8 scripts/knowledge/build_evaluation_tasks.py runs/knowledge_pilot/full_knowledge_evaluation
```

The audit reconstructed all 2,361 bodies from 2,636 chunks and checked all 3,782 indexed figure occurrences. Its stdio checks matched the original bytes for each media type and the largest figure. The complete glossary also matched after stdio paging. [Audit result](../runs/knowledge_pilot/full_knowledge_evaluation/delivery_audit.json) · [Whole-corpus plan](BLENDER_FULL_KNOWLEDGE_EVALUATION.md)
