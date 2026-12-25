# Catalog and packing pitfalls

Sources and fresh-process evidence: `CATALOG_PACKING_READING.md` and
`evidence/catalog_persistence_5_2_0.json`.

| Failure | Check / repair |
|---|---|
| Saved geometry but missing texture on another machine | Audit external images; explicitly pack required image bytes and save; verify in a fresh process without originals |
| Linked-data Pack mistaken for full texture packaging | Tested `load(link=True, pack=True)` retained geometry but lost external PNG; separately test required resource packing |
| Pack mistaken for editable geometry | Check `is_linked_packed`, `library` and `is_editable`; use intended local-copy workflow for arbitrary edits |
| Metadata catalog path treated as disk path | Keep catalog UUID separate from CDF path and blend-file directory |
| CDF renamed and asset files unnecessarily rewritten | Preserve UUID; change catalog definition path; verify Browser resolution separately |
| Catalog hint assumed writable or authoritative | `catalog_simple_name` is read-only and remained empty here; UUID carries membership |
| Override survives by name but has no usable shape | Inspect Mesh missing flag and vertex count; local Object existence alone is insufficient |
| Source updates expected on unedited axes | A location edit stored an array override in this fixture; check the complete array after source changes |
| Two identical names treated as one prop | Identify override/reference and scene membership; low-level override creation left both in this fixture |
| `.blend` suffix or `_bundle.blend` assumed self-contained | Check actual external dependencies; bundle naming alone does not package anything |
| Path enumeration assumed complete | Combine it with ID/resource checks and source-absent reload; packed IDs can still retain path strings |

## Proposed visual questions and repairs

No renderer was invoked in this batch; these are production checks to pair with
data-level inspection, not tested visual evidence.

- After reopening a delivered scene, do all intended textured props appear? If
  no, distinguish missing Mesh/library from an unloaded image before changing shaders.
- After a source-library update, does each override retain the intended full
  transform? If no, inspect overridden arrays and source/reference values.
- Does the assembly appear only once? If no, inspect both source and override
  collection membership; separate IDs or matching names can conceal duplicates.
- Are the expected assets visible under the intended catalog? If no, verify UUID,
  CDF location/path and Browser library/filter settings; this UI check remains pending.

A good screenshot does not establish portability, independent editing or future
source synchronization. The only tested fully surviving image case here was the
local Append plus explicit image packing fixture; broader packaging is pending.
