# Catalogs, import policy and portable data

Batch 09B, 2026-12-06 JST. Offline manual 5.2; runtime 5.2.0 LTS.
Entire articles read: Asset Catalogs, Asset Browser, Asset Libraries preferences,
Packed Data. Seven supplied raster figures reviewed. The transparent light-theme
catalog diagram was also composited over white for legible text; the original
bytes are unchanged. No SVGs supplied by these pages. Hashes are in the manifest.

## Catalog identity and storage (documented)

A catalog hierarchy is independent of blend-file directory structure. An asset
has at most one assigned catalog; tags can support other search dimensions.
Selecting a catalog also includes its descendants. Catalog UUID, not its visible
path, is the stored identity; renaming/moving a catalog need not rewrite asset
blend-files. The optional simple name is a human recovery hint, not that identity.
Unassigned removes membership. Node assets may extend menus through catalog paths;
the documented Geometry Nodes/Compositing root conventions affect submenu routing.
This is not a general relationship between all file paths and all editor menus.

Catalogs have a separate Save operation. The documented definition file is
`blender_assets.cats.txt`, with a `~` backup when the UI saves changes. UTF-8 lines
use `UUID:path:simple name` after `VERSION 1`; comments/blank lines are ignored.
Paths use `/`, disallow `:` and backslash, and have no empty components; they are
catalog labels, not platform filesystem paths. The source's single-CDF statement
explicitly mentions Blender 3.0: do not infer a comprehensive 5.2 backend limit
from that historical sentence. No catalog-service/UI merge/save behavior is tested.

## Browser and preferences (documented vs API)

The Browser supports Link, Append, Pack and Follow Asset or Preferences, with
library preferences supplying a default and asset metadata supplying a preferred
method when enabled. Link preserves a source reference; Append copies data;
Pack imports linked data and stores it in the current file. Packing does not mean
that geometry becomes a freely editable local Mesh. Browser collection instancing
is a separate choice; Current File collections are always instanced. The Using
Assets section describes the default instance path; the header describes its
configurable alternatives. No drag/drop or exact UI defaults were exercised.

Browser Append describes independent *imports* including dependencies. This does
not contradict 09A's shared Mesh *within* one imported collection, nor its explicit
low-level `reuse_local_id=True` control. Do not equate one API flag with every
Browser UI behavior. The actual metadata enum includes LINK, APPEND, APPEND_REUSE,
PACK; APPEND_REUSE is API-observed, not proof it appears in the documented selector.
`catalog_id`, `use_preferred_import_method`, `preferred_import_method` are writable;
`catalog_simple_name` is read-only. The fixture therefore does not assign that hint.

Only current-file metadata can be edited in the Browser. Name is unique by type
within a blend-file, not a global asset identity. Source opens a separate Blender
instance; description/license/author are metadata, not behavior switches. Tags
participate in partial search. Filters include asset type and online/offline access.
Refresh, clear/fake-user clear, preview controls and bundles are distinct operations.
Previews view Objects along local -Y and Collections along global -Y. A screenshot
entirely inside a 3D viewport performs a background render, excluding UI. None of
these preview operations were run or counted as diagnostic renders here.

An asset bundle is documented as self-contained, ending `_bundle.blend`. A suffix
alone does not pack external resources. Copy Bundle to Asset Library also merges
catalogs; that workflow and preference registration remain untested. No user
libraries/preferences were changed and no remote assets were downloaded.

## Packed data boundaries (documented)

Eligible external resources and linked libraries have separate packing/unpacking
operations. The source emphasizes saving the blend-file to persist packing.
Not all external media can be packed (e.g. certain movie/video resources).
Turning off automatic packing does not unpack existing content. Unpack choices can
reuse files, create missing files or overwrite existing files; those are materially
different write policies. Selective Remove Pack need not reload/write an external
file. No unpack/overwrite operation was executed in this batch.

The fixture uses five modes: ordinary Link, Append with external image, Append
with an explicitly packed image, linked-data Pack, and a transform override.
Fresh independent background Blender processes save/open only original research
files. They inspect baseline, changed source, then temporarily absent source/image.
Results, exact scope and persistence limits follow in the batch report and evidence.

## Fresh-process results, not just in-memory state

Seventeen separate background processes completed: one build, five baseline opens,
one source update, five changed-source opens, five source/image-absent opens.
Each client was saved before each independent read; none was resaved by inspection.
Source vertex z changed from 0.1 to 0.3 m and source Object x from 0 to 0.2 m.
Both source files were renamed only within the experiment root and restored in a
`finally` block. This was controlled source unavailability, not deleting user files.

| Mode | On source change, fresh open | With source blend and PNG absent |
|---|---|---|
| Link | Vertex 0.3 m, Object x 0.2 m | No scene Mesh Objects; missing library retained |
| Append/external image | Vertex stays 0.1 m | Mesh retained; image size 0x0, no pixels |
| Append/explicitly packed image | Vertex stays 0.1 m | Mesh retained; 4x4 image and red RGBA pixel retained |
| `load(link=True, pack=True)` | Vertex stays 0.1 m | Linked-packed Mesh retained and noneditable; external image lost |
| Transform override | Mesh updates to 0.3 m; stored override location remains (0,0,0.75) | Override Object/location retained, but missing Mesh has zero vertices |

Packing linked IDs through the load API did not pack the image's external bytes.
Check `ID.is_linked_packed` as well as `library`: the tested packed Object still
had a library path and was noneditable. The corresponding Library `packed_file`
fields were false in this path; that flag alone would misclassify the preserved
packed IDs. The source-described File > Pack Linked Libraries operator was not
run; do not assume every packing implementation has identical storage behavior.

The override edit to one location component persisted as an array override:
source x changed to 0.2 while the override x remained 0, and z remained 0.75.
Do not promise that unedited components of an overridden array follow the source.
The low-level hierarchy call left both source and override collections in the
fixture scene; the evidence distinguishes Objects by override status, not name
alone. Production placement must deliberately remove an unwanted duplicate scene
membership; this batch did not implement that assembly workflow or render it.

Asset catalog UUID and preferred APPEND metadata survived opens. A local CDF path
was renamed while retaining its UUID; stored UUIDs remained identical. This is a
metadata persistence check plus a source-format fixture, not evidence that the
Browser resolved, displayed, merged or saved that catalog. `simple_name` stayed
empty: a hand-written CDF and UUID assignment did not populate that read-only hint
in the tested path. Some transient Library IDs disappeared after reopen; count
actual referenced data and required image pixels, not in-memory Library counts.

`bpy.utils.blend_paths(absolute=True, packed=False)` was recorded as one audit input,
not used as a completeness certificate: the packed-ID case still reported source
paths. No missing-file repair, relative-path relocation across directories,
nested library, cache/movie/simulation resource, unpack, animation or resync test.
The factory-startup processes logged denied extension-cache write attempts outside
the workspace and a 5.2 `Material.use_nodes` future-deprecation warning; all 17
processes exited successfully and fixture results were checked. No permission
escalation, extension installation or preference save was needed.

## Proposed mechanism (inference; not implemented)

Treat catalog identity, selected import policy, data editability, external-file
dependencies and persistence as separate fields in a retrieval recipe. Return
file hashes and explicit packaging checks with any “portable” assertion. A proposed
audit should enumerate external paths, reload in a fresh process with controlled
source availability and inspect required IDs/images. Tag intended use/scale/LOD
separately from one catalog membership. No production publishing/knowledge server,
dependency walker, Browser automation or quality evaluation is implemented.
