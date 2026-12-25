# World and sampling pitfalls, questions and mechanisms

Checkpoint 2026-12-06 JST, Blender 5.2.0. Sources/evidence: `WORLD_READING.md`.

| Trigger | Visible symptom / cause | Repair |
|---|---|---|
| Environment map treated as surrounding set geometry | Other views lack editable walls/exterior | Model required closed/unseen surroundings separately; World is distant illumination/background. |
| Camera background brightness confused with environment power | Unintended changes to object/reflection exposure | Separate camera-ray presentation deliberately or adjust the actual lighting; record which model is used. |
| Ordinary Image Texture used as if it were an environment lookup | Wrong directional projection | Use Environment Texture with the intended equirectangular/mirror-ball layout and interpretation. |
| World map rotated without checking reflected sources | Shadows/highlights point incorrectly | Validate diffuse and metal responses together; rotation is a lighting change. |
| World shadows disabled to brighten contact areas | Objects look floating despite correct positions | Restore `world.cycles.use_shadows` when physical occlusion is intended; don't sink geometry into the floor. |
| Infinite World Volume used as simple finite fog | Distant/world/sun contribution extinguished | Use an appropriate bounded volume; no fog render is validated here. |
| Sky angle UI degrees copied directly into Python floats | Wrong sun direction/size | Use radians for actual `sun_elevation`, `sun_rotation`, `sun_size`; recorded current schema applies. |
| Old sky model/property names copied unverified | API assignment fails or wrong model | Inspect actual enum; tested MULTIPLE_SCATTERING and `aerosol_density`, not guessed historical names. |
| Physically bright sky fixed by changing arbitrary material colors | Materials no longer consistent | Record exposure separately from sky parameters; compare under a known view/lighting contract. |
| MIS, Light Tree and denoising treated as one switch | Incorrect attribution of a cleaner image | Separate World sampling, scene Light Tree and denoising; compare matched sample/seed controls. |
| Sample cap assumed to be exact per-pixel count with adaptive on | Misleading performance/quality comparison | Record adaptive threshold/minimum and actual validation scope; this batch disables it for fixed-count controls. |
| Threshold or Min Samples 0 treated literally | Wrong stopping expectations | Source defines automatic selection for these zeros; inspect actual behavior before promising zero noise/work. |
| Denoising hides small detail loss | Smooth image mistaken for full fidelity | Inspect relevant details/reference/noise separately; the appearance and raw sampling pairs have different purposes. |
| Cycles ray graph copied into EEVEE unchanged | Unsupported flags/probe behavior | Use engine-specific validation; EEVEE aliases and world light-probe behavior remain runtime-pending. |

## Render questions with a repair for each no

1. Do shadow directions and metallic highlight locations agree with the intended
   environment? If no, inspect map/sky orientation before rotating scene props.
2. Are objects visibly grounded where geometry actually contacts the floor?
   If no, check world shadow settings and illumination as well as object placement.
3. Does changing only the visible background leave the intended illumination
   intact? If no, inspect camera-ray selection and which Background branch is used.
4. Is the sky's sun/shadow direction and extent appropriate under fixed exposure?
   If no, adjust elevation/rotation and angular size, then reassess exposure separately.
5. Does the sampling change improve the relevant noisy regions under matched
   sample/seed/denoising conditions? If no, revisit the cause and sampling model;
   don't assume one low-sample example proves a universal speedup.
6. Are fine object/material features preserved, not just visually smoothed?
   If no, inspect denoising passes/filtering, samples and geometry. Current tests
   are not a full detail-retention or convergence benchmark.
7. Does the modeled place remain editable/plausible from additional required
   views? If no, build missing surroundings; the World image is not those objects.

## Proposed mechanisms — not production implementation

- An environment contract should separate radiance image space/projection,
  orientation, strength, camera-only presentation and intended real geometry.
  Record ray-dependent art controls explicitly rather than hiding them in presets.
- A daylight builder can validate one intended solar contribution and avoid
  unintentionally adding an independent Sun to a sky already lighting its disc.
  Real sun fitting/weather calibration is not implemented by these probes.
- Sampling evaluation should record max/min/adaptive settings, seed, denoising
  and World/Light Tree choices, then compare repeated seeds or a reference when
  making quality/time claims. Only a scoped visual World-MIS pair exists here.
- A grounding diagnostic should distinguish geometric contact from missing
  occlusion/shadow response before proposing object-position changes.
- A reusable World adapter should inspect actual sky/sampling enums and engine
  capabilities. Current schema/assignment helpers exist; a production compatibility
  adapter, migration tests and automated configuration optimizer do not.
