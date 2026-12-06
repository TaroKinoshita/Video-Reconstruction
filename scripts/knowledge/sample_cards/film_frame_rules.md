# Film-like frame: light and exposure for an interior (whole picture, not one object)
From the room-corner tests (docs/PHASE4_LOOKUP.md): the blind judge rewarded warm directional light and dark
falloff, and punished even flat light, burnt windows and rooms lost in black. Checked by frame_check.py.
1. One key: a low sun (elevation 10-25 deg) through the window, aimed so its patch lands IN the frame (on the
   floor, a chair, the rug): aim from a point in the window opening to the chosen spot. Warm (1, .8, .55).
2. Glass and backdrops never block it: glass visible_shadow off or thin transmission; view plane visible_shadow off.
3. Fill: a weak cool area light in the window opening (skylight), 1/5 to 1/10 of the key at the patch. Do not
   light the room evenly from the camera side.
4. Practicals glow: lamp shade translucent with a warm point light inside (bulb 3000 K look); they lift the
   dark side of the room a little, and their pool of light is visible on the table/wall.
5. Exposure: frame_check "burnt" under 2% (the window may glow, not clip in big areas), "dark" under 35%
   (corners dark, but every main object readable). Use view exposure, not more lights, to set the level.
6. Frame: camera at eye height 1.5-1.65 m, 24-35 mm, the corner off-centre, a foreground object at one edge,
   the window inside the frame. Never a flat wall straight on.
7. Texture everywhere big: frame_check "plain" lists every object over 3% of the frame with a flat colour;
   give each a pattern or variation (parts.aged_wall_material, wood planks, fabric weave, parts.rug).
