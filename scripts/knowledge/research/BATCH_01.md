# Batch 01 — Inventory, faithful extraction, and initial modifier checks

Date: 2026-12-05. Status: extraction complete; detailed research continues.

## Inventory and scope

- Input: `C:/Users/kinos/Downloads/blender_manual_v520_en.html`.
- The index identifies the material as the Blender 5.2 LTS Reference Manual.
- All **2,361 HTML files** were inventoried and extracted, including root pages.
- **987 pages** match the brief's priority prefixes: meshes/modifiers 207;
  materials/shader nodes 151; lights/color/cameras/Cycles 35; scene layout 64;
  curves/geometry nodes 513; cloth 10; asset/linked libraries 7.
- The remaining 1,374 pages are indexed but outside those initial prefix groups.
  This is a path classification, not a judgment that their contents are irrelevant.
  Cross-reference reading may expand the research scope.
- `_sources` exists but contains no files. The original HTML is authoritative.

These are coverage counts, not evidence that scene quality improved or that the
manual has been fully read.

## What is retained

`manual_extract.py` isolates each main article and produces:

- Searchable text with heading levels, links, lists, definition terms, explicitly
  delimited table rows/cells, admonitions, code indentation, and image references.
- A JSON tree retaining all article elements, attributes, and text, including
  section IDs, image alternatives, nested tables/definitions, and formatting.
- Per-page source hashes, image/link lists, headings, code blocks, warning text,
  structural counts, and extraction diagnostics.
- `inventory.jsonl`, `report.json`, and an `all.json` search cache.

Output is generated under `runs/manual_5_2/` and is not committed. Original images
remain in the supplied manual; relative references resolve against the original
HTML location. The extracted text is a reading aid, not a self-contained offline
website or a replacement for diagrams.

## Extraction checks

- No extraction failures; no article parser warnings.
- No failures in the in-order alphanumeric-text retention screen. This screen
  detects possible loss but cannot establish mathematical or visual fidelity.
  The structured tree and original HTML remain available for those checks.
- Missing local references: only `blender_manual_html.zip` and
  `blender_manual_epub.zip` linked by `index.html`. These are alternative downloads,
  not missing manual chapters or figures. No network download was attempted.
- Structure counts were compared directly with original article markup for
  Bevel, Solidify, Noise Texture, Light Objects, bone naming, and driver examples.
  Table, figure, definition-list, image, and code-block counts matched.
- An initial word-based audit falsely flagged identifiers split by inline
  emphasis and superscript notation. It was replaced by a character-order screen;
  superscript/subscript markup is retained in the reading text.
- Four focused tests pass: body boundaries and nested content; missing-body
  rejection; inline notation; and complete inventory including failed/root pages.
- Existing `manual.py find/show` can read this output. A search for
  `solidify thickness` retrieves the Solidify page first.

## Initial close reading and live Blender evidence

The full text of the Bevel and Solidify modifier pages was read. Three manual
figures were inspected: bevel width meanings, complex thickness modes, and
Solidify clamping. The remaining figures and prerequisite cross references are
still pending, so these pages are **in progress**, not marked completely reviewed.

In connected **Blender 5.2.0 LTS**, MCP inspection recorded modifier RNA schemas.
A small original probe created a separate temporary scene, checked selected
enum assignments and evaluated geometry, then removed its temporary objects,
meshes, materials, and scene. The original scene still has its three objects;
no project file was opened, overwritten, or saved.

Observed in this probe:

- Solidify's world thickness changed from 0.02 to 0.06 when the plane's scale
  along its normal changed from 1 to 3, despite unchanged local thickness.
- Thickness zero still produced 8 vertices at 4 unique positions and 6 faces.
- Only Rim produced 5 faces in Simple mode versus 4 in Complex mode on one quad.
- From original material slot 1, shell offset +1 and rim offset -1 selected slots
  2 and 0 respectively.
- Bevel with 3 segments evaluated successfully. Harden Normals generated a
  `custom_normal` attribute. Weighted Normal also evaluated after it.
- Selected Bevel and Solidify enum values were assigned and read back.

The **0.02** thickness and **3** scale/segment settings above are deliberately
chosen diagnostic inputs, not manual-recommended production dimensions.
This is geometry/API evidence, **not render-based visual verification**.

Evidence: `evidence/modifier_rna_5_2_0.json`,
`evidence/modifier_probe_5_2_0.json`, and
`src/vrecon/scene/manual_probe.py` (repository-root-relative path).
Detailed reading notes: `MODIFIERS_READING.md`. Progress ledger: `reading_ledger.json`.

## Reproduce

From the repository root in PowerShell:

```powershell
.venv\Scripts\python.exe -I -X utf8 scripts/knowledge/manual_extract.py 'C:\Users\kinos\Downloads\blender_manual_v520_en.html' runs/manual_5_2
.venv\Scripts\python.exe -m pytest -q tests/test_manual_extract.py
.venv\Scripts\python.exe -I -X utf8 scripts/knowledge/manual.py find runs/manual_5_2 solidify thickness
```

Run the probe inside Blender by loading the original project probe code and calling
`run()`. The MCP sandbox accepts its code directly; it does not need external sample
scripts. Keep one Blender/render job active at a time.

## Next batch

Finish figures and prerequisite reading for Bevel and Solidify; then perform
controlled renders and write concise recipe/pitfall cards. Continue the pilot with
wood-related shader inputs and Area lighting. Do not mark the overall research,
knowledge retrieval system, or paused comparison experiment complete.
