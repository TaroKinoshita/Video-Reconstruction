# Follow the shaped arm with an editable piping seam

- Use when arm piping looks like a ring stuck on the end or the cord floats off the upholstery.
- Lay out the intended cloth seam first. Follow two longitudinal runs around the arm's rounded nose. Blend the turns with continuous direction. Match the reference when the design actually calls for an end-cap ring.
- Query the nearest point and outward normal on the actual upholstery surface for each guide sample. Check that the selected patch is the intended side and that the guide does not jump to a different part. Keep the cord as a separate editable curve.
- Embed the centerline slightly below the surface and sweep a round profile with a radius larger than the embedding. The fixture used 1.4 mm below the arm surface and a 4.2 mm radius. Tune for the reference and the intended pixel width.
- Check both control points and intervening segments. A curve can bridge across upholstery between well-fitted points. Subdivide or change the route where the evaluated cord lifts, vanishes or crosses the fabric.
- In the 640 × 480 fixture, the cap ring covered only the nose. A 16 mm offset on the intended route floated visibly. The embedded open seam followed the arm for about 1 m and remained an editable curve after reopening.
- Scope. Blender 5.2.0 LTS and Cycles CPU. Static shaped arm, one round profile and one oblique camera. A fitted snapshot must be recalculated after changing the upholstery shape.
- See `../FEEDBACK_43_READING.md` for render controls and the editable file.
