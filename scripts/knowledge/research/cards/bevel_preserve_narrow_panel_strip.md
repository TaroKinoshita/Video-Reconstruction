# Preserve a narrow strip beside a weighted bevel

- Measure the narrowest strip adjacent to the edge that needs softening. Record the requested width mode and the actual local extent of the bevel.
- In a modifier workflow, isolate the intended edge by weight and inspect the evaluated mesh before applying the modifier. Measure neighboring face area as well as silhouette and effective setback.
- In this 1 m long panel, Offset 20 mm over a 6 mm strip gave 6 mm of actual setback and a zero-area strip face in both Clamp Overlap states. The unobstructed profile reached the full 20 mm.
- Keep a margin beside the bevel. Width 4 mm left 2 mm of the original 6 mm strip. Widening the strip to 40 mm let the 20 mm bevel reach its full width with a 20 mm strip remaining.
- If a molding or reveal is intentional, limit the bevel to a width it can accommodate or revise the support-loop placement. Check the evaluated strip after either change, then inspect the intended camera view.
- At one fixed Cycles close-up with contrasting inlay, the collapsed strip had no separate dark band. The 2 mm surviving inlay was visible, and the 20 mm surviving inlay read as a wide band. The bevel highlight remained visible even when the inlay was gone.
- Scope. Blender 5.2.0 LTS, one edge with full bevel weight, Offset mode, three segments, planar panel cross-section. Visual evidence is limited to the tested Cycles CPU close-up and materials. Check final framing and lighting separately.
- See `../FEEDBACK_20_READING.md` for the five cases and saved editable modifiers.
- See `../FEEDBACK_21_READING.md` for the aligned close-up comparison.
