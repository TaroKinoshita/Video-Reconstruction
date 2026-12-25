# Assets, imports and editable dependency boundaries

Batch 09A, 2026-12-06 JST. Manual 5.2; live Blender 5.2.0 LTS.
Read the complete Asset Libraries Introduction, Link & Append, and Library
Overrides articles. Viewed both Introduction PNGs: library name/path registration
and Clear Asset context-menu behavior. The other two articles supply no figures.
Sources and exact hashes are in `evidence/library_manifest_5_2_0.json`.

## Documented asset lifecycle

An asset is an ordinary data-block with metadata and intended reuse. Primitive
assets are imported data-blocks; preset assets are applied or activated. Marking
does not move the asset into a registered library: its blend-file must be stored
there. The Current File library can expose marked data before the file is saved.
Share catalog definitions alongside blend-files when catalog organization matters.
Clear Asset removes metadata, not placed geometry; the preview remains. The fake
user variant additionally protects unused local data. Merely changing an extension
to `.asset.blend` does not produce a managed asset-system file; the source currently
limits that special lifecycle to brushes. Asset registration, file persistence,
catalog membership and independent geometry are distinct conditions.

The Introduction also covers online libraries, on-demand local caching, online
access, and remote availability. It says these assets cannot be linked directly.
None of the remote/cache/preferences/browser workflows were exercised here.
The introduction's cross-file editing design discussion concerns normal built-in
workflows; the actual `bpy.data.libraries.write` API can export selected IDs and
expanded dependencies. This experiment used that API only for its original fixture.
It did not implement full asset publishing, catalog export, image packing or UI.

## Documented Link, Append and Make Local

Link retains an external source reference; reload updates source changes. The
linked Object itself has locked source transforms. A local Object instancing a
linked Collection can move independently while its contents remain linked.
Append ordinarily creates local data with no future source updates. The manual
warns that appending already-linked data can preserve links; inspect results.
Append Localize All includes indirect dependencies. UI options also control scene
placement, instancing, fake users and relative paths; a low-level library load is
not a drop-in equivalent to all UI defaults. Loading a Collection data-block alone
does not automatically place it in a scene; link it to the intended scene root or
create a local instance Object deliberately.

Make Local has Object-only and dependency-inclusive scopes. Reload and Relocate
serve different purposes. Missing-library placeholders retain references for repair;
relocating a directly linked ID has stricter dependency constraints. Avoid circular
library dependencies. Object imports omit scene-level systems such as Rigid Body
World. A linked scene is a different import boundary. Much newer blend-files are
not guaranteed compatible. Compressed source files can have high load-time memory
cost even for a small requested subset. These source behaviors remain untested.

## Actual fixture and identity measurements

The original uncompressed fixture has one asset-marked Collection, two separate
Objects with a parent relation, one shared Mesh (one-metre right triangle), and
one shared Material. Values describe a diagnostic, not recommended prop dimensions.
Only the Collection was requested for `libraries.write`; both Objects, Mesh and
Material returned on subsequent loads, demonstrating expansion for this graph.

| Check | Observed result |
|---|---|
| Mark/Clear asset | Description/tag readable; clearing retained two Objects and three vertices |
| `assets_only=True` listing | Marked Collection listed; unmarked Objects/Mesh not listed |
| Clean `load(link=False)` | Collection, Objects, Mesh, Material all local/editable; parenting retained |
| Edit first Object's Mesh | Other Object saw the same 0.25 m vertex change |
| Second append, default reuse off | New Collection/Mesh; source vertex remained at zero |
| Two loads with reuse enabled from start | Collections/Objects distinct; Mesh/Material shared across imports |
| `mesh.copy()` | Mesh independent; Material still shared |
| Explicit Material copy | Material independent too |
| `load(link=True)` | Collection, Objects, Mesh, Material linked and noneditable |
| Local Collection-instance owner | Local/editable owner accepted (3,4,5) m translation; source stayed linked |
| `make_local()` on indirect Object inside linked Collection | Returned Object remained linked in this graph |
| `object.copy()` then local scene placement | Object local, Mesh/Material initially still linked |
| Explicit Mesh and Material copies after Object copy | All three local; edited vertex 0.5 m, source vertex zero |

`reuse_local_id=True` is not a request for one reused collection or an independently
editable mesh per prop. The final scope measurement checked each identity separately.
The default append-after-link UI warning was not tested by this API experiment.

## Overrides: supported edits are a different contract

The source describes independent override hierarchies, modifiers/constraints,
chaining, resynchronization, animation restrictions and noneditable system overrides.
Keep required collections below a clear root; “local override” does not guarantee
arbitrary Edit Mode edits. Reset keeps overrides; Clear can replace them with linked
references or retain them noneditable to preserve the hierarchy. Resync may remove
edits when the source hierarchy changes; Enforce is more destructive. Missing
non-overridden Armature data can permanently lose posed bone state. Animation
Actions/drivers/NLA have different restrictions; do not generalize prop results.

In the fixture, `override_hierarchy_create(scene, view_layer,
do_fully_editable=True)` produced local override Collection/Objects and retained
linked Mesh/Material. The Object accepted z=0.75 m; its reference stayed at zero.
`is_property_overridable_library('location')` was true. `mode_set.poll()` was true,
yet entering Edit Mode raised the linked-Mesh error. Operator polling alone does
not establish that a requested mode is allowed. No direct Python mutation of a
linked ID is accepted here as proof of supported editing or persistent overrides.
No source reload, save/reopen, resync, animations, nested libraries, missing-path
repair, packing, catalog or preview generation was tested. No render was needed:
appearance equality cannot establish data ownership or persistent editability.

## Execution integrity

`manual_library.py` was submitted directly through Blender MCP. Before each phase,
only newly created research IDs were removed with an explicit identity-set delta;
no global orphan purge. The final set of Objects, Collections, Meshes, Materials,
Scenes and Libraries exactly matched the captured originals. Scene `Scene`, empty
filepath, three Objects and Linear Rec.709 working space remained. A retained initial
diagnostic mistakenly treated an indirect `make_local()` return as local; it was
corrected to check `library` and explicitly copy the Object before dependencies.
That research-only in-memory trial was cleaned and is excluded from final claims.
An initial introspection attempt using the abstract `bpy.types.ID` method failed;
the recorded API docs were read from actual ID instances instead.

## Proposed mechanism (inference; not implemented)

Add an ownership audit to reconstruction output: requested editing scope, external
library path/hash, Object/Mesh/Material identity, override reference and expected
sharing. Use separate states for movable instance, independently editable geometry,
independently editable material and supported library override. Fetch this policy
with the import recipe through the proposed knowledge service. Reject a success
claim based only on screenshots, names, `library is None` on the Object alone or
an operator poll. Sharing is useful for background props; break only the dependencies
needed for independent hero edits. This is a proposal, not a production audit/server.
