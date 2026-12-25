# Motion tracking and masking

The batch covers 35 Blender 5.2 articles and 23 supplied figures.
The [source notes](feedback_68_readings.json) record the review by page.
The [figure audit](evidence/feedback_68_figures_5_2_0.json) includes the
marker and feather diagrams.

- Establish the clip's frame mapping and camera intrinsics before
  evaluating an initial camera solve. Choose two keyframes with tracks
  and real parallax in common. Use a tripod solve for pure rotation.
  Check errors by frame and track, then orient and scale with known
  geometry. A low average reprojection error alone leaves depth and
  scale to be checked.
- Choose four or more well-spaced coplanar features for a plane track and
  check overlap between neighboring frames. The plane image preview is
  separate from compositor replacement. A mask can follow a point or
  plane track and can also have independent layer shape keys.
- Stabilize from clean features, then check whether the intended pan or
  zoom needs to be restored. With partial tracks, overlap the features
  and crossfade their stabilization weights. Inspect the crop and image
  boundaries through the whole shot.

The offline manual's Clear Before and After descriptions conflict with
their labels. Treat those entries as requiring UI verification before
clearing track data. This checkpoint was documentation review.
