# Material fundamentals — Batch 04A close reading

Date: 2026-12-05. Runtime: Blender 5.2.0 LTS. All artifacts are in English.
Reused the already reviewed Noise/Mapping/coordinates/Bump/Math/Map Range/Color
Ramp material from 02B rather than count it as new reading or repeat its tests.
Six new articles were read completely with every supplied raster figure:
Voronoi, White Noise, Object Info, UV Map, Vector Math and Separate XYZ.
Principled text was reread and its remaining 23 raster figures inspected.
Its two SVG layer diagrams still need visual review: unsupported by the current
image viewer, and no existing SVG renderer was found in the checked runtime.
Principled therefore remains an incomplete figure review, not a completed article.

## Principled: material model before surface decoration

Source: `render/shader_nodes/shader/principled.html`; earlier notes in
`WOOD_LIGHT_READING.md` remain valid within their stated evidence scope.

- The OpenPBR base combines metallic, diffuse, subsurface and transmission
  components. Metallic 1 has tinted specular reflection without diffuse or
  transmission; Metallic 0 supports dielectric diffuse/transmissive behavior.
  An intermediate value blends models, not simply the brightness of a highlight.
- Roughness controls microfacet reflection/transmission. It is not a switch
  between metallic and nonmetallic materials. The matched gray sphere comparison
  varies Metallic 1/0 at Roughness 0.65; the rough metal still differs from the
  dielectric. Metallic 1 with Roughness 0.12 shows sharper source reflections.
  Dark regions reflect the controlled dark environment; they do not prove a
  broken metal shader. Actual film lighting and final exposure remain separate.
- IOR governs reflection/refraction. Source default 1.5 approximates glass;
  this does not establish a measured IOR for every transparent material.
- Specular IOR Level 0.5 means unmodified IOR response, 0 removes reflections,
  1 doubles normal-incidence intensity per source. It is not the old generic
  Specular slider copied without interpretation. Dielectric tint is artistic;
  real dielectric specular reflection is white, while metal tint can model edges.
- Actual socket names include `Specular IOR Level`, `Anisotropic`,
  `Anisotropic Rotation`, `Transmission Weight`, `Coat Weight`, `Sheen Weight`.
  Current schema records their types/defaults; the manual's short headings are
  not always exact socket labels. `Thin Wall` is a Boolean input socket.
- Specular anisotropy elongates highlights relative to Tangent; rotation 1 means
  a whole turn, unlike Euler radians. The manual notes a 0.25-turn adjustment
  relative to Glossy BSDF's orientation. These modes were read/illustrated,
  not tested on a brushed-metal tangent field in this batch.
- Diffuse Roughness is a separate Cycles-only Lambertian/Oren-Nayar control.
  Raising it is not equivalent to changing microfacet Roughness. The input
  schema and source figure were checked; its full rendered range was not tested.
- Subsurface Weight blends diffuse/SSS, typically 0 or 1. Radius is per RGB
  channel (socket XYZ correspond to RGB), multiplied by Scale. SSS IOR and
  anisotropy affect the volume path, not the metal specular tangent.
- Christensen-Burley approximates scattering; Random Walk and Random Walk Skin
  have different mappings/entry behavior. Random Walk needs suitable closed
  meshes; overlaps/holes can cause problems. Random Walk Legacy is documented
  for future removal. Skin-specific API/geometry and closeup validation pending.
- Thin Wall assumes zero thickness with mirrored layers; SSS Radius, Scale and
  Method become irrelevant. In EEVEE the manual requires Thickness 0 and Slab
  thickness mode. This is not a way to give a physically thick pane its interior.
- Alpha controls surface transparency; Transmission includes reflection and
  refraction into an interior. They are not interchangeable. The thin-glass and
  Alpha figures were inspected, but no transparent-material render was performed.
- Coat is another glossy layer with its own weight, roughness, IOR, tint and
  normal. Its tint models angle-dependent absorption. Coat Weight typically 0/1
  for physically based materials. The controlled rough dielectric at 0.65 gains
  sharper highlights with Coat Weight 1 and Coat Roughness 0.06; source material
  color, sphere, lighting and camera otherwise stay fixed.
- Sheen represents fine fibers/dust, with separate weight, roughness and tint;
  it does not generate actual cloth fibers or garment folds. The full source
  sweeps were inspected; a fabric recipe still needs its own geometry/render work.
- Emission sits beneath coat/sheen according to the article text. Its statement
  about Strength 1 matching the input color must be interpreted with the full
  graph/view transform: do not promise identical display RGB from an input value.
  This batch does not add an emission experiment or infer an exact brightness.
- Thin Film is Cycles-only interference, measured in nanometers, strongest
  around 100–1000 nm per source. Thickness 0 disables it. Film IOR equal to air
  (1) or to the main material removes the corresponding optical contrast.
  Source thickness/IOR sweeps inspected; no soap-bubble/oil-film render claim.
- Distribution enum: GGX and MULTI_GGX. The source describes multiple scattering
  as more energy conserving; no speed ranking or timing benchmark was run.

## Voronoi: choose the feature and dimensionality explicitly

Source: `render/shader_nodes/textures/voronoi.html` (whole article and all figures).

- An unconnected Vector defaults to Generated. Explicit coordinates are important
  for physical pattern spacing. Dimensions 1D uses W, 2D ignores Vector Z,
  3D uses XYZ, and 4D adds W. Higher dimensions cost more according to the source;
  no runtime performance scaling was measured here.
- F1 gives distance/position/arbitrary color of the nearest feature point; F2
  uses the second nearest. Smooth F1 blends the field according to Smoothness.
  Distance to Edge is distance to cell boundaries, not F1 with a different color.
- N-Sphere Radius is half the distance from the closest feature point to that
  point's closest neighboring feature point. It is not the F1 distance at the
  shading location. The example compares matching F1 Distance and Radius to
  draw tightly packed disks; both nodes must describe the same feature field.
- Actual feature enums: F1, F2, SMOOTH_F1, DISTANCE_TO_EDGE, N_SPHERE_RADIUS.
  Socket activation was probed in 2D: the edge feature exposes Distance only;
  the radius feature exposes Radius only and disables Detail/Roughness/Lacunarity.
  An existing disabled socket is not a valid feature output merely because a
  name lookup succeeds. This probe records activation, not numeric shader values.
- Detail allows fractional octaves; Roughness blends octave amplitudes and
  Lacunarity changes octave frequency. Smoothness is active only in Smooth F1;
  Exponent is relevant to Minkowski. Zero-detail comparisons avoid multioctave
  effects when isolating randomness/coordinate scale.
- Metrics: Euclidean, Manhattan, Chebychev, Minkowski. Minkowski exponent 1 is
  Manhattan, 2 Euclidean, large values approximate Chebychev. The source shows
  0.5, 1, 2 and 32 sweeps; these are not interchangeable polygon patterns.
- Normalize is not an absolute guarantee for every F2 sample: the manual warns
  of rare values outside 0–1 even when enabled. The edge diagnostic does not
  assume arbitrary feature values are normalized material roughness.
- Randomness changes feature positions: source images range from irregular
  cells at 1 toward a lattice at 0. Low randomness may expose floating-point
  artifacts akin to White Noise. A constant coordinate offset was used in our
  graph; this does not prove a universal artifact cure or remove all boundaries.
- The source's beveled-cell example computes a difference between matching
  F1/Smooth F1 fields and thresholds it. That is a shader field, not a geometric
  mesh bevel. The hammered-metal example uses Smooth F1 → Power → Bump → Glossy;
  its older graph is explanatory, not proof of current socket names or a preset.

## Matched coordinate and grout diagnostics

Sources: Voronoi plus the already reviewed Texture Coordinate/Mapping pages.

- Two separate slabs have widths 0.7 and 1.4, equal depth 0.9 and thickness 0.12.
  Their dimensions are baked into meshes, owner scale is 1. Both share a graph:
  coordinates → Vector Math Add (0.137,0.293,0.419) → 2D Voronoi edge, Scale 4,
  Detail 0, Randomness 0 → Color Ramp. Bump is disabled for this pair comparison.
- Generated normalizes each bounding box; both specimens have the same pattern
  count along width, so world spacing differs. Object uses local positions;
  the wider slab visibly contains more cells of similar physical spacing. This
  establishes the tested identity-scale case, not invariance under object scaling,
  deformation, external Empty transforms, instancing or arbitrary shader graphs.
- The regular/irregular pair uses the same 1.8 × 1.3 × 0.12 slab, Object coordinates
  and Scale 4, changing only Randomness 0 versus 1. Color thresholds 0.035/0.07
  create dark boundaries and tan interiors. Map Range clamps the same distance
  interval to 0–1 for Bump (Strength 0.45, Distance 0.02). All are diagnostic
  choices; none is a stone, tile or building standard from the manual.
- Roughness stays 0.58. These comparisons isolate a cell boundary field; they
  are not finished stone/ceramic shaders with measured surface microstructure.
- A distance threshold lives in the node's scaled coordinate field. Changing
  Scale or coordinate units changes apparent grout width. Do not copy the same
  threshold and promise a fixed millimeter joint without a unit calculation.
- This 2D XY pattern ignores Z, so the slab's vertical side shows extruded strips.
  Correct top faces do not certify every orientation. Use appropriate UVs or
  projected/3D mapping for surfaces with different intended layouts.
- The rendered grout is color plus normal shading on one eight-vertex slab.
  It does not create geometric gaps or separately editable tiles/stones. Use
  separate objects for actual tile props when required by the project's contract;
  do not call this diagnostic a completed editable tiled floor reconstruction.

## White Noise: hash-like seeds versus continuous fields

Source: `render/shader_nodes/textures/white_noise.html`.

- Output Value/Color lies in 0–1 per source; tiny changes to the seed can produce
  very different outputs. It is suitable for discrete variation, not a smooth
  replacement for all Perlin noise. Explicitly decide what remains constant.
- 1D uses W; 2D XY; 3D XYZ; 4D XYZ+W. Enabled inputs were checked for each mode.
  No new shader numeric-distribution or precision benchmark was performed.
- Floating-point precision and signed zero can make a theoretically constant
  seed component change the result. The source shows Snap → White Noise with
  the Z-axis issue, then lower dimension, offset before Snap, or Absolute before
  Snap. All images and node wiring were reviewed. Those remedies change the
  intended seed field; they are options to diagnose, not all-purpose fixes.
- Snap quantizes positions before hashing to get constant cells. Hashing the
  unquantized moving surface position would not yield one stable color per cell.
  Object Info Random is a different mechanism, exercised below.

## Object Info and explicit per-object controls

Source: `render/shader_nodes/input/object_info.html`.

- Location is world space. Color and Alpha come from object viewport-display
  color. Object Index and Material Index are pass indices; Random is a 0–1
  scalar unique per object instance according to the page. These are outputs,
  not inputs where one can assign a Random seed through this node.
- The node is for material shading; it does nothing for World or light shaders.
  Do not solve world/lighting randomness by copying this material graph there.
- The source Random → Color Ramp example and motion-blurred cubes were inspected;
  the linked historical sample blend file was not downloaded or opened.
- Our five separate linked objects share one mesh and one material. Object Info
  Color → Base Color gives them deliberately assigned `obj.color` values. A
  second rendered graph uses Random → a bounded Color Ramp → Base Color.
  Both produce visibly varied colors while retaining separate object transforms.
- Shared meshes mean geometry edits propagate. Different geometry needs a
  single-user copy. Object transforms/colors remain independent; do not realize
  everything into one mesh to obtain a few different material colors.
- Random persistence under renaming, reordering, duplication, reload or rebuild
  was not tested. If exact repeatable art direction is required, store explicit
  colors or your own stable identity-derived values instead (inference).

## UV Map, Vector Math and Separate XYZ

Sources: `render/shader_nodes/input/uv_map.html`,
`render/shader_nodes/utilities/vector/vector_math.html`,
`render/shader_nodes/utilities/vector/separate_xyz.html`.

- UV Map can name a layout; empty name follows Active Render UV. Texture
  Coordinate UV only supplies the active render layout. Multiple UV layers
  require an explicit choice, not just the first available layer in code.
- The data probe sets LayoutA render-active and UV Map node `.uv_map='LayoutB'`.
  This confirms independent API selection, not the rendered UV values. Missing
  names, From Instancer behavior and seams still require actual shader sampling.
- From Instancer is Cycles-only and inherits the coordinate page's restrictions;
  do not generalize to every Geometry Nodes instance representation.
- Vector Math has dynamic inputs and Vector/Value outputs. Multiply is
  component-wise; Scale uses a scalar. Dot/Length/Distance return scalars, while
  Add/Snap/Normalize return vectors. The six selected mode interfaces were probed.
- Duplicate Vector display labels have distinct identifiers Vector, Vector_001,
  Vector_002; serialize identifiers/indices, not name-only endpoint descriptions.
  The new graph records retain both identifiers and socket indices.
- Divide by zero returns zero; Normalize of the zero vector stays zero. These
  documented conventions can silently conceal bad denominators or direction
  data. Reflect does not require a normalized B per source. Refract uses an IOR
  ratio; it does not implement a full transparent material by itself.
- Also read: Multiply Add, Cross Product, Project, Faceforward, Absolute, Power,
  Sign, Min/Max, Round/Floor/Ceil, Fraction, Modulo, Wrap, trig operations. Snap
  rounds down to multiples of the step vector; Round's 0.5 tie goes upward.
  No claim of testing every operation or reproducing GPU edge cases is made.
- Separate XYZ splits vector components, with X/Y/Z outputs and no properties.
  It is useful for dropping a coordinate axis, not evidence that a direction
  vector is a position, or that RGB colors can be interpreted without color-space
  rules. This batch inspected its schema and figure, without a separate render.

## Evidence boundary

`evidence/material_rna_5_2_0.json`: actual node sockets/defaults and enum schemas.
`evidence/material_probe_5_2_0.json`: mode activation and representation checks.
`evidence/material_renders_5_2_0.json`: ten source-hashed CPU diagnostic renders,
four inspected comparison sheets and preserved live-scene state.
No new download, paid service, external Claude, V2V or production film benchmark.
Existing scene/file and its three objects were retained; all temporary research
data was cleaned up. Advanced layer/engine, UV and precision cases remain pending.
