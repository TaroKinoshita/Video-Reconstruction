# Aged plaster wall: mottled old paint, soft stains, dirt toward floor and corner
Source: 3DCodeFactory scene 569/468 make_wall_plaster (fbm colourised, stains as gaussian patches); rewritten,
rendered in Blender 5.2.0 Cycles: wall_window.py -> cards_test/wall_window.png. Fixes "walls are uniform".
Method (image ~256 px per m, e.g. 1024x700 for a 4 x 2.7 m wall):
1. base = fbm (scales 180, 60, 20 px); colour = paint (e.g. 0.62, 0.55, 0.45) x (0.86 + 0.22*base).
2. 2-4 water stains: gaussian patch x soft noise mask clip((noise-0.3)*3), darken by 0.14. Hard thresholds
   make cut-out blotches.
3. Dirt toward the floor: x (1 - 0.3*clip((v-0.75)/0.25)^2); toward a corner: x (1 - 0.12*exp(-u/0.05)).
4. Fine grain +-0.015; Bump from noise scale 60, strength 0.05.
5. Map without UVs: Generated x -> U, Generated z -> V (Separate/Combine XYZ) for a wall box along X.
Also: skirting 12 cm, slightly glossy paint (roughness 0.4); switches and frames add scale.
Pitfalls: after a Boolean apply the mesh can keep an EMPTY material slot 0 -> the wall renders grey;
clear slots, then append. Stains stronger than ~0.2 read as burns; keep it faint, the light shows it.
