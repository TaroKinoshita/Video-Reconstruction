# Batch 07B: sampled curves and instance frames

Completed 2026-12-06 JST; saved research is in English.

## Reading and actual checks

Eight new entire articles: Resample Curve, Curve to Points, Curve Tangent,
Set Curve Normal/Tilt, Set Spline Resolution, Normal, Spline Parameter.
All nine supplied rasters inspected, including the Factor-to-Scale example.
Fourteen numeric cases in live Blender 5.2.0 LTS via MCP, four final Cycles CPU
renders and three paired sheets inspected. Four threads/32 fixed samples/seed 0/
CPU OIDN/AgX/480x400. No excluded render trials this batch.

## Findings relevant to generated scenes

| Check | Actual observation |
|---|---|
| Irregular 1.2 m POLY line, Evaluated | Four points at .1/.9/.2 m intervals |
| Same line, Count=7 | Approximately .2 m intervals |
| Same line, Length=.35 | Four points at approximately .4 m intervals; target is not exact spacing |
| Bezier source resolution 2 vs 32 | Evaluated count seven vs 97; Count=13 sample positions differed by up to .0314676 m |
| Resample Count=13 then Evaluated | Matched direct Count=13 sample positions in the high-resolution fixture |
| Stored control tangent vs sampled tangent | Up to .346413 vector difference; interpolated stored vector norm down to .918896 |
| Parameter Factor on uneven line | 0, .0833333, .8333333, 1: length fraction, not index fraction |
| Rotation -> Instance on Points | Local Z followed Tangent, X followed Normal |
| No Rotation connection | Positions unchanged; minimum Z/T dot fell to .330405 |
| pi/2 tilt | Positions/tangents unchanged; normal frame turned approximately a quarter turn |
| Minimum Twist vs Z Up | Roll changed on the same sampled positions |

Finite source approximation and curved chords prevent interpreting these values
as exact analytic arc-length certification. The Free-normal test was a planar
XZ path with +Y normals only; rotation-order behavior remains source-documented,
not experimentally validated. Closed seams, vertical/cusp singularities, animation,
branches, prototype collisions and performance remain pending.

The source's Evaluated-mode Tangent sentence calls it a direct evaluated normal;
actual straight +X output was Tangent=(1,0,0), Normal=(0,-1,0). The distinct actual
sockets/field context are retained rather than repeating that wording as an API rule.
Source Euler wording also differs from the current ROTATION socket type.

Actual Resample/Set Curve Normal Menu socket values use title-case strings, while
Curve to Points uses uppercase node.mode values. Optional Count/Length sockets
change with its mode. An initial unconditional Count lookup failed in Evaluated
mode and was corrected before the final probe/renders. Rejected guessed menu
spellings and that setup failure are retained; no scene changes leaked.

## Artifacts and integrity

`CURVE_FRAMES_READING.md`, `CURVE_FRAMES_PITFALLS.md`, two cards (curve spacing,
curve-aligned parts), source probe, checkpoint/metadata builders, raw API/point/
matrix/graph evidence, and a compact derived summary for routine retrieval.
The summary keeps fixture units/settings/limits while leaving dense raw samples
optional. Two metadata entries, six claims, thirteen resolved evidence references.
Nine local registries now cover 22 of 53 cards with 100 references. No knowledge
server, ranking, provider integration or model-quality evaluation implemented.

Four orientation renders use live GN instances and a separate native guide with
matching controls/resolution. The marker is .22 x .035 x .075 m, an asymmetric
diagnostic, not botanical leaf geometry or a production fitting preset. Sampling,
field-capture and Free-normal claims are numeric-only. Proposed generator/LOD/
distribution mechanisms remain inference, not production implementation.

Original Scene `Scene`, empty filepath, three Objects and Linear Rec.709 working
space preserved. No research-named Objects/Curves/Meshes/materials/lights/cameras/
worlds/groups/scenes remained. No project save/open, downloads, external model
sessions, commits or pushes. The plain-Claude comparison remains paused.

## Cumulative checkpoint and next work

155 entire-text articles; 142 with all supplied figures. Initial-priority text
143/987 (14.49%); text plus figures 131/987 (13.27%). Twelve text-read articles
are outside initial-priority prefixes; thirteen earlier articles retain pending
SVGs. Extraction 2,361/2,361; final render invocations 149; display PNGs 155;
cards 53. Page counts are not weighted overall work completion.

Next 07C: Trim/Reverse/length and endpoint/seam prerequisites for exact-interval
reuse. Pending arbitrary frames/branches/joins, materials/Cloth/libraries and SVG
work stays attached to individual source entries.
