# Batch 07C: trim, direction, cyclic seams and interval policy

Completed 2026-12-06 JST. Saved research is in English.

## Reading and actual checks

Seven new entire articles: Trim Curve, Reverse Curve, Curve Length, Spline Length,
Endpoint Selection, Is Spline Cyclic, Set Spline Cyclic. All eight supplied raster
figures inspected. Twenty-one final POLY cases and two profile orientation controls
in Blender 5.2.0 LTS via MCP. Four final Cycles CPU renders / two paired sheets
inspected; four threads, 32 fixed samples, seed 0, CPU OIDN, AgX, 480x400.
No excluded render trials this batch.

## Findings with practical conditions

| Check | Actual observation |
|---|---|
| 1.2 m line, raw Length=.35 | Four samples at .4 m intervals |
| Trim to 1.05 m then Count=4 | Four samples at .35 m intervals within 2e-6 m tolerance |
| Source lengths 1.19/1.21 | Same intended positions within float tolerance |
| Crossing 1.4 with 1.399/1.401 | Four -> five samples; prior positions retained within tolerance |
| Short .2 m source | One start sample in the tested trim/count policy |
| Two splines 1.2/.8 m | Per-spline counts gave .35 m intervals; wrong global length gave .24/.16 m |
| Start > End | One point at Start, not a reversed interval |
| Reverse/Trim order | Different retained directed sections |
| Cyclic square directly trimmed .25..75 | Open 2 m section, contrary to source's cyclic-unsupported warning |
| Open square first, then same trim | Different open 1.5 m section because source length changed |
| Endpoint Selection on cyclic square | First/last controls selected despite closed topology |
| Reverse only Circle profile | Same mesh positions, signed volume sign flipped, zero boundary/nonmanifold edges in both |

The checked interval policy captures N=floor(L/d) per source spline on CURVE
domain before Trim LENGTH [0,N*d], then samples COUNT=N+1. It omits the remainder.
This verifies selected straight local distances at unit scale, not exact analytic
arc distances on arbitrary curves or stable identity under animated count changes.
Count jumps still occur. Zero/negative step and zero-length policy remain pending.

The cyclic result is a scoped source/runtime discrepancy, not certification of
all closed splines, wraps or seams. Opening a loop is not a neutral workaround.
Endpoint Selection concerns control indices; physical open-end mechanisms also
need cyclic/topology conditions. Profile position equality does not establish
normal/winding equality; no reversal render claim was needed.

Trim retains duplicate Start/End label pairs. In this runtime name lookup selected
the active Length pair correctly, but explicitly assigning unavailable Factor
sockets had no effect on active Length values. The probe resolves availability.
An initial diagnostic reused built-in cyclic as a POINT-domain store name and
lost that transferred field; final code uses a separate probe_cyclic attribute.
Initial evidence is retained, no failed/discarded renderer invocation.

## Artifacts and integrity

`CURVE_TRIM_READING.md`, `CURVE_TRIM_PITFALLS.md`, two concise cards (fixed
intervals; direction/seam/winding), source probe, checkpoint/metadata builders,
raw API/geometry/graph records and compact summary. Two metadata entries contain
six claims and fifteen resolved references. Ten local registries now cover 24 of
55 cards with 115 references. No knowledge server, retrieval ranking/provider
integration or model-quality evaluation implemented.

Renders use live GN markers and a separate native guide connecting sampled
positions; no hidden original curve is presented as the trimmed output. Multi-
spline, short/boundary, reverse and profile controls are numeric-only. Bezier/NURBS
trim type/handles, normal continuity after trim, world scale, arbitrary analytic
arcs, animated seams and a production endpoint/fitting generator remain pending.

Original Scene `Scene`, empty filepath, three Objects and Linear Rec.709 working
space preserved. No research-named Objects/Curves/Meshes/materials/lights/cameras/
worlds/groups/scenes remained. No original save/open, downloads, external model
sessions, commits or pushes. The plain-Claude comparison remains paused.

## Cumulative checkpoint and next work

162 entire-text articles; 149 include every supplied figure. Initial-priority text
150/987 (15.20%); text plus figures 138/987 (13.98%). Twelve text-read articles
are outside initial-priority prefixes; thirteen earlier articles retain pending
SVGs. Extraction 2,361/2,361; final render invocations 153; display PNGs 159;
cards 55. Page counters are not weighted overall work completion.

Next 07D: curve primitive/fillet and rounded-corner prerequisites for editable
pipes, trim and stems. Arbitrary seams/branches/frames, materials/Cloth/libraries,
production synthesis/retrieval and SVG work remain in the reading ledger.
