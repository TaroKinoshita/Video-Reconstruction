# Batch 02B — Wood input chain and Area-light pilot

Date: 2026-12-05. Status: the representative wood/Area-light pilot is complete
at the documented diagnostic scope. Combined with 02A, this completes Batch 02's
initial mechanism-to-card workflow. It does not complete the manual research,
all material/lighting cases, or production quality validation.

## Reading and source coverage

Full text read for 13 additional articles: Noise, Wave, Texture Coordinate,
Mapping, Bump, Color Ramp, Math, Map Range, Principled BSDF, UVs & Texture Space,
Light Objects, Cycles Light Settings, and EEVEE Light Settings.

All figures of the 12 articles other than Principled were reviewed. For
Principled, the node overview and Base Color, Roughness, Metallic, IOR, Coat
Weight, and Coat Roughness illustrations were inspected. Its other illustrations
and layer-specific runtime work remain open. No unreviewed Principled figure
was marked reviewed just because its caption was extracted.

Cumulative ledger: **24 full-text articles read; 21 complete article/figure
reviews**. These are reading coverage counts, not scene-quality measurements.
`WOOD_LIGHT_READING.md` retains detailed conditions, cross-reference cautions,
engine limitations, discrepancies, and pending work. The original source page
hashes are retained in `reading_ledger.json`.

## Actual 5.2 API checks

The previously closed Blender was started again and MCP reconnected to
**Blender 5.2.0 LTS**. Temporary node and Area-light datablocks were inspected
and removed. Evidence is in `evidence/wood_light_rna_5_2_0.json`.

Findings that matter for generated Python:

- Wave's actual roughness socket is `Detail Roughness`; its documented heading
  is shorter. Sine uses enum `SIN`. RNA also offers `TRI`, absent from the page's
  profile list; only SIN was used in the material renders.
- Noise, Wave, and Color Ramp use `Factor` in this runtime. Older supplied node
  screenshots show `Fac`; Color Ramp's shader output is `Color`, not the old
  screenshot's `Image` label.
- Mapping has Point/Texture/Vector/Normal modes with different semantics. Rotation
  input metadata is Euler; code uses radians and a deliberate transform order.
- Noise `normalize` exists and was explicitly set true with `noise_type='FBM'`.
  The manual's range and integer-grid warnings need their configuration conditions.
- Math Multiply Add has three sockets all displayed as `Value`, with identifiers
  `Value`, `Value_001`, `Value_002`. Name-only graph serialization is ambiguous.
- Actual Area fields include `normalize`, `energy`, `exposure`, `shape`, `size`,
  `size_y`, `spread`, `use_temperature`, and `temperature`. Property existence is
  not a render test of every shape, temperature, or engine behavior.

## Original diagnostic scenes and images

`src/vrecon/scene/manual_wood_light.py` built separate temporary scenes through
MCP and rendered **11 final images plus one retained initial trial**. All use
Cycles CPU, four threads, 32 samples, 480 × 400 pixels, seed 0, and AgX with fixed
view exposure/gamma. No external texture, scene asset, or film image was used.

### Wood

- Flat-color baseline, procedural grain along the part, the same field rotated
  90 degrees, restrained Bump Distance, and exaggerated Bump Distance.
- One alternate/back view of the restrained-bump specimen.
- A 3D field is applied to an editable closed solid; it is not a camera-facing
  photograph. Both sides/end receive the same spatial material field.
- Broad Rings and anisotropic fBM feed a shared scalar, then color/roughness are
  remapped separately. Optional Bump perturbs the base normals.
- The first trial looked overly periodic. It remains as
  `wood_along_initial_periodic_front.png`, with its exact renderer source and hash.
  A revision changed mapping scale, distortion/detail, and broad/fine weights.
  The revised pattern appears less regular, but no species/finish accuracy is claimed.
- Direction changes were visible. Stronger bump gave more disturbed highlights;
  all wood variants retained the same evaluated 96 vertices / 98 faces. Bump
  did not create actual grooves or change the silhouette.

The flat baseline versus patterned wood changes color and roughness structure
together; it is not a per-channel ablation. The initial-to-revised comparison
changes several settings, so it does not identify a single cause of improvement.
Distance 0.002 versus 0.04 is diagnostic, not measured physical groove depth.

### Area light

- Square size 0.2 versus 1.2, with Normalize true and false, holding position,
  numeric energy 450, camera/view settings, and Spread fixed.
- A fifth image changes only the large normalized light's exposure from 0 to 1.
- Larger emitter extent visibly softened the shadow. The normalized pair had
  comparable overall brightness, not identical per-pixel illumination.
- With Normalize false, the size increase also visibly increased output. A
  matching numeric energy is not a fixed-total-power comparison in that mode.
- Light exposure +1 brightened the image without moving the intended source
  or changing its size. AgX image values are not required to double.

The documented radiant-watt interpretation applies with normalization enabled.
The test's power, distance, and size are inputs for a diagnostic, not a generic
window/room preset or a consumer bulb conversion.

## Images inspected

Generated under `runs/manual_5_2/experiments/wood_light_02/`:

- `wood_comparison.png`: five final front cases.
- `wood_bump_rear.png`: alternate view.
- `area_comparison.png`: normalization/size comparison.
- `area_exposure.png`: fixed view exposure, changed light exposure.
- The initial trial and revised along-grain image were each inspected directly;
  `wood_revision.png` also provides their side-by-side arrangement.

Image settings, parameters, descriptive graph links, geometry counts, source-code
hash, PNG hashes, and the supplemental RNA query are stored in
`evidence/wood_light_renders_5_2_0.json`. Use the source and socket identifiers/
indices for exact graph reconstruction; descriptive name-only links are not a
complete serialization format.

## Knowledge artifacts and reconciliations

- `cards/procedural_wood.md`: an explicitly approximate, tested input-chain recipe,
  with inferred LOD guidance and production limitations.
- `cards/area_light.md`: source extent, normalization, power, exposure, and repairs.
- `WOOD_LIGHT_PITFALLS.md`: 12 pitfalls, seven visual questions with repairs, and
  five proposals for reusable mechanisms. They begin the wider B/C/D deliverables.
- Existing `MANUAL_NOTES.md` now qualifies the integer-noise example, normalized
  light-power interpretation, and portal advice. Portals sample the environment;
  they are not automatically brighter emitters or a guaranteed speedup.
- `GUIDE.md` now keeps material channels independent where appropriate and
  records light normalization/output separately from shadow softness.
- All four recipe cards so far remain within approximately 30 lines each.

## Verification, preservation, and limits

- All 11 final images and the initial trial decode at the expected resolution;
  PNG and renderer hashes are recorded. The exact initial source was reconstructed
  from its documented parameter edits and its SHA-256 matched the original.
- The comparison generator ran successfully using already installed NumPy/OpenCV.
  Research JSON and source syntax were checked; live execution exercised the
  render code. No new extraction logic was introduced in this batch.
- Final MCP inspection found the original Scene, empty filepath, three objects,
  no temporary research scenes/materials, and no active render job. No existing
  project file was opened, overwritten, or saved.
- Remaining: all Principled figures/layers; accurate grain by species/cut/finish;
  deformation/instance/UV coordinate cases; final-resolution aliasing and animation
  stability; other light shapes, Spread and Kelvin effects; portal/performance
  measurements; EEVEE rendering; and V2V detail survival.
- The paused plain-Claude comparison remains paused. No sub-agent, external
  Claude session, paid service, new download, or V2V run was started.

## Next batch

Return to the highest-priority remaining mesh/modifier topics: Mirror, Array,
Boolean, subdivision/displacement interactions, Screw/Skin, and curve thickness.
Use the established page/figure ledger, original small probes, alternate views,
and evidence-level labels rather than universal recipes inferred from one scene.
