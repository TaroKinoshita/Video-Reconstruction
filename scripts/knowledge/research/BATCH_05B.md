# Batch 05B — World lighting, procedural sky and environment sampling

Checkpoint: 2026-12-06 JST; reading began on 2026-12-05. Status: this bounded
investigation is complete. Overall research, advanced quality/performance and
the production knowledge system remain unfinished.

## Reading and efficient scope

Ten new whole-text articles with every supplied figure reviewed: World Environment,
Environment Texture, World Output, Cycles World Settings, Sky Texture, Background,
Light Path, Light Falloff, Cycles Sampling and EEVEE World Settings. None of these
pages has SVGs, so this batch adds ten completed text/figure reviews. Prior Area
Light/light-property and noise work was reused rather than rerun/count it twice.

Reused temporary scene/image ownership, procedural specimen and graph-record
helpers. One small synthetic linear EXR was generated and read back once, then
reused as the known environment for all relevant comparisons. No downloaded HDRI,
sample blend, external image or film frame was needed.

## Observed results that materially affect generated scenes

1. Rotating the same environment by pi/2 changes shadows and metallic reflection
   highlights. Environment orientation is a lighting decision, not just decoration.
2. Is Camera Ray selects a separate visible background while retaining the
   environment-lit object/reflection appearance in the control. This is deliberate
   ray-dependent art control; it does not create surrounding editable geometry.
3. Background Strength 2 brightens illumination/background compared with 1. Final
   tone-mapped byte values are not a direct linear energy ratio.
4. `world.cycles.use_shadows=False` removes contact shadow structure and makes
   unchanged correctly placed spheres appear floating. Check illumination/shadows
   as well as coordinates before moving geometry to repair a grounding problem.
5. Actual Sky type MULTIPLE_SCATTERING and `aerosol_density` were assigned in
   Blender 5.2.0. Sun angle properties are radians. Fixed-exposure 15/60-degree
   elevations produce different illumination and shadow extent without a second
   Sun object or any imported environment asset.
6. Matched World NONE/MANUAL cases at 16 samples, adaptive off, denoising off,
   seed 0 show less coarse bright speckling with Manual in this synthetic scene.
   This is a scoped visual observation, not measured speedup/convergence or a
   universal sampler/Automatic comparison.
7. Adaptive-sampling threshold/minimum assignment was checked separately, not
   rendered as an optimization test. Sampling controls rays; adaptive subdivision
   controls geometry and remains for the next investigation.

## Evidence and limits

Nine actual renders/final PNGs: Cycles CPU, four threads, 480 × 400, seed 0,
AgX. Seven appearance cases use fixed 64 samples with CPU OIDN/Albedo+Normal/
Accurate prefilter. Two raw sampling controls use fixed 16 with denoising off.
All four comparison sheets were visually inspected. There are zero Light objects;
the synthetic environment or built-in procedural sky provides illumination.

New code: `src/vrecon/scene/manual_world.py`. Actual node/World/sampling schema,
API assertions, fixture layout/readback, source/EXR/PNG hashes and final state are
retained in four `evidence/world_*_5_2_0.json` files. Fixture generation saves data
but is not an extra light-transport render.

Pending: actual EEVEE probes/sun extraction, Automatic/map-resolution sweeps,
repeated seeds/reference errors/timing/memory, Guiding/Light Tree/adaptive sampling,
mist/fog/light groups/caustics and physical sunlight/environment fitting. Light
Falloff and many Sampling options received close reading/schema checks, not a
render for every mode. Source benchmark numbers are not our performance data.

Worlds do not satisfy the project's modeled closed/unseen surroundings requirement.
These are controlled mechanism fixtures, not a completed film set. No reconstruction
quality improvement or automatic production lighting system is claimed.

Original Scene, empty filepath, three objects and file-wide Linear Rec.709 working
space were preserved; no owned research scenes/data/images remained. No external
assets, downloads, paid services, Claude comparison, V2V, commit or push.

## Deliverables and cumulative checkpoint

`WORLD_READING.md` retains detailed prerequisites/options/limits;
`WORLD_PITFALLS.md` adds symptoms, repairs, visual questions and unimplemented
production proposals. Three cards added: environment World, procedural sky and
matched environment sampling. Existing basic notes now point to the conditions.

Cumulative: **94 full-text pages, 82 complete text-and-figure reviews,
96 actual final renderer invocations, 102 final display PNGs and 29 cards
(each at most 30 lines)**. Initial-priority text coverage: **89/987 (9.02%)**,
with 77/987 including all figures. Counts include short index pages and do not
measure weighted overall work completion. Extraction remains 2,361/2,361.

Next bounded batch: 05C, true shader displacement and adaptive subdivision.
Retain adaptive ray-sampling optimization, broader engine/performance, SVG and
Cloth work explicitly pending. The separate Claude comparison stays paused.
