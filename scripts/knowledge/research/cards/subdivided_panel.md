# Rounded panel with a controlled footprint

- Status: Simple/Catmull-Clark and support-loop box comparisons checked in Blender 5.2.0.
- Start with a closed editable quad cage whose intended dimensions are explicit.
- Diagnostic size: 1.4 × 0.9 × 0.8 scene units; support loops 0.08 from edges. These are comparison dimensions, not furniture standards.
- Add `obj.modifiers.new(name,'SUBSURF')`; choose `subdivision_type='CATMULL_CLARK'` for shape smoothing.
- Set `levels` and `render_levels` separately; both were 2 in this experiment.
- Add support loops or appropriate creases when broad faces and corner placement must survive smoothing.
- Use `subdivision_type='SIMPLE'` when the purpose is sampling density without rounding.
- Unsupported Catmull-Clark shrank the test box substantially; extra levels are not a footprint-preservation strategy.
- Shading normals are a separate choice. Flat-shaded test polygons expose geometry; smooth shading cannot repair a faceted outline.
- Important LOD (inference): preserve profile/supports and inspect silhouette, broad-face flatness and nearby highlights.
- Ordinary LOD (inference): reduce subdivisions while keeping intended curvature at the actual camera distance.
- Background LOD (inference): simplify the cage; retain essential dimensions and closure.
- Failure: pillow-like panel → inspect support topology and subdivision type before raising levels.
- Check: does the panel retain its intended size and planar regions? If no, adjust the source cage/creases.
- Adaptive properties exist on Subsurf in this runtime; their rendering/performance is not validated by this card.
- Source: `modeling/modifiers/generate/subdivision_surface.html`.
- Evidence: `../evidence/surface_probe_5_2_0.json`, `../evidence/surface_renders_5_2_0.json`; `subdivision_comparison.png`.
