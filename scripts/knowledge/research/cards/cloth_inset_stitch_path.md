# Keep a decorative stitch line inside a draped cloth edge

**Use when** a cloth stitch line hugs the cut edge, slides off a fold, or is meant to sit inside the hem.

1. On the flat cloth mesh, mark the intended inset loop as a Boolean **Edge** attribute. Use a single closed ring and measure the offset on the rest shape.
2. Keep the edge topology and attribute through cloth deformation. Put the stitch-generating Geometry Nodes modifier after that deformation.
3. Use the marked Edge attribute as Mesh to Curve Selection for an inset stitch line. Use Edge Neighbors → Face Count equals 1 when the trim should follow the cut border.
4. Sweep a thin Curve Circle with Curve to Mesh and join the thread mesh to the cloth. The fixture used a 1.9 mm radius for a 56 cm cloth at 640 × 480. Size the profile for your shot.
5. Inspect a strong fold and a corner. Change the deformation and check that the path follows while keeping the same topology.

**Check** that visible cloth remains between the stitch line and the silhouette. Transfer or reauthor the edge selection after topology-changing operations.

**Scope** The study uses a continuous decorative thread and a shape-key drape. Use a separate sewing workflow for joining cloth panels.

[Matched renders and editable scene](../FEEDBACK_48_READING.md)
