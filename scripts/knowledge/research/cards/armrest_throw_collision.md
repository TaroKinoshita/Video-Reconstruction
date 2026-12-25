# Drape an editable throw over a rounded chair arm

- Use when a throw looks like a flat sheet above a chair arm, slides off and hangs on one side only, or clips through the furniture.
- **Required for this setup.** Start with a single-layer quad grid clear of the furniture. Pin an inboard or crest support strip with full weight in Cloth Shape > Pin Group (`settings.vertex_group_mass`). The pin prevents sliding during simulation. The frozen throw can rest freely in the shot once the simulation source is hidden.
- Add Collision to the rounded arm after the modifier that rounds it. Verify the evaluated arm shape and clearance from the starting cloth before simulating. Use self-collision when folds can meet.
- Evaluate each frame from the cache start. If you change placement or collision geometry, reset the cache and repeat. In this fixture an initially intersecting grid was pushed up and across the arm.
- For uniform mesh changes, derive vertex mass from areal mass × rest area / simulated vertex count. Record rest edge length and calibrate bending and tension against a disposable solve. The [cloth calibration](../../../../docs/CLOTH_MESH_CALIBRATION.md) includes the throw baseline and a tablecloth density sweep.
- Failure: too stiff floats or looks board-like. Too soft forms small, crumpled wrinkles or stretches. Correct initial overlap, pin placement and collision margins before changing stiffness.
- **Required before freezing and after reopening.** Run the [throw check](../../../../docs/F50_THROW_APPLICATION_CHECK.md) on the evaluated pose with the arm and all nearby furniture. Fix any reported failures, review unverified parts and inspect an alternate view for visible asymmetry or crossings.
- Freeze the approved evaluated pose to a separate mesh. Keep the simulation source, hide it in the final shot and add matching viewport/render subdivision and thickness to the snapshot after freezing.
- Example fixture at 640 × 480: 28 × 28 quads over a rounded arm, frame 72 at 24 fps. Collision removed 239 intrusions into a measured central volume and the pin row stayed fixed. The frozen mesh reopened with identical base vertices.
- Scope. Blender 5.2.0 LTS and Cycles CPU. Static diagnostic fixture, one arm and one fabric setup. The central-volume count is a bounded check. Inspect collisions at edges and seams in your shot.
- See `../FEEDBACK_33_READING.md` for render evidence and fixture details.
