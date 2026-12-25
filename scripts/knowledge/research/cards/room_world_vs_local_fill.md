# Choose between brighter World light and local room fill

- Lock camera, view transform, exposure, Sun and practical lamp. Save a baseline with the actual aperture, curtains and exterior geometry in place.
- Choose three reference regions: the visible exterior, an underlit interior prop and the wall near the practical. Add a distant wall and floor edge if those contrasts matter.
- Raise World Background Strength alone to test the exterior and whatever environment light reaches the room. Keep World color and mapping fixed during this test.
- Reset the World, then raise the interior Area light's power alone. In this room the Area was inside, near the camera, with fixed size, color and aim.
- If a dark prop needs more detail, compare that prop and the lamp wall against the distant wall. Reduce the fill or adjust its placement if it washes out the practical's visible pool.
- Here World Strength 0.30 to 1.50 lifted the facade sample from about 61 to 119, with the chair near 44. Increasing Area power from 42 W to 105 W instead lifted the chair to about 70 and cut the lamp-wall to far-wall difference from about 80 to 49. The Area also lifted the facade sample by about 10.
- Scope. Blender 5.2.0 LTS, Cycles CPU, fixed AgX, this enclosed room with an open, unglazed aperture. Fill power and World strength were not matched for illuminance. Transfer depends on the aperture, exterior occlusion, bounces and surface materials.
- See `../FEEDBACK_13_READING.md` for matched renders and the sample boxes.
