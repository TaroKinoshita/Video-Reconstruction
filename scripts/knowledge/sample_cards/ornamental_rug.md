# Ornamental rug: pattern painted with numpy into an image, wool by bump
Source: 3DCodeFactory scene 958 make_persian_rug (look check passed); rewritten without PIL, rendered in
Blender 5.2.0 Cycles: rug.py -> cards_test/rug.png. Fixes "rug is plain / regular dots / plain oval".
Method (image 1536x1024 for a 2.4 x 1.6 m rug, ~600 px per m):
1. Field colour x (0.88 + 0.16 * abrash), abrash = dye bands: sin(v*2pi*5 + noise*4).
2. Field lattice: offset grid (18 x 12), small 4-petal florets r<0.22*(0.6+0.4|cos2a|) + gold centre
   + faint diamond lines (alpha 0.35). Keep off the border.
3. Medallion ~ 0.6 x rug width wide at most: 6-7 nested scalloped ellipses (1+0.05 sin(28t)),
   alternating navy/cream/rust/gold. Too big reads as a target.
4. Corner spandrels: quarter ellipses of navy, about 0.3 x 0.2 of the rug.
5. Border = 3 bands (thin cream, wide navy with a repeating motif every 1/21 of the length, thin cream).
6. Knot grain: multiply by 0.85+0.3*noise(3 px) and wear 0.93+0.1*noise(40 px).
7. bpy image: pixels.foreach_set(float32, rows bottom-up), save to PNG (filepath_raw + save()) before render.
Material: image -> Base Color, roughness 0.95, sheen 0.3, noise (scale 900) -> Bump 0.25. Mesh: plane with
Solidify 12 mm + bevel 4 mm, lying 6 mm above the floor.
Pitfalls: numpy float64 -> foreach_set TypeError (cast float32); a generated image not saved/packed renders
grey; palette of 5-6 dyed colours, never pure black or white.
