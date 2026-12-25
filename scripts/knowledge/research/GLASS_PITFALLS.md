# Glass and transparency pitfalls, questions and mechanisms

Blender 5.2.0, Batch 04B. Detailed source/API/evidence scope: `GLASS_READING.md`.

| Trigger | Visible symptom / cause | Repair |
|---|---|---|
| Transparent used as a clear-glass replacement | Background passes straight through, no intended refraction/reflection | Choose the intended thick or thin transmission model; keep Transparent for straight-through transparency. |
| Gray Transparent used to represent volume tint | Dark silhouette without path-dependent refracting interior | For bounded colored glass, use suitable surface transmission plus Volume Absorption; fix geometry first. |
| Thick dielectric on an unpaired plane | Background shifts as if one interface never exits | Choose Thin Wall deliberately or construct a closed pane with real entry/exit interfaces. |
| Thin Wall applied indiscriminately to solid props | Wrong interior distortion despite unchanged mesh | Use a zero-thickness model only where appropriate; it does not create geometric thickness. |
| Transmission bounce budget too small | Glass goes black except reflected highlights | Check actual transmission/total path budgets; increasing transparent bounces alone is the wrong control. |
| No caustics mistaken for physically correct glass shadows | Missing transmitted illumination | Inspect the chosen accuracy tradeoff; do not fix missing paths solely with material brightness. |
| Every shader color capped at 0.8 | Untinted transmission becomes gray/attenuated | Apply color advice to the intended component; pure-white Transparent/Glass has a specific documented role. |
| Unlinked EEVEE Thickness socket reads 0 | Code assumes thin-sheet approximation is disabled | Source says unlinked uses fallback; explicitly connect zero when that is intended. API link checked, EEVEE appearance pending. |
| Whole compound object's bounds used as leaf thickness | Nearby geometry/refraction/shadows disappear inside approximate thickness | Set per-part thickness/appropriate attributes and model; runtime EEVEE test still required. |
| Blended transparent meshes overlap | Sorting changes with object origin/order | Understand per-object sorting and render-method limits; don't expect per-triangle sorting. Documentation only here. |
| Volume mesh has holes/inverted boundaries | Incorrect inside/outside, unexpected tint or missing volume | Close the mesh and orient normals outward; adding samples is not a geometry repair. |
| Refraction BSDF alone treated as complete glass | Missing reflection or dark grazing edges | Use a complete model or an appropriate Fresnel-based combination; standalone render still pending. |
| Filter Glossy/clamping used without a comparison | Lost bright detail or softened reflections | Measure the accuracy/noise tradeoff; zero clamp means disabled, not maximum suppression. |

## Render questions with a repair for each no

1. Does the background bend or stay straight in the way the intended material
   requires? If no, distinguish straight-through transparency from refraction,
   then check the thick/thin model and interface geometry.
2. Are pane edges and thickness visible where required by the reference?
   If no, model the edge/entry-exit solid; a shader toggle cannot create it.
3. Can the intended background be seen through the glass rather than an unexplained
   black mass? If no, inspect transmission bounces, normals/interiors and material
   settings before raising exposure. A legitimately dark background is possible.
4. Is blur consistent with the intended glass finish? If no, inspect transmission
   roughness with fixed geometry and lighting; blur cannot fix missing interfaces.
5. Does colored glass show an appropriate bounded interior rather than just a
   flat dark overlay? If no, distinguish surface tint from volume absorption and
   verify actual bounds/density. This diagnostic is not an absorption calibration.
6. Are transmitted shadows/illumination adequate for the intended scene?
   If no, inspect caustics/path choices; current caustics-off tests do not certify
   physical transmitted shadows. Do not silently adopt a shadow-ray shortcut.
7. Does the pane still look correct from the required additional view?
   If no, repair its geometry/model/mapping. Current single-camera comparisons
   do not establish all-view correctness or nested-volume behavior.

## Proposed mechanisms — not production implementation

- Require a material builder to declare whether it represents straight-through
  transparency, a zero-thickness transmissive sheet, or a bounded dielectric.
  Check geometry prerequisites before assigning a generic glass material.
- A path-budget diagnostic should identify black transmission separately from
  alpha/transparent-layer limits. The controlled zero/eight test demonstrates
  the mechanism, not a universal optimum bounce count or automatic estimator.
- Record accuracy-altering settings (caustics, filter, clamp, GI approximations,
  shadow-ray substitutions) alongside render output. Never compare two material
  scores as equivalent when their path models differ silently.
- For EEVEE, an engine adapter should distinguish an unlinked Thickness fallback
  from an explicitly connected value and validate the shape approximation.
  Assignment is demonstrated; engine rendering/compatibility tests remain pending.
- A geometry validator can reject open/inward volume boundaries while retaining
  separate editable props. Manifold checks do not prove absence of all
  self-intersections, nested-medium problems or correct artistic appearance.
