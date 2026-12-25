# World, environment, procedural sky and sampling — Batch 05B

Checkpoint: 2026-12-06 JST; reading began on 2026-12-05. Whole text and every
supplied figure reviewed for ten new articles: World Environment, Environment
Texture, World Output, Cycles World Settings, Sky Texture, Background, Light Path,
Light Falloff, Cycles Sampling and EEVEE World Settings. No SVG figures occur on
these ten pages. Previously reviewed Area/light properties and noise tradeoffs
are reused, not counted again as new reading or a repeated lighting pilot.

Actual runtime: Blender 5.2.0 LTS. Nine original Cycles CPU comparisons use a
synthetic environment or built-in procedural sky, with zero Light objects.
No external HDRI, source example blend, reference footage or downloaded asset.

## Background appearance versus emitted environment light

Sources: `render/lights/world.html`, `render/shader_nodes/shader/background.html`,
`render/shader_nodes/output/world.html`, `render/cycles/world_settings.html`.

- World Surface supplies distant background emission and illumination. There
  is no ordinary two-way geometry interaction between a finite prop and the
  infinitely distant environment. A world map is not editable wall/ceiling
  geometry, and does not satisfy the project's complete unseen-set requirement.
- Background Color/Strength drives World Surface. Background is intended for
  World output, not a generic replacement for a mesh's surface BSDF.
- World Output has Surface and Volume inputs and ALL/EEVEE/CYCLES target enum.
  The source warns that infinite World Volume occludes the infinitely distant
  surface, so assigning both does not create ordinary finite fog plus unchanged
  distant lighting. A bounded volume is the suitable mechanism for finite fog
  according to the source; not newly rendered in this batch.
- World Viewport Display Color is a display aid; it is not the World shader's
  environment-light intensity. No viewport-background operation was performed.
- A Light Path Is Camera Ray → Mix Shader can select a separate Background
  for camera rays while other paths use environment lighting. The controlled
  camera-only blue background preserves the objects' visible illumination and
  metallic reflection structure, unlike rotating or strengthening the environment.
  This is ray-dependent artistic control, not a physically unified environment.
- The source illustration adds camera/glossy flags with a clamped Math Add and
  mixes low-/high-resolution environment colors. Our camera-only test mixes
  Background shaders and does not change the glossy branch. Do not copy the
  image's exact selection and then describe it as camera-only.
- Raising Background Strength from 1 to 2 brightens background and objects in
  the controlled render. Final PNG bytes need not double because the view is
  tone mapped; the previous linear/color pipeline contract still applies.

## Environment mapping and an original linear fixture

Source: `render/shader_nodes/textures/environment.html`; Image Settings/Mapping
were previously read. All environment/source-node raster examples inspected.

- Use Environment Texture for environment projection, rather than assuming an
  ordinary flat Image Texture has the same direction mapping. Supported
  projections are EQUIRECTANGULAR and MIRROR_BALL in actual RNA.
- Source unconnected Vector maps the environment with Z up. A direction lookup
  is not an object's local-meter surface pattern. Our explicit tested graph is
  World Generated → Mapping (VECTOR) → Environment, with no translation/scaling.
- The two controlled orientations use Mapping Rotation Z 0 and pi/2. Light
  direction, floor shadows and metal highlight position visibly move. This
  verifies that graph in this World context; no geographic azimuth, film sun
  direction or universal convention for every imported map was fitted.
- Actual interpolation enums are Linear/Closest/Cubic/Smart. Smart requires
  OSL according to the article. All tests use Linear; no filtering/OSL performance
  or mirror-ball conversion was demonstrated.
- Color interpretation belongs to the source image/OCIO pipeline. An HDRI
  radiance image should not be classified as generic Non-Color merely because
  its values exceed one. Our fixture is known scene-linear Rec.709 data and
  remains explicitly Linear Rec.709 in the tested file working space.
- Original fixture: 128 × 64 RGBA 32-bit EXR, background (0.05,0.07,0.1), one
  rectangular region (18,12,6) at pixel half-open bounds [22,43]–[34,55], bottom
  origin. Saved/reloaded samples confirm 18 and 0.05 were retained, not clipped
  into a display PNG. It is not a measured real environment or a sun calibration.
- One fixture is generated once and loaded as owned image datablocks for all
  environment cases. Formula/layout and EXR/source hashes are retained. The
  manual's third-party example HDR image was inspected as documentation only.

## World shadows, ray visibility and mist data

Source: `render/cycles/world_settings.html`.

- World ray visibility controls which paths see the environment; the selected
  camera-only shader example is not a test of every visibility flag or engine.
- Actual `world.cycles.use_shadows` controls world shadow casting. Disabling it
  removes contact/occlusion shadow structure in the matched render and makes
  spheres look floating, although their geometry/positions do not change.
  Do not lower objects into the floor to compensate for a shading setting.
- `world.cycles.is_caustics_light` and world Max Bounces are distinct controls.
  Caustic object participation and world caustic settings were read/schema-checked,
  not demonstrated as a general caustics optimization.
- Mist requires the View Layer pass and creates normalized depth data for
  compositing. Start, Depth and Falloff shape that data; it is not a bounded
  scattering medium, nor proof that simply enabling a pass adds physical fog.
  Source QUADRATIC/LINEAR/INVERSE_QUADRATIC descriptions were read, not verified
  as numeric physical-distance equations. No mist/pass/compositor test here.
- Volume sampling Distance/Equiangular/Multiple Importance, Linear/Cubic
  interpolation and biased-world Step Size have separate roles. The biased
  precondition matters; none is a knob for fixing environment-map orientation.
  Actual world volume settings were inspected; volume performance remains pending.
- Light Groups can assign the World Surface to a group, creating the group if
  necessary. No light-group passes, recombination or delivery workflow was run.

## World importance sampling: controlled scope

Source: Cycles World Settings plus `render/cycles/render_settings/sampling.html`.

- Actual world sampling enum is NONE/AUTOMATIC/MANUAL. Auto or Manual enables
  importance sampling; None disables it. It is not the same option as scene
  Light Tree or material emission sampling. Avoid an invented old generic MIS
  flag when assigning current World settings.
- Map resolution trades representation of small bright features against memory/
  sampling overhead. The controlled cases use Manual resolution 256 for the
  synthetic 128 × 64 image; no memory/performance resolution sweep was made.
- Two matched diagnostic images compare NONE versus MANUAL at exactly 16 sample
  cap, adaptive sampling off, denoising off, seed 0, same geometry/map/view. The
  Manual image has less obvious coarse bright speckling and better-resolved
  diffuse illumination in this fixture. It still has visible noise.
- This is one seed/scene/low sample count, not a measured speedup, convergence
  proof, universal ranking over Automatic, or evidence that arbitrary production
  interiors/HDRIs will improve equally. No render-time benchmark or reference
  error curve was produced. Do not compare it as equal quality to the separately
  denoised 64-sample appearance images.
- Source MIS illustration reports equal 25-second examples with different sample
  counts (1500/1000). Those are documentation examples, not our experiment results.

## Procedural sky: current API and fixed viewing conditions

Source: `render/shader_nodes/textures/sky.html`.

- Source distinguishes Single Scattering, Multiple Scattering, Preetham and
  Hosek/Wilkie. Actual 5.2 enum is SINGLE_SCATTERING/MULTIPLE_SCATTERING/
  PREETHAM/HOSEK_WILKIE. Do not assume a copied NISHITA identifier is valid in
  this runtime. Source marks several older models legacy; no version-history
  date or cross-version compatibility was independently established.
- Multiple Scattering is based on the cited atmospheric work and described as
  more accurate by the manual. This batch tests its appearance controls, not
  that physical accuracy against measurements or all other models.
- Sun size/elevation/rotation display as degrees, while assigned Python angles
  are radians. The two renders use elevation 15/60 degrees, rotation 0, disc
  enabled, intensity 1, angular diameter 0.545 degrees. Only elevation changes.
- Fixed other controls: altitude 100, Air/Aerosols/Ozone 1, Ground Albedo 0.3,
  Background Strength 1. Actual aerosol property is `aerosol_density` rather
  than guessing the historical `dust_density` spelling.
- Altitude is the modeled atmospheric observer height per source (meters in the
  UI); it is not automatically fitted from our camera's scene Z coordinate.
  Turbidity/source sun-direction controls apply according to model; their full
  cross-model interactions were read but not rendered.
- Source turbidity examples span 2 Arctic-like, 3 clear, 6 moist and 10 hazy;
  these source categories are not parameters we calibrated to real weather.
- Both sky renders use AgX Exposure -6, held fixed. The source warns physical
  scattering skies are very bright by default. Camera exposure adjustment is
  different from changing sun/sky power and should be recorded separately.
- No separate Sun light is added, so the sky-disc test does not accidentally
  double-count a second modeled sun. The lower sun gives longer shadows; the
  higher sun changes illumination and shadow extent in the actual comparison.
  Real sunlight/weather reconstruction and spectral calibration remain pending.
- The page's generic Vector/default-Generated wording does not establish an
  arbitrary object-meter mapping for World sky evaluation. Tests use the model's
  ordinary unconnected Vector, not a fabricated mesh-coordinate sky material.

## Sampling, denoising and guiding: read vs exercised

Source: `render/cycles/render_settings/sampling.html` (entire page, no figures).

- Samples are a maximum with adaptive sampling, not a promise every pixel gets
  that count. Viewport sample 0 permits indefinite rendering; Time Limit 0 disables
  the limit and the source says preprocessing time is excluded. No timeout test.
- Noise Threshold enables adaptive stopping; source typical range 0.1–0.001 is
  context-dependent. Threshold 0 guesses automatically; Min Samples 0 also chooses
  automatically. Neither should be described as exact zero noise or zero work.
- Actual `use_adaptive_sampling`, `adaptive_threshold` and `adaptive_min_samples`
  assignment .02/8 was checked, not rendered as a performance/quality comparison.
  All nine actual diagnostics explicitly disable adaptive sampling for fixed
  maximum-count controls. This does not retroactively claim every earlier batch's
  sample cap was a measured per-pixel count.
- Seven appearance renders use 64 samples, CPU OpenImageDenoise, Albedo+Normal
  input, Accurate prefilter and GPU denoising disabled. The two MIS controls use
  16 with denoising off. Automatic/OptiX/GPU support depends on runtime/devices;
  static enum listings need not fully enumerate available denoisers.
- Source warns RGB-only denoising can blur fine details; input passes and
  prefilter quality/speed tradeoffs matter. Denoising does not restore missing
  paths or guarantee detailed geometry/material correctness. Only selected
  OIDN appearance output is exercised, not all quality/prefilter/device modes.
- Path Guiding is CPU-only per source and learns difficult directions through
  training. Source 128–256 training samples is a typical range, not a universally
  optimal preset. Surface/volume guiding and complex caustic limitations were
  read; actual `use_guiding`/training properties inspected, not enabled/rendered.
- Light Tree considers distance/estimated intensity, reducing noise in suitable
  cases at per-sample cost. Custom falloff, visibility and complex shader setups
  may reduce its effectiveness. `use_light_tree=True` stays fixed in our tests;
  the observed MIS difference is not a separate Light Tree benchmark.
- Light Threshold probabilistically omits small contributions; zero disables.
  Automatic/Classic/Blue-Noise patterns change sampling behavior; visually smoother
  frequency distribution is not necessarily lower total error. Source scrambling
  controls can trade artifacts/performance and are incompatible with Blue-Noise.
- Seed 0 is held fixed. Animated Seed changes per-frame noise; no temporal
  stability/animation test or claim of improved denoised animation was made.
- Min light/transparent bounces affect termination versus efficiency; layer
  overrides can be used, bounded or ignored. Source sample subsets require the
  full intended Max Samples and compatible offsets/lengths for later merging.
  That example merge command was read as reference, not executed or distributed
  to other processes/machines. No subset/merge test was run.

## Light Falloff and EEVEE World limits

Sources: `render/shader_nodes/color/light_falloff.html`,
`render/eevee/world_settings.html`; prior light properties remain separate evidence.

- Light Falloff is Cycles-only. Quadratic with Smooth 0 preserves ordinary
  inverse-square behavior. Linear/Constant are deliberate nonphysical changes
  and can increase accumulated energy over GI bounces. Smooth limits near-source
  intensity, with source stated maximum Strength/Smooth. The Smooth=0 exception
  must not be used as a denominator in a naive formula. No falloff render here.
- The Light Path node exposes camera/shadow/diffuse/glossy/singular/reflection/
  transmission/volume flags plus lengths/depths. Transparent passes do not count
  as normal Ray Depth; Portal Depth counts Ray Portal traversals. Only camera
  selection is rendered in this batch; no generic ray-portal implementation.
- Its EEVEE section lists aliases/unsupported outputs and mentions SSR/light
  cache terminology. Do not assume a Cycles ray graph works identically there;
  no current EEVEE behavior was validated from those labels alone.
- EEVEE World stores lighting in an internal light probe and treats it as indirect
  where Cycles treats it as direct, per source. Probe resolution and sun extraction
  therefore require engine-specific evaluation, not copying Cycles MIS settings.
- EEVEE can extract excess bright environment contribution as a Sun: threshold
  0 disables extraction, with separate angle/shadow settings. This does not prove
  equivalence to our Cycles sky-disc test or authorize adding duplicate sunlight.
  Source EEVEE Mist uses the same depth-pass concept; no EEVEE render/probe bake.

## Evidence and retained uncertainty

`evidence/world_rna_5_2_0.json`: current World/sky/sampling schemas, details/defaults.
`.../world_fixture_5_2_0.json`: synthetic linear EXR layout/readback/source hash.
`.../world_probe_5_2_0.json`: graph/API assignments, not a full shader numerical proof.
`.../world_renders_5_2_0.json`: nine final PNG renders, four inspected comparison
sheets, source/fixture/output hashes and clean original scene/file state.

Pending: EEVEE actual behavior, automatic sampling/map-resolution sweeps, repeated
seeds/reference-error/timing/memory/convergence, Adaptive/Guiding/Light Tree tests,
portals, fog/mist/light groups/caustics and physical sunlight/environment fitting.
Worlds do not replace modeled editable unseen walls/exteriors. No production
reconstruction improvement, external HDRI asset or general optimal preset claimed.
