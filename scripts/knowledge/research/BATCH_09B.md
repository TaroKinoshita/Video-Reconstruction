# Batch 09B: catalog identity and saved dependency persistence

Completed 2026-12-06 JST. All saved research is in English.

## Reading and verification

Four new complete articles: Asset Catalogs, Asset Browser, Asset Libraries
preferences, Packed Data. Seven supplied raster figures inspected. The transparent
light catalog diagram was additionally viewed over white; originals unchanged.
Preferences is a narrow import-policy prerequisite outside initial priority.

Read-only Blender MCP confirmed the installed 5.2.0 LTS executable and live state.
Seventeen separate background processes used factory startup and disabled automatic
script execution. Only original research files were saved/opened: five client
modes, with fresh baseline, source-change, and source/image-unavailable reads.
No renderer was invoked. Live Scene/file remained untouched.

## Findings supported by actual fresh opens

| Case | Source changed | Source blend and PNG unavailable |
|---|---|---|
| Link | Updated vertex z=.3 m and Object x=.2 m | No scene Mesh Objects; missing library |
| Append/external PNG | Kept original z=.1 m | Mesh retained, image unavailable |
| Append/explicitly packed PNG | Kept original z=.1 m | Mesh and 4x4 image/first red RGBA retained |
| Low-level linked-data Pack | Kept original z=.1 m | Noneditable linked-packed Mesh retained; external image unavailable |
| Transform override | Mesh updated; complete stored location array retained | Override Object remained, missing Mesh had zero vertices |

1. Local geometry does not mean external textures are embedded. The tested
   `image.pack()` plus save survived absence of both original files.
2. `libraries.load(link=True, pack=True)` preserved linked-packed data while the
   external PNG remained a separate dependency. `ID.is_linked_packed` exposed this;
   Library `packed_file` alone did not identify it. The separate File > Pack
   Linked Libraries operator was not executed, so its storage behavior is pending.
3. An override's z edit preserved its whole location array, including x=0 despite
   reference x changing to .2. Do not promise per-axis source following.
4. The low-level override call left reference and override scene memberships in
   this fixture; names alone cannot distinguish them. Duplicate-placement cleanup
   remains a production implementation task.
5. Catalog UUID and preferred APPEND metadata survived opens. Renaming a hand-
   written CDF path with the same UUID left stored membership unchanged. This does
   not certify Browser catalog parsing/display/save/merge. The read-only simple
   name stayed empty in this path. Actual metadata enum included APPEND_REUSE;
   UI exposure was not verified.

## Deliverables and limits

`CATALOG_PACKING_READING.md`, `CATALOG_PACKING_PITFALLS.md`, two concise cards,
background worker/driver, checkpoint/metadata builders, hashed fixtures/logs/API
and raw persistence evidence. The two metadata records add five claims with eight
resolved references. Seven registries now cover 17 of 48 cards with 69 references.
No knowledge MCP server, retrieval ranking/provider integration or model evaluation.

Source unavailability used exact fixture-only renames within the workspace;
`finally` restored both originals. No assets downloaded, external model calls,
commits or pushes. Background extension-cache write attempts outside the workspace
were denied and logged, as was a Material.use_nodes future-deprecation warning.
Every process exited zero. No permission escalation or preference save was needed.
Live final state: Scene `Scene`, empty filepath, three Objects, Linear Rec.709;
no fixture-named data in the inspected categories.

The probe is one triangle Mesh, one image-node material and one 4x4 FILE PNG.
No nested library, arbitrary resource packaging, unpack/overwrite, directory
relocation, resync, animation, Browser drag/drop/publication, previews or renderer
appearance certification. Visual questions and proposed production audit remain
explicitly untested/inference. The plain-Claude comparison remains paused.

## Cumulative checkpoint and next bounded work

144 entire-text articles; 131 include all supplied figures. Initial-priority text
132/987 (13.37%); text plus figures 120/987 (12.16%). Twelve entire-text articles
are outside initial-priority prefixes. Extraction 2,361/2,361, final renders 139,
display PNGs 145, cards 48. Thirteen earlier articles retain pending SVG figures.
No weighted overall completion percentage is claimed.

Next: 07A, curve bevel/taper and Curve-to-Mesh prerequisites for editable pipes,
trim and stems, using bounded geometry diagnostics. Library publication/nested/
resource/override edge cases remain attached to sources in the reading ledger.
