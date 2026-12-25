# Whole-corpus Blender knowledge evaluation

The [delivery and task-bank guide](BLENDER_FULL_EVALUATION_PREPARATION.md) records the generated tasks and the current MCP entry point.

The unit of coverage is each saved manual page, its substantive sections and supplied figures, each recipe and its conditions and claims, each workflow, and each registered evidence reference. Keep an explicit outcome for every item. The chapter breadth includes interface and data management, modeling, sculpting, materials, lighting, animation and rigging, physics, compositing, editing, import/export, scripting, extensions and troubleshooting.

## What to build

Build an evaluation suite of small Blender files, diagnostics and source-based questions. A modeling item can require an editable object with a measured result. An animation item can require an editable action and a frame-by-frame check. A color-management item can require a controlled render. A reference or troubleshooting item can require locating the applicable information and explaining the diagnostic choice. Navigation, duplicates and index pages receive traceable reference checks. Every figure gets a reference check and figures with unique technical information also get a visual interpretation task.

## Coverage and comparison

1. Freeze the corpus and generate the inventory. Expand its headings and figure entries into individually identified checks. Record source anchors and which check covers each substantive section and card condition. Multiple items may share one fixture where each has a distinct scored outcome. Preserve editorial and navigation items as reference checks and mark environment-dependent items as blocked when their requirements are missing.
2. Verify delivery through the assisted model's tools. Each item must be retrievable with sufficient context for its check. The current MCP summaries and excerpts require a route to the exact section and original figure where the answer depends on them. A local path or a successful lookup alone records discovery. Verify the client can actually read the referenced material before scoring its use.
3. Use a staged protocol for each eligible item. Test discovery with a symptom or goal, interpretation with an independent expected answer or visual feature, and execution wherever the source specifies observable behavior. Keep the two builders on the same model, tools, inputs and budget. Enable the frozen corpus and application guidance for the assisted builder. Hide unit IDs, expected values, answer artifacts and prior builder outputs. Score final behavior separately from retrieval. For cases requiring multiple competencies, attribute each outcome to its recorded check and count it once.
4. Report pass, fail, needs review, or blocked by stage and item. Include the evidence, predicted versus actual outcome, model and corpus versions, time and tool usage. Publish unresolved items and denominators per chapter so strong results in one chapter cannot mask missing coverage elsewhere. Treat a successful build on a single fixture as evidence for those tested settings.
5. Run the existing [scene comparison](BLENDER_LLM_COMPARISON_PLAN.md) after the coverage work to assess whether the competencies combine into strong production results.

Generate the inventory from the repository root.

```powershell
.venv/Scripts/python.exe -X utf8 scripts/knowledge/build_evaluation_inventory.py runs/knowledge_pilot/full_knowledge_evaluation/inventory.json
```

The inventory is the coverage denominator. Task authoring, full-source delivery verification, and model trials have their own results and completion criteria.
