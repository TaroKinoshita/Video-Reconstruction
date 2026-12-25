# Compare view exposure and local fill at similar subject brightness

- Pick a subject sample, an important highlight and at least one nearby and distant wall region. Keep the camera and view transform fixed.
- Render the baseline once. Export the same Render Result with several View Exposure values using `Image.save_render` and the scene settings. Use a scene-linear master if the comparison must survive the Blender session.
- Compare the closest subject match to a separately rendered local-fill control with baseline view exposure. Check that the brighter subject has comparable texture and that the highlight still reads as intended.
- In this room, +1 stop at 42 W and a 105 W Area at baseline exposure brought a chair sample to about 68 and 70 respectively. The corresponding shade samples were 202 and 185. The lamp-wall to far-wall differences were about 81 and 49.
- If a shot needs extra subject light with a restrained shade and exterior, test local fill or placement. If the entire frame should lift, test View Exposure and recheck highlight headroom. Compare visually as well as numerically.
- Scope. Blender 5.2.0 LTS, AgX, Cycles CPU, a static room with an open unglazed aperture. The chair match is approximate and display-referred. The sampled RGB levels are not physical lighting values.
- See `../FEEDBACK_14_READING.md` for the exposure sweep and the reused fill control.
