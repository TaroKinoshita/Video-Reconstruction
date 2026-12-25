# Batch 04C — Sheen, diffuse sheets and normal-data interpretation

Date: 2026-12-05. Status: this bounded surface-material investigation is complete.
Overall research, advanced material coverage and the production knowledge system
remain unfinished. This is not completion of the Cloth simulation stage.

## Reading and efficient scope

Seven new whole-text articles read: Sheen BSDF, Translucent BSDF, Normal Map,
Tangent, Image Texture, Image Settings and Mix Shader. All raster figures
reviewed. Sheen/Translucent SVG behavior diagrams remain unreviewed because of
the previously recorded viewer limitation; those articles are not counted as
complete text-and-figure reviews. External sample/material resources were not loaded.

Reused the Principled/Bump/UV/coordinate foundation, scene lifecycle, sphere and
backdrop helpers, and comparison-sheet code. Batched actual node-schema reads,
then checked explicit image/UV/convention state in one geometry probe. A small
original analytic normal PNG avoids importing an external material or film image.

## Observed results that matter for scene generation

1. Principled sheen changes fiber-like reflection response on an unchanged
   sphere. Lower sheen roughness has a more concentrated edge response; higher
   gives broader colored brightening in this rig. No fiber geometry is generated.
2. Under matched back/front lights, a mixed diffuse-transmission sheet brightens
   while keeping a diffuse surface appearance. Pure white Transparent exposes
   the sharp background and makes the sheet disappear. These are different models.
3. The sheet's folds are static analytic geometry. No Cloth simulation, pinning,
   collision, caching, weave, seam or thickness construction has been validated.
4. Tangent normal maps require data color-space, convention and UV-frame
   agreement. Incorrect sRGB interpretation or a mismatched tangent UV gives
   different highlights without adding geometric relief.
5. Current Normal Map exposes OPENGL/DIRECTX convention and ORIGINAL/DISPLACED
   base selection; these should be inspected rather than blindly flipping green
   or using an API from another version. Displacement-base interaction is pending.
6. Every normal-map specimen still has four vertices/one face and identical
   bounds. Normal strength cannot restore a missing silhouette/cavity.
7. Symmetric periodic normal data made the convention difference less obvious.
   Retained those controls and added only two further renders with a Y-biased
   original fixture; the difference became easier to inspect under fixed lights.
   This is a diagnostic refinement, not a calibrated natural material or bake.
8. Explicitly owning image datablocks prevents interpretation changes from
   mutating unrelated images. The final cleanup includes images as well as meshes,
   materials, lights, cameras and worlds.

## Evidence and validation limits

Thirteen final original renders: three sheen, three sheet-transmission, five
initial normal-data controls and two asymmetric convention controls. Cycles CPU,
480 × 400, 32 samples, four threads, seed 0, denoising and AgX; path/accuracy
settings are recorded. Four comparison sheets and the original fixture were
visually inspected. These are comparison settings, not production fabric values.

New code: `src/vrecon/scene/manual_cloth.py`; original fixture generator:
`scripts/knowledge/research/make_normal_fixture.py`. Five source hashes, image
fixture formulas/hashes, PNG hashes, raw node schemas, geometry/input checks and
final clean state are retained in `evidence/cloth_*_5_2_0.json`.

Standalone Sheen distributions, anisotropy Tangent rendering, EEVEE, alpha/movie
sampling, filtering/precision performance, transformed/deformed/mirrored UVs,
displacement bases, physical weave/thickness and all-view fabric QA remain
pending. Source Image/Normal Map examples were read, not downloaded as assets.
No film reconstruction quality improvement or automatic fabric builder is claimed.

Original Scene, empty filepath and three objects were retained; no research scene
or owned datablocks/images remained. No downloads, paid service, external Claude,
V2V, commit or push was performed. The separate Claude comparison stays paused.

## Deliverables and cumulative checkpoint

`CLOTH_NORMAL_READING.md` retains detailed options/conditions/source distinctions;
`CLOTH_NORMAL_PITFALLS.md` adds symptoms, repairs, visual questions and unimplemented
production proposals. Three cards were added: sheen surface, diffusely transmitting
sheet and normal-mapped surface. Existing basic notes now point to the conditions.

Cumulative: **75 full-text articles, 66 complete text-and-figure reviews,
79 final original diagnostic renders and 23 cards (each at most 30 lines)**.
Initial-priority coverage: **72/987 text-read (7.29%)**, 63/987 with all figures.
Extraction remains 2,361/2,361. These counts measure coverage, not weighted overall
work completion, material quality or film reconstruction success.

Next bounded batch: 05A, camera and color-management fundamentals. Broaden core
coverage while keeping advanced materials, SVGs, true/adaptive displacement,
EEVEE and full Cloth work attached to their pending ledger entries.
