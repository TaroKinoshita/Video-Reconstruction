# Material pitfalls, visual questions and mechanism proposals

Blender 5.2.0, Batch 04A. Sources/API/render scope: `MATERIAL_READING.md`.

| Trigger | Symptom / cause | Repair |
|---|---|---|
| Same Generated material on different-width meshes | Wide prop has larger-looking cells; normalized bounding boxes | Choose Object/UV/reference coordinates and define scale deliberately. Identity-scale slab comparison checked. |
| 2D XY pattern on vertical faces | Side turns into stripes because Z is ignored | Choose intended surface projection/UVs or suitable 3D mapping; inspect every visible orientation. |
| F1 used as a grout-distance field | Radial gradients instead of border masks | Use Distance to Edge and remap its units. F1 measures distance to a feature point. |
| Feature switched after links built | Existing socket is disabled or unsuitable | Check feature-specific enabled outputs. Radius mode does not provide active Distance. |
| Grout threshold copied across scales | Joint width changes | Convert intended width into the scaled coordinate domain; recheck after scale/mapping changes. |
| Bump grout treated as physical tile separation | Outline remains one slab, no geometric gaps | Build required separate tiles/gaps as geometry; this material-only diagnostic does not satisfy that representation. |
| Roughness raised to make a gray dielectric look metallic | Material remains diffuse dielectric | Choose the actual Metallic model, then tune roughness and provide appropriate reflected surroundings. |
| Base roughness used to control varnish | Coat highlight remains sharp or wrong | Adjust Coat Roughness/Weight separately; consider independent Coat Normal. Matched coat comparison checked. |
| Random hashed from continuously varying positions | No stable per-cell/per-object variation | Quantize appropriate seed values or use explicit object controls; diagnose precision/signed zero before increasing samples. |
| Object Info copied into World/light shader | Intended variation absent | Use an appropriate input for that graph; Object Info is material-only per manual. |
| Random output assumed persistent after arbitrary rebuild | Art direction may change | Save explicit `obj.color` or stable authored values when exact repeatability is needed. Persistence not tested. |
| First UV layer assumed to be render-active | Texture uses another layout | Set render-active map or name it with UV Map; inspect actual UV sampling separately. |
| Socket display name used as unique graph key | Multiple Vector/Value inputs are confused | Record identifiers and/or indices plus node identity. Current graph evidence does both. |
| Thin Wall/Alpha used as a thick glass recipe | Missing intended interior/refraction behavior | Distinguish surface transparency, thin sheet transmission and thick material; dedicated glass renders pending. |

## Questions answered from the render

1. Is material pattern size consistent across props where physical spacing should
   match? If no, inspect coordinate source, owner scale and mapping frequency.
2. Do all visible face orientations have the intended pattern direction?
   If no, fix projection/UV orientation; a correct top face does not validate sides.
3. Are cell borders where intended, with plausible apparent width at this view?
   If no, check the Voronoi feature and scaled-distance remapping before Bump.
4. Does the metal show the intended reflection structure rather than a painted
   diffuse surface? If no, check Metallic and reflected environment, then roughness.
5. Are rough-base and smooth-coat highlights behaving independently as intended?
   If no, adjust the correct layer's roughness/normal and keep a matched comparison.
6. Are repeated objects varied within an intentional palette rather than arbitrary
   rainbow noise? If no, remap Random or assign explicit per-object colors.
7. Does relief change the outline where the reference requires real grooves/gaps?
   If no, create geometry; material Bump cannot satisfy that outline requirement.
8. Does the pattern remain appropriate from an additional view?
   If no, revisit coordinates/geometry. Current front diagnostics do not establish
   all-view or animated consistency; that still needs a separate production check.

## Proposed mechanisms — not completed production features

- Material builders should declare coordinate domain, intended unit scale,
  orientation and whether relief must change geometry. Reject a preset that
  silently relies on normalized Generated coordinates for real-size joints.
- A graph validator should check feature/mode socket activation as well as
  existence, preserving endpoint identifiers/indices for duplicate names.
- Shared-material variation should expose an explicit stable per-object color
  channel, optionally populated from stored asset identity. The diagnostic
  implements assignment; no stable identity/rebuild policy is implemented yet.
- Material QC should pair one scalar change with fixed geometry, lights, camera
  and exposure. Ten diagnostic cases demonstrate this method, not an automatic
  material optimizer, a calibrated similarity score or a film-quality benchmark.
- A representation check should distinguish a cell-patterned surface from a set
  of editable tile props. Material economy cannot silently override the project's
  separate-object or closed-scene requirements.
