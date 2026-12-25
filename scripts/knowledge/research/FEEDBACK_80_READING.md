# Blender 5.2 manual close reading, batch 80

Reviewed on 2026-12-14 JST. The remaining 26 Modeling articles and 36 distinct supplied figures complete the 774-article Modeling chapter. See the [article findings](feedback_80_readings.json) and [figure manifest](evidence/feedback_80_figures_5_2_0.json).

## Metaball surfaces

- Name separate metaball objects with the same prefix before the first period to combine their fields. The unsuffixed base controls polygonization and shared properties. The supplied scale comparison shows denser tessellation on siblings while their size stays fixed.
- Set family Threshold separately from element Stiffness and Radius. Negative influence cuts into the evaluated surface and hiding an element removes its contribution from the field. The positive and negative figures illustrate both effects.

## NURBS surface editing

- Extend a surface from a complete boundary row or column. To bridge two surfaces, bring them into one Surface object and select equal-count borders. Use Delete Vertices when the gap should be bridged and Delete Segments when it should remain open.
- Change U and V independently for order, cyclic closure and resolution. A nonzero Render U/V overrides preview tessellation. The figures compare border interpolation, order and generated grid density.
- W changes geometric interpolation. Weight changes the soft-body goal. The Select Similar page lists Radius, while Transform Panel calls Radius inapplicable to Surface objects. Keep that discrepancy for runtime verification.

## Lettering and layout

- Use Delaunay when glyph outlines intersect. Choose Even-Odd or Non-Zero by the intended overlapping fill and counters. Check that the actual bold and italic fonts are loaded in their slots before matching lettering to a shot.
- Keep per-character material indices available for text edits. Use text boxes for Justify or Flush, and check Object Mode for truncation. The supplied figures illustrate colored characters, shear, curved placement and text flowing between columns.

Evidence comes from the manual and its supplied examples.
