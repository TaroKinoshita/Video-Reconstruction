# Keep per-book cover colors and scuff only the corners

- Use when book covers come out white despite a palette, or one wear shader washes out an entire shelf.
- Keep each book as a separate Object. Link matching meshes where useful, with cover and page faces in different material slots.
- Set each book's scene-linear Object Color deliberately. In the shared cover shader, wire Object Info Color into the intact-color input of a Mix Color node. Wire that result into Principled Base Color. Check the actual links and the material assigned to the spine.
- Start with wear factor zero. Render two strongly different books under fixed lighting to confirm the object colors reach the actual cover, then bring in wear.
- For rectangular spines facing local −Y, split Generated coordinates into X and Z. On each axis convert distance from the center to an edge weight (0 at center, 1 at the limit). Multiply the weights and remap the high end. Break it up with noise and scale the result by a separate wear amount.
- Blend the dye with beige exposed fiber only through that mask. In the fixture, burgundy and indigo were scene-linear RGB (0.20, 0.026, 0.022) and (0.026, 0.052, 0.18); exposed fiber was (0.39, 0.221, 0.11). Keep page and gilt shaders separate.
- Compare a spine-center patch and a near-corner patch in the same camera. The center should match the intact dye and the corners should show a limited change. Recheck local axes and proportions on curved or rotated covers.
- Scope. Blender 5.2.0 LTS, Cycles CPU at 640 × 480. Subtle color scuff on six rectangular bindings using three linked meshes. No textile weave, shape damage, typography assessment or Geometry Nodes instance-color claim.
- See `../FEEDBACK_37_READING.md` for render controls and the editable shelf.
