"""Reference video for V2V from a stage .blend: one cut's frame range as grey clay, from the film's camera or a turned one.

    blender -b STAGE.blend -P src/vrecon/scene/stage_control.py -- CUT FIRST COUNT TURN_DEG WIDTH HEIGHT OUT_DIR

TURN_DEG swings the whole camera path about the person (vertical axis, their hips in the middle frame). Smoke and other
volumes are left out (they would be solid boxes). The set's shapes and the people are exactly the scene's. Writes PNGs.
"""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

cut, first, count, turn, w, h, out = sys.argv[sys.argv.index("--") + 1:]
first, count, w, h = int(first), int(count), int(w), int(h)
sc = bpy.context.scene
a = next(m.frame for m in sc.timeline_markers if m.name == f"cut{cut}")
cam = bpy.data.objects[f"Cam_{cut}"]
for ob in bpy.data.objects:
    if ob.name.startswith(("Wake", "Flash")):  # light effects, not shapes
        ob.animation_data_clear()
        ob.hide_render = True
    if ob.type == "MESH" and any(s.material and s.material.node_tree and any(n.type == "PRINCIPLED_VOLUME" or n.type == "VOLUME_PRINCIPLED"
                                 for n in s.material.node_tree.nodes) for s in ob.material_slots):
        ob.animation_data_clear()
        ob.hide_render = True
sc.frame_set(a + first + count // 2)
dg = bpy.context.evaluated_depsgraph_get()
body = next(o for o in bpy.data.objects if o.name.endswith(f"_{cut}_body"))
ev = body.evaluated_get(dg)
co = np.zeros(3 * len(ev.data.vertices), np.float32)
ev.data.vertices.foreach_get("co", co)
o = Vector([float(x) for x in np.median(co.reshape(-1, 3), 0)])
T = Matrix.Translation(o) @ Matrix.Rotation(np.radians(float(turn)), 4, "Z") @ Matrix.Translation(-o)
sc.timeline_markers.clear()
c2 = bpy.data.objects.new("ControlCam", cam.data.copy())
sc.collection.objects.link(c2)
sc.camera = c2
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type, sh.single_color = "STUDIO", "SINGLE", (0.75, 0.75, 0.75)
sh.show_cavity, sh.show_shadows, sh.shadow_intensity = True, True, 0.35
sh.background_type, sh.background_color = "VIEWPORT", (0.9, 0.9, 0.9)
sc.display.render_aa = "8"
sc.view_settings.view_transform = "Standard"
sc.render.film_transparent = False
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
sc.render.image_settings.file_format = "PNG"
for i in range(count):
    sc.frame_set(a + first + i)
    c2.matrix_world = T @ cam.matrix_world
    sc.render.filepath = str(Path(out) / f"{i:04d}.png")
    bpy.ops.render.render(write_still=True)
