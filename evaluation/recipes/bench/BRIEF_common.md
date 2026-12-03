Rebuild one film shot as a Blender scene, by writing ONE Python file: `set.py` in your folder, with `def build(h):`.
Judged by eye afterwards: how close it looks to the film at the given frames, and whether it still holds up when the
camera turns 35 degrees.

Your folder has: `film/*.jpg` (six film frames; the file name is the frame number), `info.json` (frame count).
Render: `PYTHONUTF8=1 .venv/Scripts/python.exe scripts/stage_bench.py render <your folder>` (repo root, Bash, timeout 600000).
It builds the scene in Blender 4.5 (EEVEE) and writes `sheet.jpg`: film | your render | your render turned 35 degrees.
You have 6 renders; builds that crash do not count. Look at the sheet after each one and improve. Use all 6 unless nothing is left to gain.
Only one Blender runs at a time on this PC, so a render may wait.

`h` helpers (metres, z up): `h.mat(name, (r,g,b), rough, metal, noise, scale, alpha, spec)`, `h.box(name, (x0,y0,z0,x1,y1,z1), mat)`,
`h.boxes(name, [boxes], mat, bevel=)`, `h.mesh(name, verts, faces, mat)`, `h.tube(name, points or list of lines, radius, mat)`,
`h.glow(name, rgb, power)`, `h.cams[0]` (the camera object), `h.sc` (the scene), `h.slots[0]` = (first Blender frame, count): film
frame t is Blender frame h.slots[0][0] + t. Linked objects: `h.col.objects.link(ob)`. You may use bpy freely. You make the light
and the world too. EEVEE, 24 samples; keep the scene under about 2 million triangles.
Rules: write only inside your folder. Do not read other folders under runs/, evaluation/ or docs/, and no other film data.
Do not use the film frames as textures. Do not start other heavy programs. Do not spawn agents. No git.
Finish with a reply of at most 5 lines: renders used, what is weakest.
