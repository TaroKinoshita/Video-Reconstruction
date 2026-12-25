# Sheen, diffuse transmission and normal-data interpretation — Batch 04C

Date: 2026-12-05. Whole text read for seven new articles: Sheen BSDF,
Translucent BSDF, Normal Map, Tangent, Image Texture, Image Settings and Mix Shader.
All raster figures reviewed. Sheen/Translucent SVG behavior diagrams remain
visually pending with the previously recorded viewer limitation; those two
articles are not counted as complete figure reviews. No retry loop or installation
was needed to continue the remaining reading and controlled diagnostics.

Reused the already reviewed Principled, coordinates, UV Map, Bump and remapping
knowledge. Actual runtime is Blender 5.2.0 LTS. The renders demonstrate selected
Principled sheen, mixed diffuse transmission and tangent normal-map behavior,
not a completed fabric model, standalone Sheen render or Cloth simulation.

## Sheen: an additional reflection response, not cloth geometry

Sources: `render/shader_nodes/shader/sheen.html` and previously read Principled.

- Standalone Sheen is marked Cycles-only and intended to accompany another
  dielectric or metallic setup. Its Color/Roughness/Normal are separate from
  the underlying material. Do not equate any high base roughness with fiber sheen.
- Source Roughness changes how much colored light returns to the camera: higher
  gives a more dusty response, lower a darker/fuzzy appearance. Source example
  raster inspected; the behavior SVG is not visually reviewed.
- Actual distribution enum is ASHIKHMIN/MICROFIBER. The former is the historical
  pre-4.0 velvet model per source; Microfiber models multiple scattering between
  normally oriented fibers. Enum inspection does not validate both models' images.
- Controlled renders use **Principled's sheen layer**, not the standalone node:
  base color (0.12,0.025,0.045), base Roughness 0.7; Sheen Weight 0 versus 1,
  Sheen Roughness 0.3 versus 0.8, Tint (0.65,0.16,0.22). Those are illustrative
  settings, not measured velvet/cloth parameters or instructions for every fabric.
- Weight 1/Roughness 0.3 adds a more concentrated edge response; 0.8 produces
  broader colored brightening in the matched smooth sphere view. The weight-0
  baseline uses the same base and roughness setting as the high-sheen case.
- The source and runtime do not justify calling this visible response actual
  fibers. The sphere contains no threads, fuzz geometry, weave, seams or folds.
  Required macro shape and silhouette still need mesh/curve/simulation work.

## Translucent versus transparent: what light reaches the camera?

Sources: `render/shader_nodes/shader/translucent.html`, `.../mix.html`;
Transparent and Light Paths were already reviewed in 04B.

- Translucent is Lambertian **diffuse transmission**, with Color and Normal.
  It does not expose a glass IOR/refraction model or a physical fabric density
  input. Its source example raster was inspected; SVG behavior figure pending.
- Transparent lets rays pass straight through; Translucent redistributes light
  diffusely. They do not produce the same background visibility or surface mass.
- Mix Shader chooses between two BSDFs with the specified probability: Factor
  0 is first, 1 second. It is not automatically an ordered physical layer stack
  like Principled Coat. Exact current input display name is Factor, identifier
  Fac; duplicate Shader inputs have distinct identifiers and are assigned by index.
- The matched backlit specimen is a static 40 × 24 quad grid with analytic
  sinusoidal folds, width 2 and height 1.8 scene units. It is an open sheet with
  smooth shading, not a simulated curtain with thickness, pinning, collision,
  weave or stitched hem. No Cloth simulation/cache was invoked.
- Cases: opaque Principled; Mix Shader with 65% Translucent and 35% that base;
  pure white Transparent. Translucent Color (0.65,0.35,0.23) is deliberately warm.
  The mixed case changes scattering and the component color relative to opaque;
  it is not a calibrated pure-scalar brightness measurement or material fit.
- With the same back/front lights, the mixed sheet becomes brightly lit while
  keeping a diffuse surface appearance. It does not reveal the sharp checker
  like pure Transparent, which makes the sheet disappear. These distinctions
  matter when selecting a curtain/leaf/paper model rather than merely lowering
  opacity. The intended material must still be inferred from reference evidence.
- Diagnostic illumination is a rear Area at (0,0.8,2.4), 700 energy/size 1.3 and
  front Area (1,-3,3), 80/size 2, both normalized. These are comparison settings,
  not physical cloth-lighting standards or measured transmittance.
- EEVEE thickness approximations and engine limits remain as documented in 04B;
  no new EEVEE image or multiply layered/stacked cloth transmission was tested.

## Normal Map: data encoding and tangent-frame contract

Source: `render/shader_nodes/displacement/normal_map.html`.

- RGB encodes a direction in the selected space. Connect Image Texture Color
  to Normal Map Color, then Normal to the BSDF's Normal. It is not a scalar
  height plugged straight into a normal socket or an opaque purple base color.
- Tangent maps require the image sampling UV and the normal tangent UV to
  agree. Explicitly set the UV Map node's `.uv_map` and Normal Map `.uv_map` to
  the intended same layer. Having both layer names exist is insufficient.
- Tangent maps support object transforms/deformation according to the source;
  Object maps stick under object transforms while World maps do not. This batch
  does not test deformation, transformed objects, seams or mirrored UV islands.
- Runtime `space` has TANGENT/OBJECT/WORLD plus BLENDER_OBJECT/BLENDER_WORLD.
  The latter are not a reason to invent undocumented new recipes; use the
  documented choice and validate the actual map's encoding.
- Actual `convention` is OPENGL/DIRECTX. OpenGL uses positive green Y; DirectX
  negative Y. Choose the asset's convention; OpenGL is not inherently correct
  for an arbitrary externally authored map. Avoid flipping green both in pixels
  and via the node unless a deliberate double conversion is intended.
- Base ORIGINAL uses the smooth undisplaced basis when maps match displacement;
  DISPLACED adds normal detail relative to displaced geometry. Current default
  inspected is DISPLACED. All tests are undisplaced and do not validate this
  interaction; keep it pending for true/adaptive displacement work.
- The source strength sweep and mesh-reduction example were inspected. Normal
  mapping can retain fine shading on a simplified surface, but cannot restore
  omitted silhouette/cavity geometry. Source triangle counts are illustrative,
  not a prescribed reduction target for this project's props.

## Original data fixtures and controlled failure cases

- Generated an original 256 × 256 opaque 8-bit RGB PNG from the normalized field
  `(-0.65*cos(8*pi*u), -0.35*cos(6*pi*v), 1)`, encoded as `(n+1)/2`. Rows are
  written top-down with v=1 at the top. No manual sample, photograph, film frame,
  downloaded material or external normal bake was used as render input.
- Image loaded through its own owned datablock with `check_existing=False`;
  `.colorspace_settings.name='Non-Color'`. Per-image interpretation is shared
  by nodes using that datablock, so don't accidentally change an unrelated
  existing image when performing a comparison.
- Same 2 × 1.6 planar quad at Z=0.12, same material/rig: Strength 0; correct
  OpenGL/Non-Color/SurfaceUV; intentionally wrong DirectX; intentionally wrong
  sRGB; intentionally mismatched RotatedTangents versus image SurfaceUV.
- All five evaluated meshes remain four vertices/one face, with identical
  bounds. They are open surfaces; helper signed-volume values are not physical
  volume. No geometry displacement, grooves or new silhouette is created.
- Correct normal data adds spatial highlight variation. Treating the RGB as
  sRGB changes direction data and gives visibly shifted/biased shading; using
  a different UV tangent basis also changes the response. A bright render alone
  cannot determine which basis corresponds to the intended material.
- The initial periodic field is symmetric, so the two channel-convention renders
  differ less obviously by feature phase. Retained all five original results;
  added only two further renders using a second field whose Y is
  `0.3 - 0.35*cos(6*pi*v)`. Its directional bias makes the convention difference
  easier to inspect under the same rig. Both map/PNG hashes and formulas retained.
- This diagnostic refinement is not a natural material or measured fiber normal
  field. No renderer convergence/quality score or physical relief height was fitted.
- Input interpretation checks use API state; shader appearance is checked in
  renders. They do not numerically reconstruct every tangent or validate the
  entire image pipeline on all platforms/OCIO configurations.

## Tangent node versus Normal Map UV tangents

Source: `render/shader_nodes/input/tangent.html`.

- Tangent outputs a direction for anisotropic reflection. Direction can be
  RADIAL around X/Y/Z or UV_MAP from a named layout; these exact enums were
  inspected. It is not itself a normal map or an image-coordinate generator.
- Anisotropy Tangent orientation and Normal Map's tangent-frame UV contract
  are related coordinate concepts, but the node is not automatically required
  between every RGB normal texture and Principled Normal.
- Tangent schema/source figure reviewed; no brushed-material tangent render or
  radial/UV anisotropy sweep was constructed in this batch.

## Image Texture: mapping, sampling, data and alpha

Sources: `render/shader_nodes/textures/image.html`, `editors/image/image_settings.html`.

- Image Vector is projected onto a 2D image. The source says unconnected Vector
  uses the active UV map. Explicit UV selection avoids ambiguity between map
  roles; the normal tests deliberately do not depend on implicit fallback.
- Flat projects to the unit square; Box selects faces by mesh normal and Blend
  smooths transitions; Sphere centers at (0.5,0.5,0.5); Tube centers around its
  axis and is inappropriate for top/bottom faces. All four projection figures
  and the source example texture were inspected. Only explicit flat UV mapping
  was exercised here; no assertion of universal normal-map triplanar correctness.
- Extension REPEAT tiles; EXTEND repeats edge pixels; CLIP makes the exterior
  transparent black; MIRROR flips repeated tiles. Actual runtime enums checked;
  the tests use REPEAT, not an image-border alpha/extension study.
- Interpolation identifiers have case-sensitive spellings: Linear, Closest,
  Cubic, Smart. Linear is the chosen control; source suggests Cubic for bump
  quality. Smart is Cycles/OSL-only, not a universal smart filtering switch.
  Filtering/aliasing, zoom levels and seam-margins were not benchmarked.
- Color images require the appropriate source color transform. Normal/bump/
  stencil data should use Non-Color, so encoded values are not converted as
  artistic RGB. Available names depend on the active OCIO config; Non-Color and
  sRGB were successfully assigned in this runtime.
- The source states Image Texture Color's premultiplication association depends
  on Alpha output use. That connection-dependent claim was read, not verified
  through alpha-buffer sampling here; don't silently serialize only filenames.
- Image alpha modes Straight, Premultiplied, Channel Packed and None have
  different meanings. PNG commonly uses straight; EXR/render data commonly
  premultiplied. Packed channels should not cross-modulate as if alpha were a
  coverage mask. These modes were read, not alpha-render tested in this batch.
- Generated Float Buffer creates 32-bit image data versus ordinary 8-bit. More
  precision can matter for gradients/closeups, but this 8-bit diagnostic is not
  evidence for a sufficient production normal/displacement bit depth.
- Image Settings preview movie controls do not control the node's render. The
  node's Frames/Start/Offset/Cyclic and scene frame-rate behavior are distinct;
  video textures use scene FPS, not automatic native-video FPS. The driver hint
  was read as reference, not executed. No movie texture, film projection or clip
  editor workflow was used or added to the reconstruction pipeline.
- Packing embeds resources, Reload refreshes them, View as Render affects display
  interpretation. These are not fixes for a wrong normal convention or tangent UV.
- Seam Margin affects paint bleed; the page limits this setting to experimental
  Sculpt painting, with a fixed margin in Texture Paint. Source seam illustration
  inspected; no painting operation, packing or external file modification done.

## Evidence and retained uncertainty

`evidence/cloth_rna_5_2_0.json`: actual shader/image/tangent enums and sockets.
`evidence/cloth_probe_5_2_0.json`: unchanged geometry, explicit UV/convention/data settings.
`evidence/cloth_renders_5_2_0.json`: thirteen source-hashed CPU diagnostic renders,
four inspected comparison sheets, both generated fixture manifests and final state.
The original Scene/filepath and three objects remain; no research scene, material,
mesh, light, camera, world, node group or image remained after cleanup.

Pending: two new SVG behavior diagrams and previous SVGs; standalone Sheen models;
Cloth simulation/pinning/collision/cache; actual weave/seams/fibers/thickness;
EEVEE; transformed/deformed/mirrored UVs; true displacement normal bases; alpha/
filtering and cross-OCIO compatibility; all-view production material QA. No
film reconstruction quality improvement or calibrated fabric recipe is claimed.
