# Feedback01 — task weaknesses, continued reading and delivery

2026-12-06. User authorized both remaining manual reading and weakness-focused
cards. Neither track replaces the other. The reported Claude tests used the
knowledge core from a shell and Blender CLI, not an end-to-end Claude MCP test.
Two development pairs are suggestive, not proof of general improvement.

## Reading and source boundaries

Six new priority articles read in full, including warnings/captions: Bend,
Shear, Grid, Randomize Transforms, Instance on Elements and Active Spline.
Sixteen unique supplied PNG/WebP figures inspected on three contact sheets.
Per-page findings are in `feedback_01_readings.json`; hashes/headings are in the
ledger and `evidence/feedback_01_reading.json`. Existing Noise/Wave/Mapping/
coordinate/material reading supplies the wood mechanism, without adding repeat
reads to coverage. Source functionality and project-authored recipes differ.

## Straight-grain furniture control

Claude's cabinet result exposed a transfer problem: `procedural_wood` is an
illustrative high-distortion ring diagnostic, yet was applied as furniture
veneer. It now points to a separate `straight_veneer` card. Both controls use
identical panel geometry, color ramp, lighting and no bump. The old mechanism
was adapted to Z-oriented grain for this vertical panel; this is not a replay
of Claude's exact shader or a species-matched wood comparison.

In the inspected 800x600 comparison, the left ring field has large wavy bands;
the right elongated Noise field has straighter, quieter streaks. This supports
choosing a different field for straight veneer. It does not establish material
realism, correct end grain or superiority on a complete scene. All numeric
mapping/color choices are project inferences for this specimen. Record real
part axes, scale, intended cut and visible pattern spacing before application.

## Folded broadleaf construction

The leaf uses explicit cross-sections, a pointed outline, midrib ridge, arch and
quadratic droop. Single base/tip vertices avoid degenerate zero-width grid faces.
Flat and folded controls share the outline; the comparison isolates nonplanar
shape, rather than proving the outline against an exact oval control.
Before Solidify, both blades have57vertices/48faces/24boundary edges and no
zero-area faces. After Solidify both have zero boundary/nonmanifold edges; the
folded control has about0.216m localZ range, flat0. These narrow measurements
do not establish absence of self-intersection or botanical correctness.

The plant study has24leaves on4stems with reproducible placement/shape variation,
24Object identities and24unique meshes. Petiole bases are sampled on straight
Bezier stem centerlines. Front/rear views were inspected. Ridge/droop and canopy
depth are visible, but leaves remain generic and uniform green. Veins, species
growth habit, convincing translucency and a hollow planter remain open. The pot
is a solid placeholder. Do not describe this as a photoreal finished plant.

## Experimental record

`src/vrecon/scene/manual_feedback_01.py` runs in a fresh headless Blender5.2.0
process, independent of user files and the pilot listener. Three final renders:
wood pair, leaf/plant front and rear; editable wood/plant .blend files saved.
An initial three-render pass is retained under `runs/knowledge_pilot/feedback_01/initial`.
Follow-up corrected branch attachments/excess bare tips, changed leaf roughness,
and flushed the dependency graph before recording panel dimensions. The initial
dimension property was stale at1m despite correctly scaled mesh coordinates.
Total physical renders6; final retained comparisons3. No external Claude process
or model call was launched. Blender could not write OS thumbnail/extension
caches in the restricted context; project PNG/blend/JSON writes succeeded.

## Getting a large corpus into Claude quickly

The reported builder found cards with ordinary words and about5calls/task;
search vocabulary was not the main failure. Warning labels alone did not alter
application. The pilot0.2 keeps three tools and adds concrete `usage_gate`
questions/required measurement records, an optional complete top candidate on
search, smaller application responses and deferred/cached raw evidence loading.
These are delivery changes, not claims that Claude will comply or spend less.
All claim flags/references, source hashes and mandatory conditions are preserved.
`detail=audit` returns the original metadata. More than3getIDs now gives a direct
actionable error. A gate is guidance: execution is not blocked or automatically
verified. Fresh model application tests are still needed.

Design basis: [Anthropic's tool-design guidance](https://www.anthropic.com/research/writing-tools-for-agents)
supports evaluating realistic tool tasks and reducing irrelevant response data;
[context-engineering guidance](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents)
supports bounded, just-in-time context. These principles do not predict this
project's speedup. Local startup/response measurements are recorded separately.

## Continuing both tracks

Continue the fixed987-page priority ledger toward full reading, with source
figures and runtime gaps explicit. Alongside it, build bounded visual controls
for printed/woven patterns, aged plaster/used wood, mood lighting and low-cost
window exteriors. Use D02 as development feedback, then evaluate on different
tasks to detect overfitting. Preserve time/token/render counts and actual tool
traces. Do not infer linear benefit from article or card count.
