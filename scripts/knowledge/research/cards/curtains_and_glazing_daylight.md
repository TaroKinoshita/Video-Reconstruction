# Diagnose floor sunlight through glazing and curtains

- Start with a visible path through the frame, an open-curtain baseline and the target camera. Keep Sun settings, exposure and preview settings fixed.
- Fit the clear panes as separate closed meshes. Compare the open aperture with the clear panes and normal shadow visibility. Check facade legibility, reflected lights and the intended floor patch separately.
- If a shot allows a deliberate artistic override, compare `pane.visible_shadow=False` on pane objects alone. Check whether it overshoots the unglazed patch and whether unwanted reflections still obscure the facade.
- Keep the chosen pane setting fixed when testing drawn curtains. Restore a clear path through the panels if the reference requires a broad direct patch. A bright diffuse fold pattern or narrow leak near the seam can coexist with a weak broad patch.
- In this room the floor sample was about 85 for the open aperture, 50 with clear panes, 105 with the pane override and open curtains, and 40 after drawing the curtains with the override still active.
- Use the normal pane shadow state as the baseline for physical lighting. Save the chosen shadow state explicitly and inspect the camera reflection before final output.
- Scope. Blender 5.2.0 LTS, Cycles CPU, 8-sample denoised preview, four 6 mm clear slabs at IOR 1.45 and static single-surface curtains. Optical calibration and a complete glass/cloth interaction matrix remain untested.
- See `../FEEDBACK_16_READING.md` for matched comparisons and saved state.
