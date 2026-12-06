# Houseplant: stems, broad leaves with fold and droop, one leaf mesh
Source: 3DCodeFactory scene 2281 make_potted_plant / PlantMesh.leaf (look check passed); rewritten and rendered
in Blender 5.2.0 Cycles: plant.py -> runs/knowledge_pilot/cards_test/plant.png. Fixes "leaves are flat ovals/blobs".
Method:
1. Pot = cylinder + bevel + solidify + rim torus (r 0.014); soil disc just under the rim.
2. 20-30 stems from the soil centre, angle k*2.4 rad (golden angle) +- 0.3; heights 0.3-1.0 x plant height.
   Each stem = NURBS curve, bevel 6 mm tapering to 3 mm by point radius, 3 points (base, mid, tip) arching out.
3. One leaf at each stem tip. Leaf = strip of 6 rows x 3 points: width follows sin(pi*t)^0.8 (pointed both ends),
   the two edges raised by fold*width (V along the midrib, fold 0.18), the tip lowered by droop*L*t^2 (0.15-0.45).
   Length 0.28-0.42 x height, width 0.6-0.8 x length; roll -0.4..0.4 rad.
4. All leaves in ONE mesh (from_pydata), 3-4 greens as material slots chosen per leaf, smooth shading,
   Solidify 1.5 mm + Subsurf 1. Leaf shader: roughness 0.45, subsurface 0.15.
Values: plant height 0.9 m, pot r 0.16 h 0.3. For a fern: many narrow leaves (width 0.15 x length) straight
from the soil; for a trailing plant: leaves along drooping stems (see source, kind="cascade").
Pitfalls: leaves as ellipsoids or flat quads read as fake at any size; too few leaves (<15) look sparse;
one green looks plastic. Leaves must start at the stem tip, not float.
