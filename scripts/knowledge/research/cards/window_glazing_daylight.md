# Check window glazing and the floor sun patch together

- Start with a visible exterior and a verified sun patch through the open frame.
- Fit separate closed pane slabs with measured thickness and consistent normals. In the fixture, four panes were 6 mm thick with Glass BSDF IOR 1.45.
- Render the open frame and the clear panes at the same camera, exposure, light angles and samples. Compare pane reflection, facade legibility and floor illumination.
- At roughness 0 the exterior stayed recognizable and a broad reflection appeared. At roughness 0.22, facade details blurred.
- With pane shadows active, the clean floor patch disappeared in both materials. More transmission bounces alone are not indicated by this result. The fixture already used 12.
- For a physical lighting goal, inspect `obj.cycles.is_caustics_caster`, receiver `obj.cycles.is_caustics_receiver`, and `light.cycles.is_caustics_light` as applicable. Test the combination in a matched render.
- With these roles on in the flat-slab control, the Sun patch did not return. The sampled floor region became darker.
- For an explicitly artistic override, setting pane `visible_shadow=False` restored and brightened the patch in this scene. Review shadow shape and unwanted extra light.
- If a bright reflection hides the exterior, move or reshape the offending light and match the camera view before changing glass roughness.
- Important LOD. Check refraction, reflections and shadows from each planned shot. Ordinary LOD. Use an editable pane and verify one representative view. Background LOD. Keep the visible frame and exterior depth and choose pane treatment by visibility.
- Scope. Blender 5.2.0 LTS, Cycles CPU, 16 samples. Optical calibration, EEVEE and other caustic fixtures remain untested.
- See `../FEEDBACK_06_READING.md` for render evidence and measured regions.
