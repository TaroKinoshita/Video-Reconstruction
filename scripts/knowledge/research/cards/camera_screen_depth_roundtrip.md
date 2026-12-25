# Validate camera screen-space depth before reconstructing points

- Append `3D to Screen Space` and `Screen to 3D Space` from the installed Geometry Nodes Essentials library as Geometry Node Group assets when scripting this Blender 5.2 build. The displayed names are asset names.
- Use explicit spaces. In the tested perspective graph, the projection group expected world-coordinate positions and the reconstruction group returned positions in the modifier object's local space. Transform a local Position to world before projection when the owner is transformed.
- Keep `Clamp Depth` off for a geometric round trip and check clipping separately. Test normalized X/Y bounds separately from axial depth. In the fixture X could exceed 1, and depth clamping changed the reconstructed position while leaving screen coordinates intact.
- Reject behind-camera points before reconstruction using signed camera-space depth. A point behind the perspective camera returned positive asset depth and reconstructed to the front in this test.
- Verify a known point for each camera type. The bundled inverse group did not recover orthographic depth in this fixture. A tested Python alternative uses `world_to_camera_view` for signed depth and interpolates camera `view_frame` X/Y bounds at that normalized position with local Z `-depth`, then converts to world.
- Scope. Blender 5.2.0 LTS Essentials, fixed perspective and orthographic cameras, identity and translated mesh owners. This tests geometric agreement, with visibility, calibration, distortion and animated cameras left outside the probe.
- See `../FEEDBACK_29_READING.md` for measured controls and the editable file.
