# Batch 04B — Glass, transparent sheets, bounded absorption and light paths

Date: 2026-12-05. Status: this bounded investigation is complete. Overall research,
pending source diagrams, engine coverage and the production knowledge system remain open.

## Reading and efficient verification scope

Eleven new whole-text articles read: Glass, Transparent, Refraction, Volume
Absorption, Surfaces, Volumes, Cycles Material Settings, EEVEE Materials,
Cycles Light Paths, Reducing Noise and Material Output. All supplied raster
figures inspected, including complete noise before/after sets and the enlarged
glass-shadow graph. Four articles still have SVG figures pending. Current image
viewing does not support SVG, and Node/browser tool kernel initialization failed
before it could display them. Those articles are not falsely counted as complete
text/figure reviews. The earlier two Principled diagrams also remain pending.

Reused the already checked Principled material foundation, scene lifecycle,
sphere geometry, graph endpoint recording and comparison-sheet builder. One
temporary schema inspection and geometry/link probe established actual APIs.
Ten sequential Cycles CPU comparisons isolate selected shape/model/roughness/
absorption/path-budget changes; there was no full parameter-permutation sweep.

## Findings that materially affect generated scenes

1. White Transparent leaves the checker straight and undistorted; gray Transparent
   creates straight-through attenuation. Neither is equivalent to refracting glass.
2. The same closed sphere renders differently with normal thick transmission and
   Thin Wall. That toggle changes the optical model, not geometric thickness.
3. An unpaired quad using a thick dielectric shifts the checker differently from
   either a thin-wall quad or a real 0.12-thick closed pane. Choose the intended
   representation instead of assigning one generic glass shader to every surface.
4. Roughness 0.28 blurs reflection/transmission on the unchanged closed sphere;
   this does not repair missing interfaces or establish measured frosted glass.
5. Adding bounded Volume Absorption to the white glass surface visibly colors
   the interior. This differs from a flat tinted Transparent overlay and is not
   a measurement of physical absorption coefficients.
6. Transmission limit 0 made the otherwise transmitting sphere mostly black,
   retaining reflected highlights. The comparison at 8 transmits the checker.
   Transparent bounce limits control a different mechanism.
7. EEVEE's Thickness is a geometry approximation. The unlinked socket already
   reads default 0; the source says this still uses automatic thickness. Explicit
   zero connection plus Slab was checked as API state, not EEVEE image behavior.
8. The Refraction input prose omits IOR, but its source figure and actual node
   schema expose it. Material Output's older image omits Thickness, which actual
   RNA includes. Screenshots alone are insufficient API specifications.
9. Existing color advice needed qualification: an opaque/diffuse noise heuristic
   must not cap every transparent/glass shader color below white. Noise settings
   also need explicit accuracy tradeoffs rather than indiscriminate presets.

## Diagnostic settings and evidence limits

Ten final original renders: 480 × 400, Cycles CPU, 48 samples, four threads,
seed 0, denoising, AgX. Three comparison sheets visually inspected. Path budgets,
caustic/filter/clamp choices, material inputs and geometry are recorded. Caustics
were disabled, so physically accurate transmitted shadows/illumination are not
certified. The zero-transmission case is deliberate, not a failed render.

The probe confirmed an open quad versus closed pane/sphere, pane volume and an
explicit EEVEE Thickness connection. It does not evaluate arbitrary nested
geometry or every shader numerically. Standalone Glass/Refraction appearances,
EEVEE rendering, alpha compositing, caustics, density/thickness calibration,
all-view production QA, speed and convergence remain pending.

Code: `src/vrecon/scene/manual_glass.py`. Source and PNG hashes, raw node/material/
Cycles schema, probe output and final state are retained in the three
`evidence/glass_*_5_2_0.json` files. Original Scene/filepath and three objects
were preserved; no research scene/datablocks remained after cleanup. No downloads,
paid services, external models, film imagery, Claude experiment, V2V, commit or push.

## Deliverables and cumulative checkpoint

`GLASS_READING.md` retains detailed prerequisites/options/limitations;
`GLASS_PITFALLS.md` adds symptoms, repairs, visual questions and clearly marked
unimplemented mechanism proposals. Four concise cards were added: bounded glass,
thin transmissive sheet, straight transparency and absorbing glass. Existing
basic notes now distinguish component-specific color advice and path budgets.

Cumulative: **68 full-text articles; 61 complete text-and-figure reviews;
66 final original diagnostic renders; 20 cards, each at most 30 lines**.
Within the initial priority set: **66/987 articles text-read (6.69%)**, with
59/987 including all figures. Extraction remains 2,361/2,361. These page counts
are coverage measures, not weighted overall work completion or film quality.

Next bounded batch: 04C, fabric/sheen/translucency and normal-map prerequisites.
Retain SVG diagrams, EEVEE actual appearance, advanced caustics and true/adaptive
displacement as explicit pending work. The separate Claude comparison stays paused.
