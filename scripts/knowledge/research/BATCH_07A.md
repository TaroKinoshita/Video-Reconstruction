# Batch 07A: explicit curve sections, taper and conversion

Completed 2026-12-06 JST. Saved research is in English.

## Reading and actual verification

Three new entire articles: Curve to Mesh, Set Curve Radius, Curve Circle.
Geometry and Shape were reread, retaining both earlier 03B ledger entries rather
than counting them again. All 27 figure occurrences / 24 unique supplied rasters
were inspected. No SVGs supplied by these pages.

Blender 5.2.0 LTS through MCP: 20 final numeric cases, four additional taper
type/direction controls, one welded-cap-copy control, and six final Cycles CPU
renders. Three comparison sheets inspected: caps, taper modes, explicit Radius
field. Four threads/32 fixed samples/seed 0/CPU OIDN/AgX/480x400. No render trials
discarded this batch. The evaluated geometry was copied to render Mesh Objects;
original Curve controls remained distinct in temporary research scenes.

## Findings and documented limits

| Mechanism | Actual observation |
|---|---|
| GN Scale default=1 | Point radius .5 and Set Curve Radius .5 did not change .08 m profile output |
| Explicit Radius -> Scale | Produced .04 m radius; constant Scale=2 instead produced .16 m |
| Positive taper graph, point radii .5 | Override .02/.08 m ends; Multiply .01/.04; Add .06/.12 |
| Taper point order | Ascending X varied radius; descending stayed constant in both POLY and Bezier controls, contrary to source's descending-first instruction |
| Legacy Fill Caps | Top looked sealed; evaluated cap rims remained separate, confirming the earlier 03B warning |
| Welded-copy diagnostic | Intended coincident rims welded at 1e-6 m: zero boundary/nonmanifold edges; no general welding/solid certificate |
| Path vs section resolution | Path 3/12 gave 90/270 vertices at fixed section settings; separate section budget changes are different |
| XY rectangular profile / tilt pi/2 | Section widths .16/.08 m swapped to .08/.16 m |
| Modified profile | Profile evaluated mesh moved +.2 m in x, but legacy bevel sweep matched unmodified-profile coordinates exactly |
| GN no/open/cyclic profile | Loose edge without profile; open profile stayed open despite caps; cyclic Circle+caps closed the simple fixture topology |

The source/runtime discrepancies are attached to the recipes as mandatory scope
conditions. No universal taper-direction or implicit-radius equation is claimed.
Runtime depth is radius excluding Extrude; finite polygon sampling can make a
bounding-box width differ from the nominal diameter. Nonuniform Object scale
made the selected round section elliptical. Branches, arbitrary twist frames,
joins, UV/material/attribute transfer, self-intersections, hollow pipe walls,
partial-span Map Taper and physical plant/pipe dimensions remain pending.

## Artifacts and integrity

`CURVE_SWEEP_READING.md`, `CURVE_SWEEP_PITFALLS.md`, three new cards (tapered
stem, custom-profile trim, direct GN profile sweep), source probe and checkpoint/
metadata builders. Existing `cable_tube.md` remains the earlier classic/official
asset recipe; no duplicate generic pipe card was added. Three metadata entries
contain six claims / eighteen resolved evidence references, with per-claim visual
flags (trim controls are numeric-only). Local metadata totals: 20/51 cards, eight
registries, 87 resolved references. No knowledge server/model evaluation.

One initial setup attempted an unsupported Curve DISPLACE modifier and failed;
the corrected profile test uses a GN mesh-output translation. An initial descending
taper diagnostic is retained, followed by isolated direction/type controls. The
final numeric pass adds graph scalar values/links after the renders; all previously
recorded render parameters exactly match the final probe. No additional renders
or appearance claims resulted from that instrumentation.

All temporary research Objects/Curves/Meshes/materials/lights/cameras/worlds/
node groups/scenes were removed. Final live state remains Scene `Scene`, empty
filepath, three Objects and Linear Rec.709 working space. No original save/open,
downloads, external model sessions, commits or pushes. The plain-Claude comparison
remains paused. Proposed sweep generator/LOD/audit mechanisms remain inference,
not production implementation or performance calibration.

## Cumulative checkpoint and next work

147 entire-text articles; 134 include every supplied figure. Initial-priority text
135/987 (13.68%); text plus figures 123/987 (12.46%). Extraction 2,361/2,361;
145 final render invocations, 151 display PNGs; 51 concise cards. Twelve text-read
articles lie outside initial priority; thirteen earlier articles retain pending
SVGs. No weighted overall completion percentage is claimed.

Next 07B: curve evaluation/resampling and tangent/normal/orientation prerequisites
for curved stems/trim and distribution, with bounded geometry controls. Earlier
library, Cloth, material/engine, advanced GN and SVG pending work remains in ledger.
