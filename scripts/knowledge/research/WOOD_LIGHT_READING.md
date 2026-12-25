# Procedural wood inputs and Area lights — detailed reading

Date: 2026-12-05. All 13 articles named below were read in full. All figures of
the 12 supporting articles were reviewed; Principled BSDF has only the seven
listed wood-relevant figures reviewed so far. The ledger records those distinctions.
Runtime observations are limited to Blender 5.2.0 LTS and the recorded probes.

## Coordinate source and texture space

Sources: `render/shader_nodes/input/texture_coordinate.html`,
`modeling/meshes/uv/uv_texture_spaces.html`.

- Unconnected Noise and Wave vector inputs default to Generated coordinates.
  Explicitly connect the intended coordinates instead of assuming local metres.
- Generated derives from undeformed vertex positions and sticks through animation.
  With automatic texture space, the undeformed bounding box is normalized to
  0–1. Thus the same shader on differently proportioned objects need not have
  the same physical grain spacing. Deformation behavior was not runtime-tested.
- Texture space can be specified manually by location/size. It does not support
  rotation; use Mapping for that. Auto Texture Space and a manually edited box
  must not be confused with guaranteed world-metre coordinates.
- Object can use a specified reference object, commonly an Empty. Moving that
  reference can move the field through the surface. The diagnostic uses the
  specimen's own Object coordinates, with identity object scale and dimensions
  encoded in the mesh. Reference-object animation has not been validated.
- UV uses the Active Render UV map. Another UV map needs a UV Map node or an
  explicitly chosen map. Merely having a UV layer does not establish that it is
  the render-active one; a mesh can have several maps.
- Texture Mesh requires aligned vertices or its resulting map can distort.
  Adding a UV map duplicates the current map or creates one if none exists.
- From Instancer is Cycles-only and restricted by instancing method/output;
  the page's note specifically limits UV inheritance to particle/face instancing.
  Do not assume it applies to arbitrary geometry-node instances.
- Normal is object-space direction data, distinct from a point position. Camera,
  Window, and Reflection outputs describe different spaces/directions. Window
  is screen-based and is unsuitable for a world-fixed grain pattern (inference).

## Mapping order and direction

Source: `render/shader_nodes/utilities/vector/mapping.html`.

- Inputs are dynamic; Location exists for Point/Texture, not every vector type.
  `vector_type` is `POINT`, `TEXTURE`, `VECTOR`, or `NORMAL` in inspected RNA.
- Point transforms coordinates in Scale → Rotate → Translate order. Increasing
  coordinate scale shrinks the apparent pattern; positive coordinate translation
  moves its apparent features in the opposite direction.
- Texture uses the inverse transform, with the opposite apparent scale/translation
  behavior and Translate → Rotate → Scale ordering. Do not copy a scale preset
  between Point and Texture modes without interpreting it.
- Vector is Point without translation. Normal uses an inverse-transpose transform
  and normalization, preserving the appropriate response to nonuniform scale.
  Do not transform normal directions as point positions.
- The diagnostic deliberately uses two Point Mapping nodes: an orientation
  rotation first, then anisotropic frequency scaling and offset. Rotation and
  nonuniform scaling do not commute. One node with both settings is not assumed
  equivalent to this chain. A 90-degree orientation change was visually checked.
- Rotation input metadata is Euler. The code uses `math.pi/2` for 90 degrees.

## Noise: space, fractal type, and sampling pitfalls

Source: `render/shader_nodes/textures/noise.html`.

- Noise is fractal Perlin noise. Detail counts octaves and may be fractional;
  Roughness controls the octave mixture, while Lacunarity changes octave scale.
  These are texture parameters, not Principled surface roughness.
- Offset and Gain affect particular fractal combinations; inputs are dynamic.
  The existence of a socket does not mean it is enabled in the current mode.
- 1D uses W; 2D ignores Vector Z; 3D uses Vector XYZ; 4D adds W. More dimensions
  cost more evaluation; use a fourth dimension for a reason, not by default.
- Fractal types add or multiply octaves differently: FBM, Multifractal, Hybrid,
  Ridged, and Hetero Terrain are not interchangeable. The inspected default was
  explicitly overridden to `noise_type='FBM'` in the diagnostic material.
- Normalize is an fBM control. With it, that output is 0–1; without it the stated
  possible range expands with Detail. Do not apply a blanket 0–1 assumption to
  every fractal type/settings combination. The code sets `normalize=True`.
- The manual illustrates constant 0.5 noise at integer-grid samples using
  Scale 1, Detail 0, Distortion 0, and a 1D plot / 2D object-location setup.
  Preserve those conditions when documenting the failure; this batch does not
  prove that every Noise configuration returns 0.5 at every integer position.
- Nearby lattice samples can have little variation. Changing scale, adding an
  offset, or choosing another dimension can break alignment. White Noise is
  suggested for discrete per-object randomness; offsetting Perlin noise does
  not guarantee independent random values for every object.
- Slightly tilted planes can reveal alternating contrast bands from slow changes
  along one axis. Rotating coordinates can mitigate this grid artifact.
- All Noise figures were inspected, including the integer plot, constant grid,
  three remedies, five old Musgrave-named fractal examples, and banding before/after.
  Their screenshots use older `Fac` labels; the connected 5.2 sockets use `Factor`.

## Wave: growth pattern versus a finished wood material

Source: `render/shader_nodes/textures/wave.html`.

- Bands/Rings define the field shape; the direction is the propagation axis,
  not necessarily the visually desired line direction. Rings along X describe
  cross sections in the other two dimensions. A material must be tested on
  side/end faces, not just a frontal plane.
- Wave's internal distortion uses Noise Color. Reproducing it outside the node
  requires centering noise around zero and accounting for Distortion/Scale;
  plugging uncentered noise directly into positions is not equivalent.
- Detail, Detail Scale, and texture Roughness describe that distortion noise.
  The actual Wave socket is named **Detail Roughness**, despite the shorter
  documentation heading. The code uses that verified name.
- Phase Offset advances the wave along its direction; it is not itself a random
  seed or a substitute for choosing the correct coordinate space.
- The manual lists Sine/Saw profiles. RNA additionally offers `TRI`; only `SIN`
  was used in renders. Presence in the enum is not a visual test of every profile.
- A first Rings-plus-Noise trial produced overly periodic stripes. It was kept
  as `wood_along_initial_periodic_front.png`. Changing distortion and broad/fine
  contributions reduced regularity. Neither version is a botanically measured
  model of a named species. The final field is still an illustrative approximation.

## Color Ramp, Math, and Map Range

Sources: `render/shader_nodes/color/color_ramp.html`,
`render/shader_nodes/utilities/math/math.html`,
`render/shader_nodes/utilities/math/map_range.html`.

- Color Ramp maps scalar positions to colors; alpha is a separate output. A
  ramp's transparent stops do not automatically configure a material's alpha.
  The figures are compositor examples; their node names are not shader API proof.
- The observed shader sockets are Color Ramp input `Factor`, outputs `Color`
  and `Alpha`, despite old screenshots showing `Fac`/`Image`.
- The test combines normalized fBM and Wave as `0.65 * wave + 0.35 * noise`, then
  remaps that shared scalar separately to color and roughness. This correlation
  is a craft choice, not a physical law requiring every dark mark to be a groove.
- Math inputs depend on operation. For Multiply Add the observed inputs all
  display `Value`, with identifiers `Value`, `Value_001`, `Value_002` at indices
  0, 1, 2. Name-only graph serialization is ambiguous; retain socket identifiers
  or indices. The render graph's name-only list is descriptive, not a round-trip
  serialization contract; the source code defines the actual assignments.
- Math trigonometry uses radians; division by zero returns zero, which can hide
  a bad denominator instead of raising a Python error. Clamp is explicitly 0–1.
- Map Range supports Float/Vector, with dynamic sockets and interpolation modes.
  Steps quantizes in Stepped Linear. Its Clamp targets the destination range,
  which is different from Math's 0–1 clamp. The Noise example's range assumption
  must be interpreted together with Noise type and normalization settings.
- Map Range was read and its figures inspected, but was not used in the test
  material; its full mode behavior is not validated by these renders.

## Bump and Principled layers

Sources: `render/shader_nodes/displacement/bump.html`,
`render/shader_nodes/shader/principled.html`.

- Bump computes perturbed normals from nearby height evaluations. Strength blends
  the effect; Distance multiplies height. It is not true displaced geometry or
  a measured physical groove-depth guarantee.
- Filter Width is in pixels, normally 0.1 according to the page, and only supports
  a fixed value. Wider filtering can create a bevel-like shading effect on steps;
  it does not create an editable bevel or repair a faceted outline.
- With Height unconnected, Bump is a no-op passing Normal or geometry normals.
  Invert reverses the height effect. Distinguish an unconnected node from a
  genuinely flat but connected height field.
- The same specimen geometry evaluated to 96 vertices / 98 faces with and without
  bump. The 0.002 versus 0.04 Distance comparisons alter highlights, not silhouettes.
  These are exaggerated diagnostic inputs, not production wood depth prescriptions.
- Principled is OpenPBR-based. Its base includes metallic/diffuse/subsurface/
  transmission behavior; coat and sheen are additional layers. Wood here uses
  the dielectric default Metallic 0, with no coat added, not metallic brown.
- Base Roughness, Diffuse Roughness, and Coat Roughness are distinct controls.
  A rough specular lobe does not turn a metal into a diffuse dielectric material.
- Base Normal and Coat Normal can differ. Adding a normal only to the base does
  not establish that a varnish coat has the same fine relief. The Bump example
  specifically demonstrates a rough diffuse substrate under a smooth glaze.
- Full Principled text was read, including thin wall, subsurface restrictions,
  specular/anisotropy, transmission, coat, sheen, emission, and thin film.
  Only node overview, Base Color, Roughness, Metallic, IOR, Coat Weight, and Coat
  Roughness figures have been reviewed here. Other figure/runtime work remains.
- Thin Wall assumes zero thickness, ignores several subsurface inputs, and has
  specific EEVEE thickness settings. Random Walk works best with closed meshes;
  overlapping faces/holes can cause problems. These are future material-card topics.
- Emission Strength 1 should not be treated as a guarantee of matching final
  display RGB: view transforms and other contributions still matter (inference).

## Common lights and physical power

Source: `render/lights/light_object.html`.

- Temperature is Kelvin and has an enable control (`use_temperature`) in the
  inspected API; a temperature number alone does not show it is active.
- Light `exposure` multiplies its intensity by `2**exposure`. This is separate
  from camera/view exposure, which was kept fixed in the comparisons.
- With `normalize=True`, total power stays consistent when emitter size/shape
  changes. With it off, enlarging the emitter also increases output. The same
  numeric `energy` field then does not establish equal total radiant power.
- With normalization enabled, Point/Spot/Area use radiant watts, Sun uses W/m².
  Bulb electrical watts and marketing "watt equivalent" are not those quantities.
  The manual's lamp conversion table is illustrative, not a universal lighting rig.
- Light color changes perceived brightness at equal power. Source size, direction,
  shape, color, and scene exposure must be evaluated together.
- Point size affects source extent. Spot Angle/Blend shape the cone/edge falloff,
  not the softness of object shadows. The supplied spotlight figure explicitly
  shows a soft cone boundary with a hard object shadow.
- Area shapes are Square/Disk with Size, Rectangle/Ellipse with X/Y dimensions.
  Actual properties are `shape`, `size`, `size_y`. Match an intended window or
  screen proportion; do not assume one square matches all openings.
- Sun location does not affect the result, while its direction and angular size
  do. Moving a Sun cannot fix the directional layout of a reference shot.
- In the diagnostic Square light, size 0.2 versus 1.2 produced sharper versus
  softer shadows at the same position. Normalized cases had comparable overall
  brightness, not identical per-pixel illumination. Finite-emitter geometry still
  changes incident directions and distances.
- The unnormalized pair visibly changed brightness. Light exposure +1 brightened
  the normalized large-light case without changing the intended shadow geometry;
  PNG values do not have to double after AgX.

## Cycles and EEVEE differences

Sources: `render/cycles/light_settings.html`, `render/eevee/light_settings.html`.

- Cycles Spread narrows the emission fan; the figures show changing coverage and
  penumbra. It is not interchangeable with emitter size or Spot Blend. The test
  kept Spread at pi radians; no spread sweep was performed.
- Disabling Cast Shadow ignores blockers; it is an artistic/performance change,
  not a valid general repair for a badly placed light.
- Bounce limits also depend on scene settings. Multiple Importance Sampling can
  help particular Area/glossy situations; it is not a guaranteed speedup.
- Portals sample environment light through openings. They can converge with fewer
  samples while costing more per render; they are not useful for ordinary outdoor
  rays escaping to the sky. Their historical illustrations are not a benchmark
  for the current scene or sampler. Portal performance was not tested.
- Cycles light shader nodes work in addition to the basic light settings. Only
  emission-based light shading contributes; EEVEE ignores these light node trees.
  Merely wiring a BSDF into Light Output is not a lighting solution.
- EEVEE uses virtual shadow maps and shadow-map ray tracing. Buffer exhaustion
  and leaking require different remedies. Jitter can reduce large-light leaks
  but costs work and may not show in the default viewport. Overblur is explicitly
  nonphysical; increased filter width/resolution limits can increase leaking.
- EEVEE influence multipliers other than one break PBR; custom attenuation cuts
  light off at a distance. Sun lacks the documented absolute-limit/custom-distance
  controls. None of these EEVEE behaviors were runtime-tested in this Cycles batch.

## Evidence and remaining work

`evidence/wood_light_rna_5_2_0.json` records actual sockets/enums/light settings.
`evidence/wood_light_renders_5_2_0.json` records images, geometry counts, source
hash, parameters, the initial trial, and the supplemental Math/Normalize query.
The shader uses no film images, downloaded assets, UV map, or external script.

Remaining: full Principled figure review and layer tests; species-specific grain,
knots and cut orientation; finish/coat calibration; object/deformation/instance
coordinate tests; pixel-scale aliasing and animation flicker; EEVEE matching;
portal/spread/performance tests. No blanket "realistic wood" claim follows from
this small diagnostic or its improved second trial.
