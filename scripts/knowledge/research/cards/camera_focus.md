# Explicit camera focus and diagnostic depth of field

- Status: matched 70 mm camera with/without focus-object DOF rendered in Blender 5.2.0 Cycles.
- Preserve the reference-matched pose/projection before fitting blur; DOF is not a geometry or composition repair.
- Enable `camera.dof.use_dof`; choose `focus_object` or `focus_distance` deliberately.
- Focus Object overrides the manual distance control; an old numeric focus_distance may remain stored but inactive.
- Diagnostic lens 70 mm, focus Empty (0,-2,1.3), camera (0,-6,1.3), aperture_fstop 0.7; exaggerated controls, not a recommended lens setup.
- The near orange prop remains relatively sharp while the more distant blue posts soften; geometry and lighting are unchanged.
- Lower F-stop increases blur per source; do not infer shutter/ISO, motion blur or physical exposure fitting from this test.
- `aperture_blades` >=3 changes polygonal bokeh, `aperture_rotation` rotates it, `aperture_ratio` changes anisotropic shape.
- Those bokeh controls were read/schema-checked but not rendered as a parameter sweep.
- Detail policy (inference): validate important features at intended focus; ordinary/background blur does not excuse missing editable surroundings.
- Failure: wrong depth sharp → inspect active focus mechanism/target before increasing or decreasing F-stop.
- Failure: apparently good scene only with heavy blur → check geometry/projection without hiding it behind DOF.
- Check: is the intended focal subject sharp? If no, repair target/distance and camera relation.
- Check: is the blur appropriate at other depths? If no, revisit aperture and geometry-depth assumptions under the same projection.
- Source: `render/cameras.html` (Depth of Field, Aperture); source bokeh raster inspected, camera SVGs still pending.
- Evidence: `../evidence/camera_color_rna_5_2_0.json`, `../evidence/camera_color_renders_5_2_0.json`; projection_focus_comparison.png.
- Limits: production focus fitting, cinematic bokeh/motion blur, convergence and actual lens calibration remain pending.
