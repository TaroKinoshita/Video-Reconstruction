"""Blender-side still of the scene in memory, run after mave_blend.py in the same Blender process:

    blender -b --factory-startup -P mave_blend.py -P shot_still.py -- PREP.npz OUT.blend ... --still OUT.png FRAME WIDTH

FRAME is the video frame (Blender frame - 1). EEVEE with the scene's own materials, so it is what a person opening
the .blend sees from the shot's camera.
"""
import sys

import bpy

a = sys.argv[sys.argv.index("--still") + 1:]
s = bpy.context.scene
r = s.render
engines = [e.identifier for e in type(r).bl_rna.properties["engine"].enum_items]
r.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
s.eevee.taa_render_samples = 8
r.resolution_y = int(round(r.resolution_y * int(a[2]) / r.resolution_x))
r.resolution_x = int(a[2])
r.resolution_percentage = 100
r.image_settings.file_format = "PNG"
s.frame_set(int(a[1]) + 1)
r.filepath = a[0]
bpy.ops.render.render(write_still=True)
