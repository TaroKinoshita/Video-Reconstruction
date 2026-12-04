"""What every lamp alone does to the picture, and which material is where, from the film camera.

  blender -b SCENE.blend -P src/vrecon/scene/tone_passes.py -- OUT.npz [--frames 1 40 90] [--width 240]
"""
import importlib.util
import sys
import tempfile
from pathlib import Path

import bpy
import numpy as np

spec = importlib.util.spec_from_file_location("materials", Path(__file__).with_name("materials.py"))
materials = importlib.util.module_from_spec(spec)
spec.loader.exec_module(materials)
a = sys.argv[sys.argv.index("--") + 1:]
sc = bpy.context.scene
frames = [int(x) for x in a[a.index("--frames") + 1:]] if "--frames" in a else np.linspace(sc.frame_start, sc.frame_end, 8)[1:-1].astype(int).tolist()
W = 240
H = round(W * sc.render.resolution_y / sc.render.resolution_x)
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
tmp = Path(tempfile.mkdtemp()) / "p"


def shot(fmt):
    sc.render.image_settings.file_format = fmt
    sc.render.image_settings.color_mode = "RGB"
    if fmt == "OPEN_EXR":
        sc.render.image_settings.color_depth = "16"
    sc.render.filepath = str(tmp)
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(str(tmp) + sc.render.file_extension, check_existing=False)
    if fmt == "PNG":
        im.colorspace_settings.name = "Non-Color"
    x = np.empty(W * H * 4, np.float32)
    im.pixels.foreach_get(x)
    bpy.data.images.remove(im)
    return x.reshape(H, W, 4)[::-1, :, :3]


lamps = {}
for o in sc.objects:
    if o.type == "LIGHT" and not o.hide_render:
        lamps.setdefault(materials.key(o.name), []).append(o)
glowing = [(m, m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]) for m in bpy.data.materials if m.node_tree and m.node_tree.nodes.get("Principled BSDF")]
names, ids = sorted(lamps) + ["world", "glow"], sorted({materials.key(m.name) for m in bpy.data.materials})
bg = sc.world.node_tree.nodes["Background"].inputs[1]
power, shine = bg.default_value, [i.default_value for _, i in glowing]
P, I = [], []
for f in frames:
    sc.frame_set(f)
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.eevee.taa_render_samples = 8
    row = []
    for n in names:
        for k, L in lamps.items():
            for o in L:
                o.hide_render = k != n
        bg.default_value = power if n == "world" else 0
        for (_, i), v in zip(glowing, shine):
            i.default_value = v if n == "glow" else 0
        row.append(shot("OPEN_EXR"))
    P.append(row)
    sc.render.engine = "BLENDER_WORKBENCH"
    s = sc.display.shading
    s.light, s.color_type, s.show_cavity, s.show_shadows, s.show_object_outline = "FLAT", "MATERIAL", False, False, False
    sc.display.render_aa = "OFF"
    sc.view_settings.view_transform, sc.render.dither_intensity = "Raw", 0
    sc.view_settings.look = "None"
    for m in bpy.data.materials:
        k = ids.index(materials.key(m.name)) + 1
        m.diffuse_color = (*[((k // 12**j) % 12) / 11 for j in range(3)], 1)
    c = np.rint(shot("PNG") * 11).astype(int)
    I.append(c[..., 0] + 12 * c[..., 1] + 144 * c[..., 2] - 1)
np.savez_compressed(a[0], passes=np.array(P, np.float16), ids=np.array(I, np.int16), names=names, materials=ids, frames=frames,
                    people=[k for k in ids if any(materials.key(m.name) == k and any(o.active_material == m for o in bpy.data.collections["People"].all_objects) for m in bpy.data.materials)])
print("tone passes", np.array(P).shape)
