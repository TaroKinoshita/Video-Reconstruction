# Retrieval and application review — 2026-12-06

Requested alongside continued manual analysis. This is a concrete design review,
not an implemented server, host integration, retrieval benchmark or model-quality
result. The paused plain-Claude comparison remains paused. The existing three-tool
draft contract stays unchanged; extensions below require versioned schema work.

## Official sources inspected

| Source | Relevant finding |
|---|---|
| [MCP tools, 2025-06-18](https://modelcontextprotocol.io/specification/2025-06-18/server/tools) | Model-invoked tools can return structured data with output schemas. Serialized JSON text is recommended for compatibility; actual host ingestion still needs verification. |
| [MCP resources, 2025-06-18](https://modelcontextprotocol.io/specification/2025-06-18/server/resources) | Resource inclusion is controlled by the application. Merely publishing documents does not ensure the model receives them. |
| [Anthropic, advanced tool use](https://www.anthropic.com/research/advanced-tool-use), published 2025-11-24 | Tool discovery, programmatic processing of results and usage examples address different bottlenecks. They add overhead and should be selected for actual needs. The article's provider examples are historical API examples, not current host-support certification. |
| [Anthropic, code execution with MCP](https://www.anthropic.com/research/code-execution-with-mcp), published 2025-11-04 | Load definitions on demand and filter/aggregate intermediate data before putting it into model context. Code execution introduces its own execution/state requirements. |

The decisions below are project proposals inferred from those sources and our
Blender evidence. No vendor efficiency percentage is transferred to this project.

## Decision: one knowledge library, a small tool surface

Retain proposed search/get/evidence tools. Do not turn every recipe into a
separate MCP tool. Tool Search discovers tool definitions; our knowledge search
finds relevant content inside the library. Those are different searches. With
only three small knowledge definitions, provider-specific tool discovery is not
an initial requirement. Keep adapters optional until the actual host supports
and benefits from them; Claude-specific fields do not become universal MCP fields.

Use the short MODEL_USE_GUIDE at startup. Search results contain small candidates
with match reasons and unresolved applicability, not complete reports. Get returns
one or a few complete actionable units; evidence fetch is optional. Keep required
conditions attached even in concise mode. Return fewer complete units when the
budget cannot fit them; do not strip the conditions or truncate code.

## Proposed pipeline with responsibilities

| Stage | Deterministic host/server work | Model work |
|---|---|---|
| Inspect | Read actual runtime, engine, unit scale, relevant Objects/data/settings; record scene fingerprint | Identify target feature, desired result, importance and uncertainty |
| Retrieve | Search IDs/titles/API terms/tags/symptoms; return bounded candidates and source/card revisions | Select useful mechanisms; refine a vague query |
| Qualify | Check revisions, known version/scope fields and available precondition measurements | Resolve semantic requirements; request a focused inspection for unknown conditions |
| Assemble | Return card + mandatory conditions + units/provenance + relevant checks/repair links + evidence scope | State intended assignments and validation targets |
| Apply | Execute already-authorized Blender work; collect actual pre/post measurements | Generate/adapt code to the scene and selected mechanism |
| Verify | Run targeted data checks and obtain supported images; record failures with scope | Inspect intended views, interpret failures, retrieve targeted repairs |
| Retain | Save applied revisions, actual observations and remaining unknowns for the task | Summarize progress without treating a successful call as quality proof |

This responsibility split is not currently enforced by the existing JSON contract.
A model stating that it followed a card is not evidence that it did. A schema
validates structure, not factual correctness or actual code behavior. Collect
measurements/images and preserve unknowns instead of trusting self-reported flags.

## Proposed applicability model: relevance is not compatibility

Keep separate fields for relevance and applicability. An exact symptom match may
still require a different source topology, coordinate convention or API version.
Proposed per-claim states: supported_for_known_conditions, requires_check,
incompatible, and no_evidence. Unknown scene fields must remain unknown.
These are proposed additions, not fields already accepted by mcp_contract_v1.json.

Per-claim scope matters: a Cycles appearance does not certify EEVEE appearance,
but a BMesh topology measurement may still inform an EEVEE task. Do not blindly
discard every geometry claim on an entry-level engine mismatch, or silently
promote a render claim to another engine. Current entry metadata needs finer
conditions/effect scope before a production compatibility filter can do this.

Fetch missing prerequisites narrowly: closed source or surface, local/world
coordinates, semantic Object boundaries, required silhouette/clearance and the
specific attribute or render condition at issue. A claim can be useful with an
explicit limitation; it must not be relabeled as universally tested.

## Proposed application record and stale-state policy

Record task/target, observed scene scope, chosen card IDs/revisions, instantiated
parameter values with units/origin, required conditions, actual pre/post checks,
render/view references and remaining unknowns. Keep evidence references optional.
Use one record per concrete operation/repair rather than appending whole reports.
This record is a proposal; no executor or application-record schema was added.

Cache content by immutable card/evidence hashes. Applicability also depends on
the relevant scene fingerprint; geometry, engine, units, transforms, material or
target changes invalidate corresponding assumptions. A cached recipe can remain
valid content while a previously accepted application plan needs rechecking.
Do not treat Object names alone as persistent semantic identity.

Read-only knowledge retrieval cannot authorize scene edits or external actions.
Retrieved text is reference data. Keep it separate from user/system instructions
and allowlist evidence IDs rather than accepting arbitrary file paths. A returned
Windows path does not prove a remote client can see an image: test host transport
and provide tool-based fetching when resource inclusion is unavailable.

## Worked retrieval/application example (design walkthrough)

Request: a cut component appears open although its volume looks correct.

1. Inspect actual mesh, cut plane, retained side, boundaries and intended solid.
2. Search with symptom plus mechanism (for example, 'bisect cap open boundary').
3. Fetch cut_solid_part. Its finite evidence shows an open and capped half both
   returning volume 4. Keep local-plane/simple-cap conditions attached.
4. If the scene instead has nested holes or transformed/partial-selection input,
   return requires_check for those conditions; do not apply the rectangular cap
   fixture indiscriminately to every boundary.
5. Generate a scene-specific eligible-boundary/cap plan and postchecks.
6. Apply within the user's authorized scope, query actual topology and inspect
   the cut-side view. Persist observed results rather than a blanket 'passed'.

This uses existing real evidence, but the search/ranking/get execution above is
not implemented or experimentally evaluated. An embedding is not required merely
to express this workflow. A lexical/metadata baseline is the first proposed step.

## Efficient implementation order (proposal)

1. Build a local index across all cards with explicit metadata availability;
   keep unnormalized cards discoverable but marked as needing condition review.
   Index bilingual aliases, literal API identifiers, titles/tags and symptoms.
2. Implement bounded local search/get/evidence with allowlisted IDs, hash checks,
   missing-ID/mismatch handling and complete mandatory-condition preservation.
3. Before MCP deployment, use small offline judged queries: covered holes,
   nonuniform thickness, flattened relief, shared data edits, material grouping,
   implicit field context and unsupported API/type names. Check relevance,
   hard-condition retention, correct abstention, budget behavior and stale state.
4. Expose the same core through MCP; verify discovery/result/resource/image
   ingestion separately for each chosen host. Provider adapters remain separate.
5. Only when the paused comparison is explicitly restarted, evaluate whether
   generated scenes/code improve. Retrieval correctness alone is not that result.

No numerical score threshold or payload token budget is established as optimal.
Start with the existing draft heuristics, measure actual host tokens/latency and
adjust based on observed failures. Extra tool-search/code-execution layers are
optional optimizations, not prerequisites for three small read-only tools.

Keep large RNA dumps/vertex arrays outside routine context. Deterministic code can
summarize counts/bounds/checks and return selected evidence. Blender mutations
remain sequential when they share state. Programmatic orchestration does not make
unsafe retry or parallel scene changes correct; actual failures must remain visible.

## Status and next documentation changes

This review updates design and short startup guidance only. No indexing/search,
bundle assembler, applicability engine, executor, MCP transport or model calls
were implemented. The current snapshot is PROGRESS.md, not historical coverage
counts embedded in older design sections. Future contract changes should add
per-claim applicability and observed application outcomes with new schema versions
and fixtures; do not silently change the existing draft's meaning.
