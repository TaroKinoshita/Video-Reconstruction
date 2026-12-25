# Claude Code / Blender knowledge test environment

Use `blender_manual_read` with the source ID for complete article text and original figures.
The [full evaluation preparation guide](../../../docs/BLENDER_FULL_EVALUATION_PREPARATION.md)
describes paging, media and the task bank.

Use the [shared Claude and GPT guide](../../../docs/BLENDER_KNOWLEDGE_REVIEW_2026-12-14.md)
for current evidence, retrieval behavior, and application checks. The pilot also
supports ordered chair-throw and painted-housing checks via `include_workflow`.
The 0.1 and 0.2 counts below describe earlier snapshots.

The current knowledge server is 0.3. See `../research/PROGRESS.md` for corpus size.
For a window task spanning sunlight, exterior and glass, or curtains and lighting, pass
`include_workflow: true` to `blender_knowledge_search`. This retrieves related
cards in diagnostic order when the top match belongs to the curated sequence.
Each step retains its own evidence, conditions and scope. Use
`include_recipe: true` for one card and restart an existing server to load the
new snapshot. The shell adapter accepts the same option:

```powershell
& ./.venv/Scripts/python.exe -X utf8 scripts/knowledge/query.py search 'window glass sun patch disappears' --include-workflow
& ./.venv/Scripts/python.exe -X utf8 scripts/knowledge/query.py search 'window shadow softness and practical lamp pool' --include-workflow
```

Protocol verification and payload sizes are recorded in
`../research/evidence/feedback_07_delivery.json` and `../research/evidence/feedback_12_delivery.json`.

Prepared 2026-12-06. English artifacts. Latest pilot0.2 changes:
69cards(38normalized)+46source readings=115units, complete top-candidate search,
concrete usage questions, compact application get and lazy/cached evidence.
13unit tests/5additional real stdio checks passed. See the research
`FEEDBACK_01_READING.md` and `evidence/feedback_01_delivery.json`.
Claude reported two shell/core development comparisons separately; they did not
use this launch script or MCP execution. No new model run was launched inF01.
This is a local pilot, not a production knowledge service or completed quality study.

## Start

In PowerShell, from the repository root:

```powershell
& ./scripts/knowledge/pilot/launch.ps1
```

The script starts a dedicated hidden/background Blender 5.2.0 LTS, then opens
Claude Code interactively with ONLY the two configured MCP services. It changes
no global Claude configuration or Blender preferences. It passes explicit local
host settings to enable exactly these two project servers; normal tool-operation
permissions remain in force. Starting Claude may require existing account login.
No credentials are stored in the repository. No permissions-bypass mode is used.

Ask Claude to run `DEV_TASK.md` only when ready for a model test. `launch.ps1 -Bare`
uses the same Blender execution service without the knowledge service. Start
separate fresh sessions/runs with the same model and prompt. The launcher can
load normal Claude project instructions; this is a development comparison, not
a fully controlled benchmark harness. Do not use global or other MCP tools.

```powershell
# Local unit tests, no model calls:
& ./.venv/Scripts/python.exe -X utf8 -m pytest tests/test_knowledge_pilot.py -q
# Start and protocol/render smoke, no model calls:
& ./.venv/Scripts/python.exe -X utf8 scripts/knowledge/pilot/manage.py start
& ./.venv/Scripts/python.exe -X utf8 scripts/knowledge/pilot/smoke.py
# Stop only the owned Blender pilot:
& ./.venv/Scripts/python.exe -X utf8 scripts/knowledge/pilot/manage.py stop
```

Restricted agent shells can block localhost connections. Run the smoke from a
normal local terminal, or with an explicitly authorized local-network execution
context. An initial refusal/timeout does not prove Blender is absent. `serve`
keeps the launcher attached when a host cleans up child processes on exit.

## Available tools and content

- `blender_knowledge_search`: small lexical/alias candidate list and scope labels.
- `blender_knowledge_get`: 1–3 complete units with conditions, all claims and hashes.
- `blender_knowledge_evidence`: exact registered JSON reference/pointer, never an arbitrary file.
- `blender_pilot_status`: actual runtime/engine/file/scene query.
- `blender_pilot_execute`: existing blend-ai restricted-import bpy execution.
- `blender_pilot_image`: real image content, only pilot PNG files under 8 MB.

115 units:69cards(38normalized,31review-required), plus46source readings.
307reference occurrences resolve to290unique registered
references. Cards are complete, at most 30 lines. The server preserves conditions
and refuses oversized output rather than silently truncating. Search is a local
lexical baseline, not a model-quality/ranking-validated system. No embeddings,
remote services, downloads, provider API keys or new packages are required.
The `0.2-pilot` tools intentionally do not claim the old `1.0-draft` bundle schema.

For a specific symptom/object, pass `include_recipe=true` to search to receive
one complete top candidate immediately. Default get detail is `application`;
`detail=audit` returns original metadata. All conditions/claim flags/references
and source hashes remain. `usage_gate` names concrete before-use checks and
required records; it is guidance, not execution blocking or proof of compliance.
More than3getIDs gives an actionable error. A persistent MCP process loads its
corpus snapshot at startup; restart it after publishing new cards/reading notes.
Shell use without external Claude processes is also available:

```powershell
& ./.venv/Scripts/python.exe -X utf8 scripts/knowledge/query.py search 'straight furniture veneer' --include-recipe
& ./.venv/Scripts/python.exe -X utf8 scripts/knowledge/query.py get broadleaf_houseplant
```

Scope assessment is conservative: 5.2.0/CYCLES evidence is not silently promoted
to 5.2.3 or EEVEE. Matching runtime and engine still does not establish geometry,
device, material, transform, binding or goal applicability. Source-only units
never acquire API/numeric/visual flags from neighboring tested cards.

## Verification completed

At initial0.1 setup, eight unit tests passed. The real stdio client passed twelve checks covering
discovery, Japanese query, complete condition-bearing get, evidence/path/schema
boundaries, Blender status, build, Cycles render, save/reopen, MCP image content
and image-path restriction. Claude Code 2.1.289 reported both servers Connected
with the supplied host settings. This confirms host discovery, not model usage.

The scripted fixture has three independently editable closed mesh parts with
zero boundary/nonmanifold edges, explicit named UV binding and retained bevel.
`runs/knowledge_pilot/smoke_report.json`, `smoke.blend`, `smoke.png` are outputs.
The image was visually inspected: checker and rounded edge visible, two props
on a slab. It is not a full closed room or a demonstration of quality improvement.

Setup debugging: restricted-shell connection attempts failed/refused/timed out;
authorized local-network execution connected. Four small render invocations
occurred during setup, three before final passing readback. Parser initially
assumed stdout was JSON-only, then readback comparison needed stable object
ordering and normalized Windows path separators. These were harness issues,
not Blender geometry failures; the original progress render count excludes all
pilot setup renders. Expected invalid-path negative tests produce tool errors.

## Installed dependencies and portability

Repository `.venv`: Python 3.13, mcp 2.3.0, jsonschema. Installed Claude Code:
2.1.289. Blender binary: `C:/Program Files/Blender Foundation/Blender 5.2/blender.exe`.
Existing addon/client source: `C:/Users/kinos/Claude/blend-ai` (1.3.0). The pilot
loads these local sources without copying/installing the addon. The background
bootstrap pumps the addon's main-thread queue explicitly; UI-only operations
are outside this test. Paths are machine-specific; edit `.mcp.json`,
`bare.mcp.json`, `manage.py` and `execution_server.py` on another machine.

## Official implementation references

Checked 2026-12-06: [Claude Code MCP configuration, explicit settings and project scope](https://code.claude.com/docs/en/mcp),
[official Python SDK low-level server](https://py.sdk.modelcontextprotocol.io/advanced/low-level-server/).
Local CLI help and installed SDK signatures were also inspected. These sources
support transport/configuration choices; our own smoke report supports local
execution claims. No external model-quality claim follows from either source.
