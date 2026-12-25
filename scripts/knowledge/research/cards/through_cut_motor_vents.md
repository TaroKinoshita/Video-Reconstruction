# Cut real vent slots into a machine front plate

- Use when vent slots stick out, look like black bars, or lose their recess at a side angle.
- Keep the front plate, dark internal backing, and housing separate. Establish the plate exterior and thickness before placing the slot guides.
- Build distinct closed capsule cutters. Extend each past both plate faces so the ends of the cutting solids never coincide with either plate plane.
- Use a live Boolean Difference with the Exact solver. Keep the cutters available for edits and hide them from the shot. Add the small rim bevel after the cut and leave a separate dark surface deeper inside.
- **Required before final render.** Run the [vent checker and command example](../../../../docs/CHECK_THROUGH_CUT_MOTOR_VENTS.md). A slot can look dark without being open. The checker uses the evaluated plate and camera rays to the backing. Inspect lip depth and shadows from an oblique view.
- The 640 × 480 fixture used seven 18 mm-high slots on 34 mm pitch, a 34 mm-thick diagnostic plate and a 2 mm finish bevel. Fit these dimensions to the reference, especially when working with actual sheet-metal thickness.
- In the cut case all seven rays missed the plate and hit the backing. In the raised-bar control each ray still hit the uncut plate, and the bars projected about 8.8 mm beyond the nominal face.
- Scope. Blender 5.2.0 LTS and Cycles CPU. These are through-holes in a closed test plate with a separate dark baffle. This does not certify a usable cooling system, thin-shell solving or arbitrary cutter overlap.
- See `../FEEDBACK_42_READING.md` for render controls and the editable file.
