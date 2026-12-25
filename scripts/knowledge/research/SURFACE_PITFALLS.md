# Surface pitfalls, visual questions and reusable mechanisms

Blender 5.2.0; 2026-12-05. Sources and evidence: `SURFACE_READING.md` and the
three surface evidence JSON files. Numerical examples are diagnostics, not presets.

| Trigger | Visible symptom / cause | Remedy and evidence |
|---|---|---|
| Catmull-Clark on an unsupported box | Shrinking, inflated corners; shape smoothing changes the cage | Add intentional support topology/creases or use Simple only for density. Box comparisons rendered. |
| Dense subdivision after Displace | Dense mesh still looks almost flat; field sampled too early | Place density before Displace. Equal 1,089-vertex outputs differ in geometry and render. |
| No Displace texture | Entire panel translates instead of staying put | Missing texture evaluates white; set texture or disable modifier. Midlevel/strength probe checked. |
| Rename a mask group through direct API | Previously fixed areas move too | Reassign `vertex_group` to the actual name; validate after rename. Tested reference stayed stale. |
| Feed shader Noise to modifier texture | API mismatch or missing intended relief | Use a Texture datablock for modifier Displace, or implement shader displacement separately. |
| Use bump to fix a polygonal outline | Relief shading changes but silhouette stays faceted | Increase real geometric detail where required; prior Bump and current geometry evidence have separate scope. |
| Connect Displacement node and leave BUMP method | No intended true silhouette displacement | Choose material displacement method and adequate geometry; schema checked, true shader render pending. |
| Smooth shading on low-step Screw | Highlights smooth while outline is polygonal | Raise actual steps/render_steps according to projected detail. 8/48 comparison checked. |
| Screw axis vertices left separate | Coincident-looking poles have boundary edges | Appropriate axis merge with zero pitch; check topology. 0 versus 96 boundary-edge result. |
| Treat Skin symmetry as Mirror | Opposite branches absent | Build the graph or use Mirror intentionally; positive-X probe stayed positive. |
| Remove Skin during a rebuild | Custom branch radii disappear | Save/recreate graph, radii and root flags; deletion lifetime tested. |
| Assume native Fill Caps implies manifold mesh | Looks closed; conversion still has boundary edges | Inspect evaluated connectivity; weld only intended coincident boundaries when required. Straight probe checked. |
| Increase curve path resolution for square tube | Cross section remains angular | Adjust bevel/profile resolution separately; low/high native renders checked. |
| Guess Curve to Tube native node identifier | Node creation fails | Append the official asset group and use typed inputs; actual native-name attempt failed. |

## Render-based questions: every no has a repair

1. Does a rounded panel retain the intended footprint and broad planar faces?
   If no, inspect support topology/creases and choose the subdivision method.
2. Is geometric relief visible where the silhouette or cast shadow requires it?
   If no, distinguish Bump from displacement and put sufficient sampling first.
3. Are protected areas stationary while the intended region is displaced?
   If no, validate the group name/weights and texture coordinates before strength.
4. Is the lathed silhouette round enough from the required camera?
   If no, increase Screw's actual render steps; smooth shading cannot fix outline.
5. Does the vessel have a plausible lip, inner wall and base from an elevated view?
   If no, add those features to its editable radial profile; a single outer skin
   is insufficient. The current view shows the lip but is not a full interior QA.
6. Are branch tips/junctions shaped as intended rather than a swollen cage?
   If no, adjust graph/radii/root and topology; subdivision alone is insufficient.
7. Is the cable's outline smooth both along its path and around its section?
   If no, identify which resolution axis is limiting before increasing both.
8. Are intended cable ends visibly closed in a suitable end view?
   If no, enable the appropriate caps and inspect their orientation/profile.
   Connectivity is a separate mesh check; a render cannot prove welded vertices.

## Proposed mechanisms — not production implementation

- A feature budget separates path samples, section samples, silhouette smoothing
  and microrelief. Choose each from projected importance; do not use one global
  subdivision slider. Inference; no calibrated pixel-error policy implemented.
- A stack validator detects Displace before insufficient geometry and reports the
  missing-name mask case. Sample values and group existence are stronger evidence
  than simply counting the final mesh's vertices. Proposal only.
- A component builder stores Skin graph/radii/root metadata outside the transient
  modifier layer so destructive rebuilding can reconstruct it. Proposal only.
- A lathe builder checks source profile, axis, pitch and actual wall closure;
  positive manifold checks are scoped to the evaluated specimen. Proposal only.
- Curve QC distinguishes visual caps from topological caps, then offers a local
  conversion/weld step only for downstream operations that require it. Proposal.
- An official-asset adapter resolves typed names/menus and records the installed
  library version/hash. Current probe helper demonstrates assignment, but a
  production adapter, migrations and full compatibility tests remain unbuilt.
