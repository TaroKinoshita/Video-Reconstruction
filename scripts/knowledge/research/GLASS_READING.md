# Glass, transparency, volume and light paths — Batch 04B

Date: 2026-12-05. Whole text read for 11 new pages, named in this record and the
ledger. All their raster figures inspected. Glass, Transparent, Light Paths and
Reducing Noise still have SVG diagrams pending; those four articles are not
counted as completed text-and-figure reviews. The two older Principled SVGs also
remain pending. The image viewer rejects SVG; a local Node/browser tool attempt
failed at kernel initialization before it could render anything. No visual
review of those SVGs is inferred from filenames, raw markup or article text.

Runtime observations are Blender 5.2.0 LTS. The ten render cases use Principled
transmission, Transparent BSDF and Volume Absorption in Cycles. Standalone Glass
and Refraction nodes received schema inspection, not their own render comparison.

## Surfaces: transmission is broader than refraction

Source: `render/materials/components/surface.html`.

- A BSDF describes surface scattering; reflection stays on the incident side,
  transmission exits the other side. Refraction is transmission that changes
  direction. Transparency without refraction is therefore not a glass model.
- The BSDF handles direct-light response and reflected/refracted surroundings
  together. Do not separately tune a fake highlight and a disconnected world
  reflection and claim that the resulting material is physically consistent.
- Surface roughness spreads glossy responses; emission is a different surface
  contribution. Surface shading alone does not establish a volume's interior.

## Glass BSDF, Refraction BSDF and Transparent BSDF

Sources: `render/shader_nodes/shader/glass.html`, `.../refraction.html`,
`.../transparent.html`. All raster examples/node images reviewed at usable size.

- Glass combines reflection and refraction. Its Color is wavelength-dependent
  surface transmission probability, not simply opaque paint. White preserves
  the transmission color; darkening it is not equivalent to volume absorption.
- Glass Roughness changes refraction sharpness. IOR 1 passes straight through
  according to the source; increasing IOR changes bending. Current runtime Glass
  node default IOR is 1.5, while the supplied old-style screenshot shows 1.45.
  Defaults from screenshots are not automatically current API defaults.
- Runtime Glass distributions are BECKMANN, GGX and MULTI_GGX; Beckmann is marked
  Cycles-only in the article. Multiple scattering is documented as more energy
  conserving; no speed/convergence ranking was benchmarked here.
- Glass supports Cycles Thin Film inputs: nanometer thickness, zero disables,
  roughly 100–1000 nm produces strong interference according to the page. IOR
  matching the surrounding optical medium removes the effect. Film remains
  documentation/schema-only in this batch.
- Refraction is a building block. The manual recommends combining it with a
  reflective component using Fresnel rather than using it alone: otherwise
  grazing regions can become too dark. This is not a full glass recipe by itself.
- The Refraction article's input prose omits IOR, but its source node figure and
  actual `ShaderNodeBsdfRefraction.inputs['IOR']` expose it (default about 1.45).
  Preserve that source/API distinction. Its distributions are BECKMANN/GGX.
- Transparent BSDF passes straight through without bending or changing the ray
  type. Pure white is fully transparent; gray attenuates passing light. Repeated
  transparent interfaces can compound attenuation without representing optical
  travel through a physically bounded colored interior.
- Matched sphere render: white Transparent leaves the checker visible without
  spherical distortion; Color 0.65 produces a dark, straight-through silhouette.
  Neither result is a substitute for refracting glass. The sphere's front/back
  interfaces are retained in the geometry; the material changes their response.
- Film alpha/compositing is a separate issue. The source says other refractive
  transmission BSDFs are opaque in alpha because they change ray direction;
  Transparent supports alpha-over use. No film-transparent PNG or alpha pass was
  measured here, so compositing behavior is documentation-only in this batch.

## Principled transmission, thin walls and actual thickness

Source: previously read `render/shader_nodes/shader/principled.html`; new
Surface/Volume/engine-settings prerequisites constrain its use.

- Tested thick material: white Base Color, Metallic 0, Transmission Weight 1,
  IOR 1.5, Roughness 0, Thin Wall False. These settings are illustrative; no
  named glass or measured optical properties were fitted.
- The original radius-0.65 sphere is a closed mesh with 1,986 vertices and
  2,048 faces; no boundary/nonmanifold edges in the probe. Closed pane is
  1.6 × 0.12 × 1.6 scene units, eight vertices/six faces, volume about 0.3072.
  These dimensions are diagnostics, not a window-pane thickness recommendation.
- A single quad has four boundary edges and one interface. Giving it the thick
  material is not equivalent to an entry/exit pair in a solid pane. In the
  oblique render the unpaired interface shifts the checker differently from
  either the Thin Wall quad or the actual closed pane.
- Thin Wall is a Boolean input on Principled, assuming zero optical thickness
  and mirrored layers per the article. It does not create mesh thickness or
  fill open boundaries. A closed sphere with Thin Wall toggled also differs from
  the thick sphere: this intentionally tests a model change, not a valid claim
  that any spherical solid should be treated as an infinitesimal sheet.
- The thin quad largely preserves the background's direction while retaining
  surface response; the solid pane has a visible edge and a different checker
  shift. Both are useful observations, not a universal rule that all glass
  panes must use one shader mode regardless of importance and geometry.
- Raising sphere Roughness to 0.28 blurs the checker/reflections. Geometry and
  bounce budgets are unchanged. Blur is not proof of correct geometry or a way
  to repair a missing interface. Frosted-glass microstructure was not modeled.

## Bounded volumes and colored absorption

Sources: `render/shader_nodes/shader/volume_absorption.html`,
`render/materials/components/volume.html`.

- Volume Absorption removes light during travel through the interior. Connect
  its Volume output to Material Output Volume; retain the glass surface on
  Surface. Replacing Surface with this node confuses the two domains.
- The controlled sphere comparison adds only Absorption Color (0.15,0.55,0.8)
  and Density 1.5 to the same white-surface material. It becomes visibly blue
  while retaining refracted geometry. This is not a calibrated Beer-Lambert
  measurement or a test of every color/density convention.
- Density describes interaction probability per travel distance. Object size,
  bounded interior and ray paths matter. A surface-tint adjustment is not an
  interchangeable model of a thicker light path. No pair of measured slab
  thicknesses or physical absorption coefficients was fitted here.
- Mesh volumes need closed manifold boundaries with outward normals. These
  determine entry/exit. Holes, inward faces and overlaps must be diagnosed as
  geometry, not hidden by changing density or raising samples.
- Principled Volume combines scattering/absorption/emission; individual Volume
  Scatter and Emission can be composed for more control. The source's smoke,
  component and density examples were read/inspected; no smoke/fire simulation
  or general volume-node recipe was constructed in this batch.
- For volume scattering, anisotropy 0 is nondirectional, positive favors forward
  and negative backward. More scattering bounces can matter; source default
  Cycles volume bounces 0 is single scattering, EEVEE lacks multiple scattering.
  Absorption-only tests do not establish volumetric-scattering quality.
- World volume fills infinite space. The source warns that world surface and
  sun lighting can be extinguished by that model; a bounded scene-enclosing
  mesh is preferable for finite fog. This is not a new fog rendering test.

## Material Output and EEVEE Thickness

Sources: `render/shader_nodes/output/material.html`,
`render/eevee/material_settings.html`.

- Surface, Volume and Displacement are distinct Material Output inputs. The
  engine target enum is ALL/EEVEE/CYCLES; separate output targets can specialize
  graphs. The old source image omits Thickness, which actual 5.2.0 RNA includes.
- Thickness is EEVEE's approximation of inner structure, not mesh extrusion.
  With nothing connected, the documented fallback uses the object's smallest
  dimension. A connected thickness is object-space and scales with the owner.
  Connected zero disables that approximation and uses one interface.
- Actual unlinked socket default is already 0. Setting/reading that number
  alone must not be interpreted as evidence that the fallback was disabled.
  Probe explicitly links a Value node 0, sets `material.thickness_mode='SLAB'`,
  `surface_render_method='DITHERED'`, `use_raytrace_refraction=True` and checks
  assignment/link state. EEVEE rendered appearance remains unverified.
- The Principled Thin Wall source specifically calls for Thickness 0 with Slab
  in EEVEE. Sphere versus Slab controls approximate inner geometry; it does not
  make a physically thick pane an actually bounded dielectric in Cycles.
- Objects inside the thickness distance may not refract or cast shadows as
  expected because the approximation skips that inner region. Compound meshes
  should use appropriate part thickness (e.g. leaves), not the full canopy size.
  Thickness can be baked into textures/attributes; not tested here.
- From Shadow refines thickness using shadow maps, taking the minimum with the
  material-defined value; the source warns of sample-dependent cost. Actual
  property `use_thickness_from_shadow` was inspected, not benchmarked.

## EEVEE surface and volume settings: schema checked, no EEVEE renders

Source: `render/eevee/material_settings.html` (whole text, Alpha Clip graph reviewed).

- Dithered supports grayscale hashed transparency, passes and ray tracing. It
  renders layers; transmission sees previously rendered layers or falls back to
  probes. Raytraced Transmission changes transmitted-color evaluation and the
  surface's contribution to lighting other surfaces as described in the manual.
- Blended permits colored transparency but is incompatible with passes/ray
  tracing. Sorting is per object origin, not per pixel or triangle, so complex
  transparent meshes can sort incorrectly. Thousands of sorted objects also cost
  performance per source; this is a limit to benchmark, not permission to merge
  separately editable props indiscriminately.
- Transparency Overlap controls all fragments versus only the frontmost for
  Blended. Its RNA property is `use_transparency_overlap`; it is not a geometric
  intersection solver or a general opaque-surface culling fix.
- Backface culling has separate camera/shadow/light-probe-volume flags. It hides
  faces; it does not fix outward normals, close meshes or construct interiors.
- Material Pass Index supports masks; Volume Objects do not support it per
  source. No compositor mask/pass test was run.
- Displacement Only falls back to Displacement and Bump in EEVEE per source.
  True displacement is evaluated with samples; Max Distance bounds visibility
  updates and too small a value can cause missing camera/shadow contributions.
  Flat-shaded displacement can split adjacent faces; the source suggests custom
  vertex-normal attributes. Those are documentation limits, not tested here.
- Transparent shadows affect Transparent BSDF shadow accuracy/cost. Actual
  shared Material property is `use_transparent_shadow`, not an invented flag on
  the node. Its enabled default was recorded.
- Volume Intersection FAST treats each face as interface; ACCURATE uses facing
  changes and has more memory overhead, bounded by ray depth. Actual enum is
  FAST/ACCURATE. No general nested-volume or EEVEE memory test was performed.
- The Alpha Clip graph uses Greater Than to quantize alpha to 0/1 when clean
  cutout edges are needed; it is not equivalent to physical refraction. Read the
  actual threshold/connection, not an old blend-method preset from another API.

## Cycles material settings

Source: `render/cycles/material_settings.html`.

- Displacement Only moves vertices, Bump Only changes shading normals without
  accurate displaced silhouettes/self-shadowing, Both combines coarse shape and
  fine normal detail. True/adaptive displacement remains in the later batch.
- `material.cycles.emission_sampling` is NONE/AUTO/FRONT/BACK/FRONT_BACK; it only
  affects emissive components. Old advice to toggle a universal material MIS
  checkbox must be interpreted using this actual current interface.
- Transparent Shadows is `material.use_transparent_shadow`; Bump Map Correction
  is `material.cycles.use_bump_map_correction`, targeting terminator artifacts.
- Volume sampling modes DISTANCE/EQUIANGULAR/MULTIPLE_IMPORTANCE suit different
  density/source-distance conditions. Linear/Cubic interpolation and biased
  Volume Step Rate concern grid/procedural sampling, not glass IOR. Read the
  biased-render precondition before applying `volume_step_rate` as a remedy.
  These enums were inspected; their efficiency was not benchmarked here.

## Cycles light paths and noise tradeoffs

Sources: `render/cycles/render_settings/light_paths.html`,
`render/cycles/optimizations/reducing_noise.html` (whole text/all raster examples).

- Camera, reflection, transmission and shadow rays have different roles;
  reflected/transmitted rays may be diffuse, glossy or singular. Transparent
  BSDF retains the prior ray type/direction and uses a separate transparency
  limit; it is not simply another refractive transmission bounce.
- `max_bounces`, `diffuse_bounces`, `glossy_bounces`, `transmission_bounces`,
  `transparent_max_bounces`, `volume_bounces` are actual Cycles scene properties.
  Probabilistic termination above a minimum may preserve the converged answer
  with different noise; hard maximum truncation deliberately omits paths.
- Matched glass sphere with transmission limit 0 turns mostly black while keeping
  reflected highlights; the same material/geometry with limit 8 transmits the
  checker. Increasing transparent_max_bounces alone would target the wrong
  mechanism. No universal optimum bounce count or convergence test is claimed.
- All ten diagnostics use total 12, diffuse/glossy 4, transparency 8, volume 0;
  transmission 8 except the deliberate 0 case. Caustics both off, direct/indirect
  clamps 0, Filter Glossy 0, Cycles CPU 48 samples, denoising on, AgX. These are
  controlled settings, not recommended production settings for every glass scene.
- Caustics were disabled to bound the experiment. Source examples show this can
  remove light/darken glass shadows. The renders do not prove physical caustics,
  accurate transmitted floor illumination or a correct shadow-optimization recipe.
- Filter Glossy blurs difficult highlights after blurry paths at the cost of
  accuracy. Clamping also discards bright sample contributions; zero disables
  clamping. Indirect-only clamping can preserve direct highlights better than
  indiscriminate direct clamping, but still needs a scene-specific comparison.
- Reducing Noise explains rare bright paths with fisheye/hotspot illustrations;
  its full before/after raster examples were inspected, including bounce limits,
  caustics/filtering, falloff, emission sampling, glass shadow trick, portals,
  denoising and clamping. They are source illustrations, not our performance data.
- Smooth light falloff changes near-source intensity, not vacuum inverse-square
  physics. Removing caustics, using AO-based Fast GI, clamping and filtering all
  trade accuracy for practical convergence. Do not stack them blindly and call
  an easier-looking result physically validated.
- The glass-shadow source graph specifically uses Maximum(Is Shadow Ray,
  Is Reflection Ray) to mix toward Transparent; its prose's broad "indirect"
  description does not specify that exact condition. This deliberately changes
  appearance for selected ray types. The graph was read, not copied into tests.
- Emission sampling/MIS depends on which sources contribute important light;
  weak emissive meshes may waste sampling effort, bright ones may benefit. The
  modern material sampling enum above is the checked API; no universal timing
  improvement or old checkbox name is promised.
- Portals target finding environment light through openings; they are not free
  new emitting windows. Denoising reduces residual noise but does not restore
  paths removed by bounce limits, caustic settings or an incorrect material.
- The source's 0.8 color advice has exceptions: white Glass/Transparent is needed
  for untinted transmission. A blanket cap on every shader's white transmission
  is wrong; geometry, sampling and the material component must be considered.
- Fast GI Replace substitutes AO after a bounce limit; Add adds AO to diffuse.
  Factor/distance and separate viewport/render thresholds have distinct effects;
  no production Fast GI optimization was tested here.

## Evidence and retained uncertainty

`evidence/glass_rna_5_2_0.json`: current node/material/Cycles schemas and defaults.
`evidence/glass_probe_5_2_0.json`: geometry, explicit-thickness-link assignments.
`evidence/glass_renders_5_2_0.json`: ten final original renders and three inspected
comparison sheets, with source/PNG hashes and clean live-state evidence.
The original Scene/filepath and three objects remain unchanged. No research data
remained. No downloads, external models, paid services, Claude comparison or V2V.

Pending: SVG diagrams, EEVEE actual appearance, standalone Refraction/Glass node
renders, alpha passes/compositing, layered/nested volumes, real thin window
thickness, multiple views, exact absorption measurement, caustics, performance,
GPU/CPU differences, and true/adaptive displacement. No film reconstruction
quality improvement or automatic production material system is claimed.
