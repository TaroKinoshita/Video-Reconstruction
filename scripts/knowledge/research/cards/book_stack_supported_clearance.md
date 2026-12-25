# Keep a horizontal book stack clear and supported

- Use when stacked books intersect the upright row, or collision cleanup leaves a horizontal stack floating above the shelf.
- Keep each book as an editable object. Reuse its mesh if sizes match. Rotate the stacked books to the intended pose before measuring their transformed corner positions.
- Treat the ordered stack as one placement group. Set the lowest cover to the shelf top and each next bottom to the previous top. Check that the projected center of each upper book lies inside the supporting footprint.
- For rectangular books with a level vertical axis, project each pair's transformed box corners onto vertical and both books' horizontal axes. A positive separating-axis gap certifies clearance for those boxes. Bounds overlap is a candidate for inspection on irregular shapes.
- Translate the stack along the shelf as a group until its upright-book clearance meets the intended margin and all footprints stay inside the shelf. Keep the yaw and height of each book.
- Render the same view to check edge contact, book silhouettes and the negative space. In the 640 × 480 fixture, moving the stack 90 mm sideways removed four overlapping envelope pairs and preserved shelf contact. Lifting it 300 mm removed overlaps but visibly lost support.
- Scope. Blender 5.2.0 LTS and Cycles CPU. Static diagnostic of rectangular yawed books on a shelf. Bounds and projected centers are geometric checks, not a balance, friction or dynamics test.
- See `../FEEDBACK_44_READING.md` for render controls and the editable file.
