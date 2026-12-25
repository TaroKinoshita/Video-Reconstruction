# Feedback01 response: reading, weak-area cards and faster delivery

2026-12-06. The user requested continuing BOTH remaining priority-manual reading
and weakness-focused cards, plus knowledge retrieval/application improvements.
Six more priority articles/all16figures read:253/987(25.63%). Remaining734articles
continue; no claim that reading coverage predicts visual quality.

## Available now

- `straight_veneer`: separate from the existing distorted-ring diagnostic.
  Quiet straight-grain goal, part-axis/scale/pixel-spacing checks, bounded
  two-panel Cycles comparison. Original `procedural_wood` points to it.
- `broadleaf_houseplant`: explicit leaf sections, ridge/arch/droop, seeded24leaf
  construction, independent Object/mesh identities, evaluated closure checks,
  inspected front/rear views. Generic shape/uniform green; species, veins,
  translucency, convincing material and hollow planter remain open.

69cards total,38normalized,46source readings;115retrieval units. Numbers on the
new cards are inferred diagnostic choices, not botanical/wood-industry defaults.
Three final comparisons/six physical renders including an initial revised pass;
saved .blend files reopened. No new external Claude/model test was run here.
This does not prove a D02 improvement. Images/artifacts:
`runs/knowledge_pilot/feedback_01/`; notes: research `FEEDBACK_01_READING.md`.

## How to retrieve quickly

Same core via MCP or shell. Pilot version is now0.2; restart an existing MCP
process to load the new corpus snapshot. No external Claude launch is needed:

```powershell
& ./.venv/Scripts/python.exe -X utf8 scripts/knowledge/query.py search 'straight furniture veneer' --include-recipe
& ./.venv/Scripts/python.exe -X utf8 scripts/knowledge/query.py get broadleaf_houseplant
```

In MCP, search accepts `include_recipe:true`; it returns the complete top
candidate alongside a compact candidate list. This saves a separate get when
the top result is relevant; it does not automatically choose for the task.
Get accepts at most3IDs, now with an explicit actionable error. Default
`detail:application` omits search-only/duplicated metadata, retains conditions,
ALL claims/flags/references and source hashes; `detail:audit` returns original
metadata. Evidence is resolved/cached on demand instead of loading every raw
section at startup.13unit tests and5real stdio checks passed.

Three warm local samples: core startup median0.347s→0.066s; same UV response
9236→8831bytes despite added usage guidance. This is not a Claude task/token/
credit measurement. Lexical retrieval ranking has not been broadly evaluated.

## Applying safely and usefully

`usage_gate` now returns before-use questions and records to save. New cards
have concrete checks for part axes/texture binding/visible spacing, leaf relief,
evaluated topology, attachments and individual editability. Other cards have
generic checks pending normalization. Gates are guidance; the execution service
does not enforce them. Please record actual observed conditions/postconditions
and remaining unknowns, rather than only card IDs or a checked status label.

## Next development priorities

Printed/woven patterns, aged surfaces, mood lighting and low-cost window-depth
controls, alongside continued priority reading. D02 can track development, but
different tasks are needed before generalizing. Preserve prompt/model/render
budget, actual retrieval/application traces, elapsed time and token/cost data.
The earlier two tests used shell/core and CLI Blender; keep that separate from
Claude-over-MCP validation. No request in this report authorizes a model run.
