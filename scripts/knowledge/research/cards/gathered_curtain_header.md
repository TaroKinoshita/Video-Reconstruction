# Gather a curtain header with moving cloth pins

- Use when a hanging curtain is a flat sheet or its uniform waves fail to read as gathers from the header.
- Start with a single-layer quad grid clear of the wall and floor. Add a slight depth variation to give the cloth a direction to buckle. Pin spaced top-edge vertices at weight 1; leave the spans and skirt free.
- Put one indexed Hook per pin above Cloth. Bind each to an Empty at its starting point. Animate those controls toward each other while leaving Cloth Dynamic Mesh off so the uncompressed grid supplies the rest geometry.
- Enable object and self-collision. Put Collision on nearby mesh surfaces that the fabric could hit. Start without overlaps and run every frame from the cache start; clear the cache before retesting a changed setup.
- Fixture: 32 × 32 quads, nine pins, 24 fps. Key the starting positions at frame 1 and gather to 65% of the span by frame 44. Let it settle and compare frame 90 from a fixed camera.
- Check that the clips meet the cloth, folds are visible below the header, and the skirt clears the wall and floor. In the 640 × 480 comparison, the mid-row depth range increased from about 7.1 cm to 19.1 cm.
- Freeze an evaluated copy as a separate editable mesh once the shape is approved. Hide the simulated panel in the shot and add equal preview/render subdivision and display thickness to the frozen mesh.
- Scope. Blender 5.2.0 LTS and Cycles CPU. These are clipped gathers on one static panel. The wall had clearance in both cases; this comparison does not isolate collision settings, fabric calibration, or sewn pleats.
- See `../FEEDBACK_35_READING.md` for the two renders and editable Blender scene.
