# Match object and vertex motion blur separately

- Start with a sharp frame at the intended shutter position and record the object pose and deformation. For Cycles use `scene.render.use_motion_blur` and set `motion_blur_shutter` in frames.
- Keep camera, animation frame and Shutter Position fixed while comparing shutter lengths. Inspect motion boundaries on a frame with clear detail, using separate masks or crops where helpful.
- Verify the object's `cycles.use_motion_blur` and, for moving vertices, `cycles.use_deform_motion`. If the silhouette stays sharp despite vertex movement, compare Deformation Motion on and off at the same shutter length.
- The translating patch broadened on both sides, while the stretched patch blurred only at its moving edge. In the 640-pixel test, increasing shutter from 0.25 to 0.75 frames increased the selected translating width from 165 to 278 pixels. Disabling Deformation Motion restored the stretching patch's sharp width of 221 pixels and preserved the translating patch's blur.
- After choosing a shutter duration, compare `motion_blur_position` at Start, Center and End. At a fixed 0.75 frames, the translating trail shifted about 88 pixels either side of Center while its span stayed within 2 pixels. The shape-key edge's span also changed as the sampled pose changed size.
- Match the reference's shutter and observed motion. Record the sampled edge and threshold if using image measurements, and check a representative animation segment before delivery.
- Scope. Blender 5.2.0 LTS, Cycles CPU, fixed orthographic camera, linear keyframes, default non-rolling shutter and unchanged mesh topology. Camera motion, cache velocities, topology changes and physics were outside this test.
- See `../FEEDBACK_25_READING.md` for the four matched controls.
- See `../FEEDBACK_26_READING.md` for the shutter-position comparison.
