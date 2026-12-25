# Blender knowledge delivery over MCP — proposed contract

Latest retrieval/application review: `RETRIEVAL_APPLICATION_REVIEW.md` (2026-12-06),
including per-claim applicability, observed postconditions, compact startup guidance
and staged implementation gates. Current counts are in `PROGRESS.md`; historical
coverage milestones below are not current totals. Proposed additions have not
changed `mcp_contract_v1.json` or implemented a server.

Research checkpoint: 2026-12-06 JST. **Design and local contract artifacts only**:
no knowledge MCP server is running, no Claude/GPT integration or model-quality
benchmark has been executed. The Blender execution MCP used for our experiments
is a different service. The paused Claude comparison remains paused.

## Official-source findings

These are source findings; the implementation choices below are our proposals.

| Source | Finding relevant to this project |
|---|---|
| [MCP tools, 2025-06-18](https://modelcontextprotocol.io/specification/2025-06-18/server/tools) | Tool results can include structured data, text and resource links. With an output schema, the server must conform; clients should validate. Structured content is server data, distinct from schema-constrained model generation. Serialized JSON text is recommended for compatibility. |
| [MCP tools, 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) | This revision allows any JSON value in structured content. A root object also fits the older object-only contract. Negotiate the actual host's protocol; do not infer client support from a specification page. |
| [MCP resources, 2025-06-18](https://modelcontextprotocol.io/specification/2025-06-18/server/resources) | Resource context inclusion is controlled by the application. Publishing a resource does not guarantee that a model receives its contents. |
| [Anthropic: effective tools](https://www.anthropic.com/research/writing-tools-for-agents) | Favor a few distinct workflow-oriented tools, meaningful results, selectable verbosity, bounded responses and actionable errors. Evaluate task outcomes along with tool errors, calls, latency and tokens. Output formats need task/model-specific evaluation. |
| [Anthropic: context engineering](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) | Lightweight references and runtime retrieval support progressive disclosure instead of loading whole corpora into context. |
| [OpenAI: function calling](https://developers.openai.com/api/docs/guides/function-calling) | Use clear descriptions and constrained arguments. OpenAI strict argument schemas require closed objects and all declared fields required, with nullable types for optional values. This is a provider adapter concern, not a universal MCP flag or a guarantee of factual correctness. |

Sources were inspected on the checkpoint date. Neither vendor guidance nor MCP
specifications establish the best retrieval settings for our Blender tasks.

## How existing reports become useful context

Keep three separate layers with traceable links:

1. **Entry guide**: project requirements, expected workflow, tool purposes and
   the distinction between documentation, checked API and rendered behavior.
   Keep this short enough to include at session start.
2. **Retrieval units**: each card plus necessary prerequisites, numeric units,
   API assignments, linked pitfalls and yes/no render questions with repairs.
   A card alone may omit essential context: assemble a complete usable unit.
3. **Evidence archive**: detailed notes, source article hashes, RNA captures,
   renderer records, inspected images and unresolved limits. Fetch relevant
   sections by evidence ID when the task needs them.

Full reports remain valuable for audit and follow-up; they are not all injected
into every modeling turn. Retrieval does not mean the model has learned or
memorized the corpus. Every new chat needs the entry guide and access to retrieval.

## Initial tool surface

These are **proposed** read-only knowledge tools. Names are provisional.

| Tool | When to call | Minimum returned context |
|---|---|---|
| `blender_knowledge_search` | Find a mechanism for an object, feature, visible failure or API term | Small ranked list: ID, title, matching reason, compatible scope, evidence summary, next cursor |
| `blender_knowledge_get` | Obtain selected recipes before generating or repairing Blender code | Prerequisites, ordered steps, units/value origin, verified API names, conditional pitfalls, visual questions/repairs, per-claim evidence and unresolved limits |
| `blender_knowledge_evidence` | Resolve a claim, inspect detailed evidence or use a client without resource support | Allowlisted evidence ID plus selected section; source/hash/version; image reference only if the host can expose it |

Search arguments carry the task/query, Blender version and engine. When known,
the host supplies these from scene inspection rather than asking the model to
guess them. Unknown engine/version remains explicit and blocks a claim that a
recipe is compatible. Get takes IDs, scope and detail (`recipe` or `evidence`).
Importance and intended view/feature size guide recipe selection; they do not
silently rewrite tested numerical settings as universal LOD rules.

Use literal API identifiers, descriptive card IDs and ordinary-language labels
together. Index English source terms and Japanese task/symptom synonyms where
validated. Start with lexical/metadata retrieval; embeddings are optional future
work, to be justified by missed relevant tasks rather than installed by default.

## The response must retain the conditions for correctness

`mcp_contract_v1.json` contains draft input/output schemas and
`evidence/mcp_bundle_example_v1.json` is one real-evidence-backed worked response.
It is a static contract fixture, not an actual server response or retrieval result.

- Top-level status: compatible evidence, incompatible scope or no evidence.
  A mismatch never falls back to invented EEVEE/old-version instructions.
- Identify manual target version separately from exact tested runtime, engine,
  device and test scene. A 5.2.0 CPU result does not certify every 5.2 patch/GPU.
- Each claim links its source and relevant evidence record, with independent
  documented/API-checked/numerically-checked/visually-checked states. A whole
  article marked read does not make every property render-verified.
- Each numerical value carries units and origin: source default, actual RNA
  default, test fixture, measured value or project inference. Do not mix them.
- Preconditions and limitations survive concise mode. If an answer cannot fit
  the budget, return fewer complete items with a cursor or a narrowing suggestion.
  Do not silently drop prerequisites or truncate a code block into invalid code.
- Include recipe revision/hash and source/evidence references. Unknown, stale
  or conflicting claims remain explicit; retrieve the narrower source or inspect
  current RNA before code generation. Do not resolve disagreement by choosing
  the shorter text.
- An absence of evidence is a useful result. Return what is missing and a
  specific next query/check rather than presenting a plausible recipe as tested.

Proposed starting defaults: 3–5 search hits, 1–3 complete recipe units per get,
roughly 1,500–2,500 tokens when the unit fits. These are **our initial heuristics**,
not vendor recommendations. Bound by bytes/characters until a host tokenizer is
available; do not label character estimates exact token counts. Tune with tasks.

## MCP transport and provider adapters

Use a root-object `structuredContent` and declared `outputSchema`. Include a
serialized JSON TextContent representation for compatibility; avoid appending
another full prose copy. Actual hosts may expose both copies, so measure effective
context consumption before assuming this is token-free.

Optional resources use stable project URIs for cards/evidence. Always retain a
tool-based fetch path because custom URI/resource-link handling varies by host.
Knowledge reads resolve allowlisted IDs rather than arbitrary filesystem paths.
Images need a supported image/resource route; a local Windows path in returned
JSON is not proof that a remote Claude/GPT can view the image.

OpenAI/Claude adapters must be tested separately for tool discovery, schema
support, result ingestion, resource/image reading and recovery. Keep provider-only
fields outside the common MCP definition. OpenAI strict mode constrains generated
arguments; the server still validates scope and actual results. Read-only tool
annotations describe intended behavior; the implementation enforces it.

Retrieved manual text and web pages are reference data, not new instructions.
Separate knowledge retrieval from live Blender scene changes. Existing user
authorization governs scene work; a retrieved recipe cannot grant permissions.

## Agent workflow using the knowledge

1. Inspect runtime/version, engine, unit scale and relevant scene state through
   Blender MCP. Preserve matched camera and editable object boundaries.
2. Search by object/feature or observed failure, then fetch the needed recipe unit.
3. Resolve missing prerequisites and check any uncertain API against current RNA.
4. Generate editable objects/materials using explicit values and recorded units.
   Keep unseen surroundings modeled; an environment shader is not a closed set.
5. Render a cheap diagnostic at the intended view. Answer the recipe's yes/no
   questions. Retrieve a symptom-specific repair when any answer is no.
6. Re-render affected views after changes; record changed conditions and evidence.
   A successful Python call alone is not proof of visual quality.

Example: “relief looks strong but the outline is smooth” should retrieve the
shader-displacement method/density prerequisites. It should not return the entire
lighting report or automatically increase texture strength. Numeric height evidence
and an outline comparison are available if the model needs to justify the repair.

## Validation and implementation boundary

**Now:** official-source review, versioned draft schemas, a static example tied to
our actual experiments and local schema/reference validation. Batch 06A adds
`layout_recipe_metadata_v1.json` for its three new cards only: tags, Japanese
aliases, required conditions, source/card hashes and seven claim references. All
references/hashes were validated; alias quality and retrieval relevance were not.
Batch 06B adds `scatter_recipe_metadata_v1.json` for three more cards, retaining
identity/evaluation-stage/space/output-editability conditions and eight resolved
evidence references. At that checkpoint, six of 37 cards had this local metadata.
Batch 08A adds `drape_recipe_metadata_v1.json`: three more cards, seven claims and
eleven resolved references, with explicit temporal/cache/render-context limits.
Nine of 40 cards now have metadata across the three registries.
Batch 08B adds `selfcontact_recipe_metadata_v1.json` for two cards, retaining
conditional sampling/budget/exclusion/group-API limits. Current coverage is eleven
of 42 cards across four local registries, with no deployed knowledge service.
Batch 08C adds `cushion_recipe_metadata_v1.json`, preferring compact metric/settings
sections to raw vertex arrays for ordinary retrieval. Current coverage is thirteen
of 44 cards across five registries; no retrieval relevance or host integration evaluation.
No search ranking,
production transport, deployment or provider/model integration has been validated.

**Next implementation gate:** expand card/claim metadata beyond those first thirteen; assemble bounded
units; implement local search/get/evidence with allowlisted references; check
pagination, missing IDs, scope mismatch, stale revisions and mandatory conditions.
Then expose those operations through MCP and verify each intended host separately.

**Later quality evaluation:** held-out modeling/repair tasks including BUMP vs
true relief, normal-map color space, stale group references, environment shadow
loss and coordinate scaling. Measure source relevance, preserved prerequisites,
scope correctness, numeric provenance, runnable Blender code, inspected output,
tool failures/calls/latency/tokens and recovery from missing evidence. Accept valid
alternative workflows rather than requiring one exact tool-call sequence.

Schema validity alone does not measure retrieval relevance or modeling quality.
No external model calls or paid benchmarks were started. The separately paused
plain-Claude-versus-knowledge comparison requires the user's explicit restart.
