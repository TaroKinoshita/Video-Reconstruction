# Batch 09A: asset reuse and editable dependency boundaries

Completed 2026-12-06 JST; saved research is in English.

## Reading and actual checks

- Entire Asset Libraries Introduction, Link & Append, Library Overrides articles.
- Both supplied PNGs inspected; no SVGs or other figures supplied by these pages.
- Live Blender 5.2.0 LTS through MCP: one original local fixture, 13 data-level
  cases plus asset marking/clearing/filtering, selected-ID file export and cleanup.
- Thirteen cases: append, append again, reuse after default appends, unique Mesh,
  unique Material, reuse enabled from start, link, local collection-instance owner,
  indirect Make Local attempt, local Object copy, local dependency copies,
  override hierarchy, and actual transform/Edit Mode attempt.
- Three complete probe executions: initial diagnostic, corrected ownership test,
  final run with per-dependency reuse identity measurements. Final evidence is
  `evidence/library_probe_5_2_0.json`; initial trial retained separately.
- No renders. Data ownership/editability cannot be established from appearance.

## Useful findings

1. A clean append created local data but preserved Mesh sharing inside the prop
   collection. Editing one Object's vertex affected the second Object.
2. `reuse_local_id=True` reused Mesh/Material across imports while Collection
   and Object identities remained distinct. Do not equate reuse with isolation.
3. Copying Mesh alone retained Material sharing. Explicit Object/Mesh/Material
   copies produced local data and left the source vertex unchanged.
4. An indirect Object's `make_local()` attempt remained linked in the tested
   Collection graph. Read back the returned ID before assigning dependencies.
5. A local collection-instance owner was movable with linked contents. A local
   override Object was also movable, while its Mesh/Material remained linked.
   Actual Edit Mode entry failed even though operator polling passed.
6. Asset marking/clearing controlled metadata; clearing did not remove geometry.
   Export expanded the requested Collection's tested Object/Mesh/Material graph.

## Deliverables and limitations

`LIBRARY_READING.md`, `LIBRARY_PITFALLS.md`, two cards, source probe, hashed
manifest/API/probe evidence, and two local metadata entries with six resolved
claim references. All six registries now cover 15 of 46 cards and 61 references.
No knowledge MCP server, retrieval ranking, provider adapter or model evaluation.

Scope is a static local fixture with two Objects and one shared Mesh/Material.
Catalogs/browser publishing, nested libraries, images/packing, relative paths,
save/reopen, source reload/relocate, missing references, animation and resync
remain pending. Proposed visual checks and production ownership audit are
explicitly unimplemented/inference. No downloads or external model calls.

The original Scene, empty filepath, three Objects and Linear Rec.709 working
space remained. Every original ID in the six touched categories was retained;
no new research IDs remained. The user's file was never saved or reopened.

## Cumulative checkpoint and next step

140 complete-text articles, 127 with all supplied figures inspected; initial
priority text coverage 131/987 (13.27%), text plus figures 119/987 (12.06%).
Extraction remains 2,361/2,361; final renders 139; display PNGs 145; cards 46.
These are coverage/work counters, not a weighted overall completion percentage.
Thirteen earlier text-read articles retain pending SVG figures.

Next bounded batch 09B: Asset Browser/catalogs/import methods, dependency
packaging and a separate source/persistence audit with original local fixtures.
Other pending modeling/GN/Cycles/Cloth and SVG work stays in the ledger.
