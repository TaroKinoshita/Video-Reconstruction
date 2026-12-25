# Keep grime in the recesses of painted furniture

**Use when** drawer grooves look too clean, separate hardware creates a dirt halo, or the paint loses its intended color.

1. Keep the recessed panel and its bordering profile in the same mesh object. Keep independent hardware separate.
2. In Cycles, use the scalar Ambient Occlusion output. Enable Only Local and keep Inside off for concave recesses.
3. Use `1 − AO`, multiplied by an adjustable strength, to mix a deposit color over the original paint. A fully open face should still show the original paint.
4. Start with a Distance tied to the groove depth and width. The test recess is about 9 cm deep and used 10.5 cm Distance. Refit to the actual profile.
5. Render a clean control and check three patches at the shot camera. Compare an open face, a recess corner, and a spot near the separate hardware.

**Check** that green paint remains on the open panel, the recess darkens, and the colored halo around separate hardware recedes. The normal light shadow stays.

**Condition** Use a separate mask for intentional grime between independent parts when the material uses Only Local.

[Matched renders and editable shader](../FEEDBACK_46_READING.md)
