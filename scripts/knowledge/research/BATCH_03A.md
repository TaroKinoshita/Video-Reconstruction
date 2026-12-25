# Batch 03A — Mirror, both Array implementations, and Boolean

Date: 2026-12-05. Status: this bounded construction batch is complete. Remaining
modifier topics and untested advanced cases continue separately; the overall
manual research and production knowledge system are not complete.

## Reading coverage

Full text and every supplied figure were reviewed for 12 additional articles:
Mirror, Array, Array (Legacy), Boolean, Object Origin, Duplicate Linked, Instances,
Instance on Points, Realize Instances, Geometry Nodes Modifier, Assignment, and
Viewport Display. Only the referenced Manifold/Non-manifold glossary definitions
were consulted; that glossary article is not marked fully read.

Cumulative ledger: **36 full-text articles; 33 complete article/figure reviews;
one additional article consulted by section only**. Some fully text-read articles
from prior batches still have figures pending. Counts measure reading coverage,
not reconstruction quality.

`CONSTRUCTION_READING.md` retains detailed options, interactions, discrepancies,
source references and evidence limits. `reading_ledger.json` has per-page pending
work instead of a blanket claim that every API/corner case was tested.

## Findings that materially change generated code

### New Array is an asset, not the native ArrayModifier

`obj.modifiers.new(name, 'ARRAY')` exposes the **legacy** modifier. The newer
Line/Circle/Curve/Transform system is the installed official `Array` Geometry
Nodes asset, assigned to a `NODES` modifier. It references Randomize Transforms.
Both groups/defaults/interface and the installed library's SHA-256 were recorded.

Actual 5.2.0 input assignment is through the typed interface:

```python
socket = ...  # resolve the group's actual INPUT socket by name and socket type
getattr(modifier.properties.inputs, socket.identifier).value = value
```

Direct `modifier['Socket_5']=9` failed with `id properties not supported for
this type`. The typed Count=9 assignment generated nine copies. Menu identifiers
are inspected strings such as `Circle`, not guessed uppercase names or menu
indices. Duplicate Randomize Scale labels require type-aware resolution.
This verifies this runtime, not the date of the API transition or all distributions.

Two early inspection assumptions failed (`NodeEnumItem.identifier` and direct
modifier ID-property introspection). The corrected RNA path was then probed,
and temporary loaded groups were cleaned up. Those failed queries were not
counted as successful checks.

### Local transforms and representations still matter

- In both tested implementations, owner X scale 2 doubled world spacing. The
  new page's "world-space" Offset wording therefore does not guarantee fixed
  absolute spacing under an unapplied owner transform in this setup.
- Legacy Relative and Constant offsets combined. With input width 0.4, Relative
  X=1 and Constant X=0.1, the copy pitch was 0.5. Object scaling did not alter
  the legacy Fit Length copy count in the probe.
- Legacy Count includes the original. For Count 3 at centers 0/1/2, caps appeared
  one step before/after, at -1/3, with the tested constant pitch 1.
- New Array with realization enabled produced a four-copy mesh. Disabled, it
  produced zero owner mesh vertices **and four visible instances**. The rendered
  five-copy Line likewise had zero mesh vertices. Mesh-only QC would miss it.
- Realization still does not create independent scene objects. The project's
  per-prop editing requirement needs a separate representation decision before
  arrays are used for semantic copies such as books or chairs.
- Repeating fixed source/count/settings with seed 7 produced identical geometry;
  seed 8 changed it. Arbitrary topology/count changes and animation were not tested.

### Mirror and Boolean conditions were made explicit

- Mirror's object/reference plane changed placement as documented. Two axes
  produced four total copies, three axes eight, before merges.
- Clipping did not replace Merge or close an existing remote seam. With a 0.001
  merge threshold at identity scale, a 0.0008 mirrored-pair separation merged;
  0.0015 did not. One-sided plane distance and pair separation are distinct.
- Float, Exact and Manifold all cut the original closed polygonal cylinder through
  the closed wall with the expected polygonal-volume subtraction and no boundary/
  nonmanifold edges in that specimen. This is not a general solver guarantee or
  speed ranking. The actual solver enum is `FLOAT`, `EXACT`, `MANIFOLD`.
- Manifold Difference with a plane retained the positive-X half for the chosen
  plane orientation. That specific exception does not validate arbitrary open cutters.
- Exact Index mapped all cut faces to the target's slot 0; Transfer used the
  cutter's orange material on 32 cut faces. Evaluated material lists and the
  original mesh's one-slot list were distinct.
- `display_type='WIRE'` did not hide the solid cutter in a camera render.
  `hide_render=True` hid it while the nondestructive Boolean continued to use it.

## Source figure anomaly

The supplied image `_images/modeling_modifiers_generate_array_example-fractal-2.png`
shows a **Snap To settings panel**, although its legacy Array caption describes
a fractal. It was inspected and hashed, not used as evidence for fractal geometry.
No original manual file was altered or replacement downloaded. The glossary's
informal surface-count wording also was not turned into an even/odd face-count
test for valid solids.

## Controlled renders inspected

Nine original renders were produced through MCP in Blender 5.2.0 LTS, using
Cycles CPU, four threads, 32 samples, 480 × 400 pixels, seed 0, and AgX:

- Mirror: a welded half-solid versus an intentionally out-of-range gap, both
  with downstream Bevel. The gap was visible despite Clipping being enabled.
- New Array: Line, Circle, and small seeded variation. Source Bevel precedes the
  instance-producing asset, preserving repeated rounded geometry.
- Boolean: Index versus Transfer cut-face materials, and a visible helper cutter
  obscuring the opening. The Transfer result was also inspected from the rear.

Comparison sheets and rear image are under
`runs/manual_5_2/experiments/construction_03/`:
`mirror_comparison.png`, `array_comparison.png`, `boolean_comparison.png`,
`boolean_transfer_rear.png`.

The circular opening intentionally uses a 32-sided cutter and retains visible
faceting in the close rear view. These are diagnostic examples, not a finished
wall/window assembly or production-resolution curvature recommendations.

## Artifacts

- Original repeatable code: `src/vrecon/scene/manual_construction.py`.
- Native schemas: `evidence/construction_rna_5_2_0.json`.
- New asset/interface/typed input observations: `evidence/array_asset_5_2_0.json`.
- Geometry assertions: `evidence/construction_probe_5_2_0.json`.
- Direct old-input rejection and tolerance probe, including the test fragment:
  `evidence/construction_input_tolerance_5_2_0.json`.
- Settings, image/source/asset/anomaly hashes and final live state:
  `evidence/construction_renders_5_2_0.json`.
- Three short English cards: `cards/symmetric_part.md`,
  `cards/repeated_structure.md`, `cards/wall_opening.md`.
- `CONSTRUCTION_PITFALLS.md`: 16 pitfalls, six visual questions with repairs,
  structural checks, and six reusable-mechanism proposals.
- Existing `MANUAL_NOTES.md` now distinguishes the two Arrays, the actual input
  API, instances versus objects, seam rules and Boolean conditions/materials.

## Verification, preservation, and limits

All geometry assertions passed in the live target runtime. All nine individual
images decode at the expected resolution and their hashes are recorded. The
comparison generator ran successfully. Source syntax, research JSON, card line
limits and ledger coverage were checked. No extraction logic changed in this batch.

The installed node groups' Fake Users were handled explicitly for scoped cleanup;
existing groups were never purged. Final live state was the original Scene,
empty filepath, three objects, no research scenes/materials, no node groups,
and no active render job. No existing project was opened or saved.

Metrics in the evidence concern the evaluated **mesh component**. Zero vertices
or zero nonmanifold edges do not certify absent geometry or a closed solid when
instances are the visible output. The mesh-sharing object probe is not a full
test of the Alt-D operator, modifier-stack copying or shared Actions.

Pending work includes Mirror Bisect/UV/groups/animated or transformed references;
Array Curve/Transform/Endpoint/Distance/merge/UV/cap corner cases; topology-stable
random identities; material/attribute/volume realization; complex Boolean and
collection combinations; and performance. Each is listed in the page ledger.

No external sample script, model download, paid service, V2V run, sub-agent, or
paused plain-Claude comparison experiment was started. Only the installed official
procedural node-group asset was loaded; specimen geometry was original code.

## Next

Batch 03B: subdivision/displacement interactions, Screw/Skin, and curve thickness,
using the same source/figure ledger, original probes, alternate views, and scoped
documentation/API/visual evidence labels.
