# Repeating printed wallpaper with a physical pitch

- Choose a motif, its size in metres and the phase at a visible corner or opening.
- Use mesh-local horizontal and vertical coordinates. The fixture maps X/Z on the wall and keeps the texture density equal on both axes.
- Build the repeat in physical coordinates before sampling the panel atlas. Wrapping normalized UVs by the same count along both axes stretches motifs on a rectangular panel.
- Diagnostic panel 4.2 × 2.4 m with 0.46 m repeat pitch and a packed 2016 × 1152 atlas. These values describe one test.
- Read the designated UV map by name and route the color texture into Base Color. Use roughness appropriate to the paper finish.
- Render the whole wall at the intended output size. If the pattern dominates the scene, change pitch, palette or contrast before increasing detail.
- At corners, switches, trim and openings, check pattern phase and crop in the intended camera. The single panel fixture leaves multi-wall seam matching untested.
- Important LOD: inspect joins and high-resolution print edges. Ordinary LOD: keep physical pitch and a readable motif. Background LOD: simplify the palette when fine marks disappear.
- The fixture shows a stylized floral repeat in Blender 5.2.0 LTS and Cycles CPU. Ordinary paper and aged finishes require their own material checks.
- Reference and render evidence are listed in `../FEEDBACK_02_READING.md`.
