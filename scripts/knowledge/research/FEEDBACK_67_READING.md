# Files, data ownership, interchange and media

The batch reviews 25 Blender 5.2 articles and 12 supplied figures and
completes the Assets, Files, and Data System chapter. The
[page findings](feedback_67_readings.json) and
[figure audit](evidence/feedback_67_figures_5_2_0.json) record the review.

- Establish the data owner and library before duplicating or removing
  shared content. Verify that unassigned data survives the intended save
  operation and inspect relocated external references after moving files.
- Choose interchangeable data according to what must survive. Alembic
  records evaluated geometry and transforms. BVH handles skeleton
  motion, and the newer FBX importer records takes as Actions with
  object-specific slots. USD transfers scene entities subject to its
  documented material, camera, rigging and instancing limits.
- Match axis convention, units, FPS and frame range and inspect samples
  in the destination. For a rendered delivery, distinguish linear master
  frames, display-transformed intermediate images and the final codec
  and container.

This checkpoint records the supplied manual. No import or export
round-trip was run.
