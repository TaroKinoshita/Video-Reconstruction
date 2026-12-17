"""Every frame of a stage .blend's timeline at half size, as PNG files (what stage_blend.py --movie does, for a scene
changed after it was built: people_fix.py, pose_fix.py).

  blender -b SCENE.blend -P stage_movie.py -- OUT_DIR
"""
import sys
from pathlib import Path

import bpy

out = Path(sys.argv[sys.argv.index("--") + 1:][0])
sc = bpy.context.scene
W, H = sc.render.resolution_x, sc.render.resolution_y
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 640, 2 * round(320 * H / W), 100
sc.eevee.taa_render_samples = 12
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = str(out / "f")
bpy.ops.render.render(animation=True)
