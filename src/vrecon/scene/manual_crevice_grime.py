"""Compare whole-scene and object-local grime masks on an inset drawer."""

import json
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
from manual_feedback_01 import area, box, camera, material, mesh, setup


PAINT = (0.054, 0.219, 0.147)
GRIME = (0.042, 0.019, 0.008)


def drawer_material():
    paint = material('Petrol green paint with sepia seam deposits', PAINT, 0.47)
    graph = paint.node_tree
    ao = graph.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 32
    ao.inputs['Distance'].default_value = 0.105
    inverse = graph.nodes.new('ShaderNodeMath')
    inverse.operation = 'SUBTRACT'
    inverse.inputs[0].default_value = 1
    blend = graph.nodes.new('ShaderNodeMixRGB')
    blend.use_clamp = True
    blend.inputs[1].default_value = (*PAINT, 1)
    blend.inputs[2].default_value = (*GRIME, 1)
    strength = graph.nodes.new('ShaderNodeMath')
    strength.operation = 'MULTIPLY'
    for source, target in [
        (ao.outputs['AO'], inverse.inputs[1]),
        (inverse.outputs[0], strength.inputs[0]),
        (strength.outputs[0], blend.inputs[0]),
        (blend.outputs[0], graph.nodes['Principled BSDF'].inputs['Base Color']),
    ]:
        graph.links.new(source, target)
    for node, x in zip((ao, inverse, strength, blend, graph.nodes['Principled BSDF'],
                        graph.nodes['Material Output']), (-800, -600, -400, -200, 30, 340)):
        node.location = (x, 280)
    return paint, ao, strength


def drawer_front(paint):
    profile = [(0.442, 0.213, 0.07), (0.442, 0.213, -0.084), (0.4, 0.171, -0.084),
               (0.381, 0.152, -0.102), (0.362, 0.133, -0.090), (0.352, 0.123, 0.0)]
    verts = [(sx*width, y, sz*height+0.29) for width,height,y in profile
             for sx,sz in ((-1,-1), (1,-1), (1,1), (-1,1))]
    faces = [(3,2,1,0)]
    for start in range(0, len(verts)-4, 4):
        for corner in range(4):
            next_corner = (corner+1) % 4
            faces.append((start+corner, start+next_corner, start+4+next_corner, start+4+corner))
    faces.append(tuple(range(len(verts)-4, len(verts))))
    front = mesh('Inset drawer front', verts, faces, paint)
    bevel = front.modifiers.new('Painted edge radius', 'BEVEL')
    bevel.width, bevel.segments = 0.003, 3
    return front


def patch_rgb(image, x, y):
    width, height = image.size
    x, y = round(x*width), round(y*height)
    patch = [image.pixels[4*(row*width+col):4*(row*width+col)+3]
             for row in range(y-3, y+4) for col in range(x-3, x+4)]
    return [sum(value[channel] for value in patch)/len(patch) for channel in range(3)]


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    scene = setup('Drawer crevice grime')
    scene.render.resolution_x, scene.render.resolution_y = 640, 480
    scene.cycles.samples = 48
    paint, ao, strength = drawer_material()
    front = drawer_front(paint)
    brass = material('Muted brass', (0.37, 0.23, 0.083), 0.31)
    brass.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.78
    for x in (-0.115, 0.115):
        box('Pull post', (0.036, 0.069, 0.032), (x, -0.033, 0.31), brass)
    box('Pull grip', (0.28, 0.032, 0.03), (0, -0.070, 0.31), brass)
    box('Display bench', (4, 4, 0.04), (0, 0, 0.04), material('Neutral bench', (0.12, 0.116, 0.10)))
    lens = camera((0.23, -2.35, 0.69), (0, 0, 0.265), 1.18)
    area((-0.45, -1.32, 1.72), (0, 0, 0.27), 133, 1.45)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.36
    bpy.context.view_layer.update()
    points = {'open_panel': (-0.22, 0, 0.30), 'recess_corner': (-0.34, 0, 0.179),
              'under_pull': (0.07, 0, 0.279)}
    projected = {label: tuple(world_to_camera_view(scene, lens, Vector(co))[:2])
                 for label, co in points.items()}
    cases = {}
    for label, local, amount in [('clean', True, 0), ('all_objects', False, 1), ('object_local', True, 1)]:
        ao.only_local = local
        strength.inputs[1].default_value = amount
        scene.render.filepath = str(output / f'{label}.png')
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(str(output / f'{label}.png'), check_existing=False)
        try:
            samples = {name: patch_rgb(image, *uv) for name, uv in projected.items()}
        finally:
            bpy.data.images.remove(image)
        cases[label] = dict(only_local=local, amount=amount, rgb=samples)
    path = output / 'drawer_crevice_grime.blend'
    front_name = front.name
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path))
    reopened = bpy.data.objects[front_name]
    nodes = reopened.data.materials[0].node_tree.nodes
    persisted = next(node for node in nodes if node.bl_idname == 'ShaderNodeAmbientOcclusion')
    assert persisted.only_local and abs(persisted.inputs['Distance'].default_value - 0.105) < 1e-6
    scene = bpy.context.scene
    data = dict(version=bpy.app.version_string, engine=scene.render.engine, device=scene.cycles.device,
                resolution=[scene.render.resolution_x, scene.render.resolution_y],
                samples=scene.cycles.samples, reopened=True,
                paint_scene_linear_rgb=PAINT, grime_scene_linear_rgb=GRIME,
                distance_m=persisted.inputs['Distance'].default_value, patch_uv=projected,
                patch_method='7 by 7 RGB mean from PNG via Blender Image.pixels', cases=cases)
    (output / 'observations.json').write_text(json.dumps(data, indent=2), encoding='utf-8')


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
