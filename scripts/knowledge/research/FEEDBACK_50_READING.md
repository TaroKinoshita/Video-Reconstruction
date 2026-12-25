# Hair curves for fibers, fringe and groomed detail

Read 32 priority Blender 5.2 articles and inspected the supplied surface
attachment figure. The review covers guide selection, root generation,
shape, attachment checks and the radius profile. These are source
readings. Applicability to a reconstruction shot remains to be tested
at its camera and scale. [Per-page notes](feedback_50_readings.json) ·
[Figure record](evidence/feedback_50_figures_5_2_0.json)

| Symptom | Source to consult | What to check in the scene |
|---|---|---|
| Fiber roots move when the cloth bends | Attach Hair Curves to Surface, Attachment Info | Surface exists, UVs are valid, root attachment is valid, and rest attachment precedes deformation |
| Fibers cross a panel break | Interpolate Hair Curves, Create Guide Index Map | Separate islands or guide groups, and check which guide each strand follows |
| Fibers look uniformly thick | Set Hair Curve Profile | Strand thickness and taper at the camera |
| Fibers look sparse in the final frame | Generate Hair Curves, Interpolate Hair Curves | Render density, root mask and viewport-only density separately |
| Fibers stretch after a shape change | Curve Segment, Restore Curve Segment Length | Capture a reference before deformation and verify the pinned part |

For short pile, first check whether the shot resolves individual fibers.
Use the existing material study as a baseline for sheen and color. For
silhouette fibers or fringe that the camera resolves, the reviewed nodes
provide controls for surface attachment, separate guide regions, strand
length and strand radius. [Velvet material study](FEEDBACK_36_READING.md)

An English lookup for `Attach Hair Curves to Surface` returned the matching
source reading first, and a direct fetch reported its source-only status.
The circular trim card remained first for its symptom query in the same
corpus. [MCP verification](evidence/feedback_50_delivery.json)
