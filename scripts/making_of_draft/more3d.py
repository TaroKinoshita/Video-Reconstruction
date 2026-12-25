"""Making-of, the other scenes: renders a frame range of a finished stage .blend at 1280 wide (the comparison videos are 640).
"C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b SCENE.blend -P scripts/making_of_draft/more3d.py -- OUT_DIR FIRST LAST
Frames that exist are skipped, so a stopped run goes on. The .blend is not saved."""
import sys, time
from pathlib import Path
import bpy
a = sys.argv[sys.argv.index("--") + 1:]; out = Path(a[0]); s = bpy.context.scene; r = s.render
W, H = r.resolution_x, r.resolution_y; r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 2 * round(640 * H / W), 100
s.eevee.taa_render_samples = 24; r.image_settings.file_format = "JPEG"; r.image_settings.quality = 96
for f in range(int(a[1]), int(a[2]) + 1):
    p = out / f"f{f:04d}.jpg"
    if p.exists(): continue
    t = time.time(); s.frame_set(f); r.filepath = str(p); bpy.ops.render.render(write_still=True); print("FRAME", f, round(time.time() - t, 2), flush=True)
print("MORE done", W, H, r.engine)
