"""Fit editable spine lettering using evaluated glyph bounds and shot pixels."""

import json
import sys
from math import pi
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vrecon.scene.manual_armrest_throw import aim
from vrecon.scene.manual_bookshelf import book_prototype, put_book
from vrecon.scene.manual_curves import CurveScene
from vrecon.scene.manual_layout import update


SPEC = [
    ('FIELD\nNOTES', (0.069,0.19,0.25), (0.20,0.043,0.038)),
    ('TIDE\nATLAS', (0.086,0.21,0.28), (0.031,0.088,0.18)),
    ('MOSS', (0.064,0.17,0.232), (0.055,0.163,0.076)),
    ('THE\nGROVE', (0.093,0.215,0.302), (0.23,0.104,0.018)),
    ('NIGHT\nSKY', (0.079,0.20,0.266), (0.128,0.037,0.098)),
    ('FABLES', (0.080,0.198,0.258), (0.026,0.136,0.139)),
]


def build_books(layout):
    cover = layout.material('Cover', (0.25,0.12,0.08))
    tree = cover.node_tree
    object_info = tree.nodes.new('ShaderNodeObjectInfo')
    tree.links.new(object_info.outputs['Color'], tree.nodes.get('Principled BSDF').inputs['Base Color'])
    paper = layout.material('Paper', (0.57,0.46,0.32))
    ink = layout.material('Pale Gold Ink', (0.75,0.52,0.225))
    ink.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value = 0.51
    x = -0.273
    labels = []
    for i, (body, dimensions, color) in enumerate(SPEC):
        width, depth, height = dimensions
        mesh = book_prototype(f'HardbackStock{i}', dimensions, cover, paper)
        layout.owned['meshes'].append(mesh)
        book = put_book(layout.scene, mesh, f'Binding{i+1}', x+width/2, 0, 0.060, color)
        layout.owned['objects'].append(book)
        bevel = book.modifiers.new('Book Edge Break', 'BEVEL')
        bevel.width, bevel.segments = 0.0015, 3
        for z in (height*.16, height*.81):
            rule = layout.box('GiltRule', (width*0.76, 0.001, 0.0018), ink)
            rule.parent = book
            rule.location = (0, -depth/2-0.00055, z)
        font = layout.data('curves', f'SpineLabel{i+1}', 'FONT')
        font.body = body
        font.align_x, font.align_y = 'CENTER','CENTER'
        font.size = 0.028
        font.space_line = 0.87
        font.extrude = 0.00010
        font.materials.append(ink)
        obj = layout.obj(f'Editable Spine Title {i+1}', font)
        obj.parent = book
        obj.rotation_euler.x = pi/2
        obj.location = (0, -depth/2-0.0005, height*0.62)
        labels.append((obj,width,height,depth))
        x += width+0.009
    return labels


def extent(coordinates, axis):
    values = [p[axis] for p in coordinates]
    return min(values), max(values)


def fit_labels(layout, labels):
    for obj, *_ in labels:
        obj.data.size = 0.028
    update(layout)
    for obj,width,height,_ in labels:
        x0,x1 = extent(obj.bound_box,0)
        y0,y1 = extent(obj.bound_box,1)
        obj.data.size *= min(width*0.80/(x1-x0), height*0.32/(y1-y0))
    update(layout)


def measure(scene, camera, label, width, depth):
    points = [label.matrix_world @ Vector(p) for p in label.bound_box]
    to_parent = label.parent.matrix_world.inverted()
    xmin,xmax = extent([to_parent @ p for p in points],0)
    margin = min(xmin+width/2, width/2-xmax)
    projection = [world_to_camera_view(scene,camera,p) for p in points]
    y0,y1 = extent(projection,1)
    ymin,ymax = extent([to_parent @ p for p in points],1)
    return dict(name=label.name, text=label.data.body,
        spine_lateral_margin_m=margin, projected_block_height_px=(y1-y0)*480,
        projected_height_per_line_proxy_px=(y1-y0)*480/len(label.data.body.splitlines()),
        closest_ink_offset_m=-depth/2-ymax, farthest_ink_offset_m=-depth/2-ymin)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    results = {}
    with CurveScene() as layout:
        scene = layout.scene
        labels = build_books(layout)
        wood = layout.material('Walnut Shelf', (0.115,0.054,0.027))
        layout.box('Shelf', (1.13,0.50,0.060), wood)
        wall = layout.box('Back', (2.12,0.06,0.55), layout.material('Shelf Back', (0.13,0.109,0.083)))
        wall.location.y = 0.194
        lens = layout.data('cameras', 'ShelfCamera')
        lens.type, lens.ortho_scale = 'ORTHO', 0.90
        camera = layout.obj('ShelfCamera', lens)
        camera.location = (0.22,-1.80,0.48)
        aim(camera, (-0.016,0,0.195))
        scene.camera = camera
        light = layout.data('lights', 'Softbox', 'AREA')
        light.energy, light.size = 51, 0.94
        lamp = layout.obj('Softbox', light)
        lamp.location = (-0.40,-1.07,0.94)
        aim(lamp, (0,0,0.20))
        scene.world = layout.data('worlds', 'ShelfFill')
        scene.world.use_nodes = True
        scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = 0.29
        scene.render.engine = 'CYCLES'
        scene.cycles.device, scene.cycles.samples = 'CPU', 36
        scene.cycles.use_denoising = True
        scene.render.threads_mode, scene.render.threads = 'FIXED', 6
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 640, 480, 100
        scene.render.image_settings.file_format = 'PNG'
        scene.view_settings.view_transform = 'AgX'
        for name,value in [('undersized',0.009),('oversize',0.045),('fitted',None)]:
            if value is None:
                fit_labels(layout,labels)
            else:
                for obj,*_ in labels:
                    obj.data.size = value
                update(layout)
            results[name] = [measure(scene,camera,obj,width,depth) for obj,width,_,depth in labels]
            scene.render.filepath = str(output / f'{name}.png')
            with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
                bpy.ops.render.render(scene=scene.name, write_still=True)
        scene_name, camera_name = scene.name,camera.name
        bpy.ops.wm.save_as_mainfile(filepath=str(output / 'book_spine_typography.blend'), copy=True)
    bpy.ops.wm.open_mainfile(filepath=str(output / 'book_spine_typography.blend'))
    scene = bpy.data.scenes[scene_name]
    scene.view_layers[0].update()
    for item,(body,dimensions,_) in zip(results['fitted'],SPEC):
        obj = scene.objects[item['name']]
        assert obj.type == 'FONT' and obj.parent and obj.data.body == body
        restored = measure(scene,scene.objects[camera_name],obj,dimensions[0],dimensions[1])
        assert abs(restored['spine_lateral_margin_m']-item['spine_lateral_margin_m']) < 1e-6
    (output / 'observations.json').write_text(json.dumps(dict(version=bpy.app.version_string,
        engine='CYCLES', resolution=[640,480], reopened=True, cases=results),
        indent=2), encoding='utf-8')


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
