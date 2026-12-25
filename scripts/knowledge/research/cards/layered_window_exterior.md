# Editable window exterior with two facade depths

- Start with a real aperture and frame. Place simple facade geometry at different depths outside the room.
- Give each facade a parent and retain separately editable wall, sill, jamb and pane objects. For repeated distant assemblies, choose mesh sharing deliberately.
- Draw windows with dark pane panels and thin projecting trim. Check the trim joints. Overlapping coplanar faces produced black marks in the first version.
- In the fixture, the aperture front is at Y = 1.64 m and the facade fronts are at Y = 4.8 and 8.8 m. Adjust distances to the target camera and site.
- Translate the camera sideways while holding its rotation. The three projected sample points moved about 38, 24 and 17 pixels, ordered from aperture to far facade.
- Inspect the two views through the aperture. The facade overlap should change gently and preserve useful exterior information.
- Before fixing the exterior position, cast sample rays from just outside the aperture toward the Sun. Sample enough points for the aperture size and relevant Sun angles.
- In the fixture, 16 center-direction rays were clear. Confirm the floor patch in a matched render before relying on sampled rays.
- If an exterior wall blocks the patch, adjust the building's height or lateral offset based on the actual incoming ray path.
- Important LOD. Add material variation, facade edges and reflected detail as visible. Ordinary LOD. Use simplified window trim. Background LOD. Keep major silhouettes and broad window spacing.
- Scope. Blender 5.2.0 LTS and Cycles CPU. The exterior panels approximate dark glazing. Interior window glass, reflections and atmospheric depth remain untested.
- See `../FEEDBACK_05_READING.md` for render comparisons and measurements.
