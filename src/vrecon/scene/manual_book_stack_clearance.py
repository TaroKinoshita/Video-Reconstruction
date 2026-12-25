"""Separate an editable shelf stack from upright books without lifting it."""

import json
import sys
from math import pi
from pathlib import Path

import bpy
from mathutils import Euler, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vrecon.scene.manual_armrest_throw import aim
from vrecon.scene.manual_bookshelf import book_prototype, put_book
from vrecon.scene.manual_layout import LayoutScene, update


SUPPORT_Z = 0.075
TARGET_MARGIN = 0.012


def corners(obj):
    return [obj.matrix_world @ Vector(point) for point in obj.bound_box]


def interval(corner_points, direction):
    projected = [p.dot(direction) for p in corner_points]
    return min(projected), max(projected)


def horizontal_axes(obj):
    for axis in obj.matrix_world.to_3x3().col:
        flattened = Vector((axis.x, axis.y, 0))
        if flattened.length > 1e-5:
            yield flattened.normalized()


def clearance(a, b):
    """Signed separating-axis margin for yawed rectangular books on a shelf."""
    aa, bb = corners(a), corners(b)
    shifts = []
    for axis in [Vector((0, 0, 1)), *horizontal_axes(a), *horizontal_axes(b)]:
        amin, amax = interval(aa, axis)
        bmin, bmax = interval(bb, axis)
        shifts.append(max(bmin-amax, amin-bmax))
    return max(shifts)


def build_books(layout):
    shared = layout.material('Cover', (0.32, 0.14, 0.08))
    graph = shared.node_tree
    object_info = graph.nodes.new('ShaderNodeObjectInfo')
    graph.links.new(object_info.outputs['Color'], graph.nodes.get('Principled BSDF').inputs['Base Color'])
    paper = layout.material('Paper', (0.56, 0.45, 0.31))
    palette = [(0.23,0.048,0.038), (0.037,0.096,0.19), (0.08,0.18,0.115),
               (0.31,0.175,0.048), (0.155,0.04,0.096), (0.047,0.158,0.16)]
    upright, stack = [], []
    dims = [(0.061,0.21,0.26), (0.074,0.21,0.29), (0.052,0.185,0.23)]
    stock = [book_prototype(f'HardbackStock{i}', d, shared, paper) for i,d in enumerate(dims)]
    layout.owned['meshes'].extend(stock)
    x = -0.52
    for i, index in enumerate((0,2,1,1,0)):
        width, _, _ = dims[index]
        book = put_book(layout.scene, stock[index], f'Upright{i+1}', x+width/2, -0.008, SUPPORT_Z, palette[i])
        layout.owned['objects'].append(book)
        upright.append(book)
        x += width+0.006
    z = SUPPORT_Z
    for i, (index, yaw) in enumerate(((1,-0.10),(0,0.11),(2,-0.075))):
        width, _, height = dims[index]
        obj = put_book(layout.scene, stock[index], f'Stacked{i+1}', -0.094+i*0.008, -0.02+i*0.005,
                       z+width/2, palette[(i+2)%len(palette)])
        layout.owned['objects'].append(obj)
        obj.rotation_euler = (Euler((0,0,yaw)).to_matrix() @ Euler((0,-pi/2,0)).to_matrix()).to_euler()
        obj.location += Euler((0,0,yaw)).to_matrix() @ Vector((height/2,0,0))
        stack.append(obj)
        z += width
    for obj in [*upright,*stack]:
        bevel = obj.modifiers.new('Book Edge Break', 'BEVEL')
        bevel.width, bevel.segments = 0.0015, 3
    return upright, stack


def evaluate(layout, upright, stack):
    update(layout)
    gaps = [clearance(a,b) for a in upright for b in stack]
    up = Vector((0,0,1))
    stack_z = [interval(corners(obj),up) for obj in stack]
    supports = [stack_z[0][0]-SUPPORT_Z]+[b[0]-a[1] for a,b in zip(stack_z,stack_z[1:])]
    margins = []
    for lower,upper in zip(stack,stack[1:]):
        upper_center = sum(corners(upper),Vector())/8
        axis_margins = []
        for axis in horizontal_axes(lower):
            low,high = interval(corners(lower),axis)
            center = upper_center.dot(axis)
            axis_margins.append(min(center-low,high-center))
        margins.append(min(axis_margins))
    return dict(upright_stack_overlap_pairs=sum(gap < -1e-5 for gap in gaps),
                min_upright_stack_axis_margin_m=min(gaps), vertical_support_gaps_m=supports,
                upper_center_support_margins_m=margins, stack_locations=[list(o.location) for o in stack])


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    results = {}
    with LayoutScene() as layout:
        scene = layout.scene
        upright, stack = build_books(layout)
        wood = layout.material('Walnut Shelf', (0.13,0.062,0.033))
        layout.box('Shelf', (1.22,0.55,SUPPORT_Z), wood)
        wall = layout.box('Back', (1.3,0.06,0.55), layout.material('Warm Back', (0.18,0.15,0.112)))
        wall.location.y = 0.249
        lens = layout.data('cameras', 'ShelfCamera')
        lens.type, lens.ortho_scale = 'ORTHO', 1.37
        camera = layout.obj('ShelfCamera', lens)
        camera.location = (0.52,-1.89,0.74)
        aim(camera, (-0.043,0,0.23))
        scene.camera = camera
        light = layout.data('lights', 'Softbox', 'AREA')
        light.energy, light.size = 93, 1.1
        lamp = layout.obj('Softbox', light)
        lamp.location = (-0.49,-1.17,1.35)
        aim(lamp, (0,0,0.22))
        scene.world = layout.data('worlds', 'ShelfFill')
        scene.world.use_nodes = True
        scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = 0.28
        scene.render.engine = 'CYCLES'
        scene.cycles.device, scene.cycles.samples = 'CPU', 36
        scene.cycles.use_denoising = True
        scene.render.threads_mode, scene.render.threads = 'FIXED', 6
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 640, 480, 100
        scene.render.image_settings.file_format = 'PNG'
        scene.view_settings.view_transform = 'AgX'
        origins = [obj.location.copy() for obj in stack]
        configurations = [('overlap',Vector((0,0,0))), ('lifted',Vector((0,0,0.30)))]
        for step in range(1,80):
            translation = Vector((step*0.005,0,0))
            for obj,orig in zip(stack,origins):
                obj.location = orig+translation
            info = evaluate(layout,upright,stack)
            on_shelf = all(abs(p.x) < 0.61 and abs(p.y) < 0.275 for obj in stack for p in corners(obj))
            if on_shelf and info['min_upright_stack_axis_margin_m'] >= TARGET_MARGIN:
                configurations.append(('supported',translation))
                break
        assert len(configurations) == 3
        for name, shift in configurations:
            for obj,orig in zip(stack,origins):
                obj.location = orig+shift
            results[name] = dict(evaluate(layout,upright,stack), stack_translation_m=list(shift))
            scene.render.filepath = str(output / f'{name}.png')
            with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
                bpy.ops.render.render(scene=scene.name, write_still=True)
        scene_name = scene.name
        upright_names, stack_names = [o.name for o in upright], [o.name for o in stack]
        bpy.ops.wm.save_as_mainfile(filepath=str(output / 'book_stack_clearance.blend'), copy=True)
    bpy.ops.wm.open_mainfile(filepath=str(output / 'book_stack_clearance.blend'))
    scene = bpy.data.scenes[scene_name]
    upright,stack = [scene.objects[n] for n in upright_names], [scene.objects[n] for n in stack_names]
    scene.view_layers[0].update()
    assert min(clearance(a,b) for a in upright for b in stack) >= TARGET_MARGIN
    assert [list(o.location) for o in stack] == results['supported']['stack_locations']
    (output / 'observations.json').write_text(json.dumps(dict(version=bpy.app.version_string,
        engine='CYCLES', resolution=[640,480], reopened=True, target_axis_margin_m=TARGET_MARGIN, cases=results),
        indent=2), encoding='utf-8')


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
