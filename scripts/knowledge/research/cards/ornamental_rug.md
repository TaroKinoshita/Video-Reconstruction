# Bordered ornamental rug with a motif at room scale

- Build a separate rug mesh with explicit width, length and edge thickness.
- Draw an original repeat with a readable silhouette and a small palette. The fixture uses an eight-point rosette and diagonal leaf shapes.
- Sample the pattern on a physical XY grid in metres. Use the same repeat pitch along both axes so the motif keeps its aspect.
- Diagnostic rug dimensions 2.1 × 1.4 × 0.022 m, pitch 0.34 m and border width 0.125 m. These values describe one test.
- Use distance to the nearest rug edge for the border. Check corners and whether the border crops the outer motifs intentionally.
- Bind the atlas with `ShaderNodeUVMap.uv_map` and an Image Texture. Pack the generated atlas and reopen the saved file to verify the binding.
- Inspect the rug in the room camera before refining the weave. The motif and border were visible in the 800 × 600 room view.
- Optional cloth relief uses X/Y Wave Factors multiplied into Bump Height. Keep that branch separate from Base Color.
- At the tested detail view, adding Bump changed the mean absolute display RGB value by 0.60 levels out of 255. Judge whether the effect earns its complexity.
- If pattern edges look jagged in close-up, increase atlas sampling or antialias the motif edges.
- Important LOD: inspect edge construction and close material texture. Ordinary LOD: retain a clear border and motif. Background LOD: remove fine bump if unresolved.
- Scope: Blender 5.2.0 LTS and Cycles CPU. Weave construction, fringe and animation remain untested.
- Reference and render evidence are listed in `../FEEDBACK_02_READING.md`.
