# Fit editable book spine lettering to the shot

- Use when book spine lettering is unreadable, titles spill across neighboring books, or type disappears at the intended render size.
- Parent a separate Text object to the correct book. Place its local text plane at the spine and let it follow that book's transforms.
- Give short title lines explicit breaks, set centered alignment, and establish an inset usable band between the spine edges and any printed rules.
- Measure evaluated glyph bounds, not character count. Apply one uniform size multiplier bounded by usable width divided by glyph width and usable height divided by glyph height.
- Leave a small positive surface offset so the ink does not coincide with the cover. The flat fixture used a minimum measured offset of about 0.4 mm. For an actually curved spine use a separate conformation check.
- Check the projected bounds in the intended camera. In the 640 × 480 comparison, tiny labels measured about 5 px per line, oversized titles overran all six spines, and fitted labels measured about 10–14 px per line and remained inside all six.
- Scope. Blender 5.2.0 LTS and Cycles CPU. These are simple two-color printed titles on rectangular bindings. Block height divided by line count approximates projected type size; it is not glyph cap height or a universal legibility threshold.
- See `../FEEDBACK_45_READING.md` for render controls and the editable file.
