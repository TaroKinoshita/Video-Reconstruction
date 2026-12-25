"""Reproduce a blown wear mask and isolate edge chips on a painted housing."""

import json
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vrecon.scene.manual_construction import ResearchScene
from vrecon.scene.manual_armrest_throw import aim


PAINT = (0.057, 0.235, 0.077, 1)
METAL = (0.34, 0.34, 0.34, 1)


def wear_shader():
    tree = bpy.data.node_groups.new('Painted metal with authored chip band', 'ShaderNodeTree')
    for name in ('Edge Band', 'Threshold'):
        tree.interface.new_socket(name=name, in_out='INPUT', socket_type='NodeSocketFloat')
    tree.interface.new_socket(name='Surface', in_out='OUTPUT', socket_type='NodeSocketShader')
    inputs = tree.nodes.new('NodeGroupInput')
    outputs = tree.nodes.new('NodeGroupOutput')
    coords = tree.nodes.new('ShaderNodeTexCoord')
    noise = tree.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 15
    noise.inputs['Detail'].default_value = 2
    compare = tree.nodes.new('ShaderNodeMath')
    compare.operation = 'GREATER_THAN'
    compare.label = 'Is noise above the chip threshold?'
    gate = tree.nodes.new('ShaderNodeMath')
    gate.operation = 'MULTIPLY'
    gate.label = 'Eligible bevel faces only'
    paint = tree.nodes.new('ShaderNodeBsdfPrincipled')
    paint.label = 'Green dielectric paint'
    paint.inputs['Base Color'].default_value = PAINT
    paint.inputs['Roughness'].default_value = 0.41
    metal = tree.nodes.new('ShaderNodeBsdfPrincipled')
    metal.label = 'Exposed neutral metal'
    metal.inputs['Base Color'].default_value = METAL
    metal.inputs['Metallic'].default_value = 1
    metal.inputs['Roughness'].default_value = 0.32
    mix = tree.nodes.new('ShaderNodeMixShader')
    for source, target in [
        (coords.outputs['Generated'], noise.inputs['Vector']),
        (noise.outputs['Fac'], compare.inputs[0]),
        (inputs.outputs['Threshold'], compare.inputs[1]),
        (compare.outputs[0], gate.inputs[0]),
        (inputs.outputs['Edge Band'], gate.inputs[1]),
        (gate.outputs[0], mix.inputs[0]),
        (paint.outputs[0], mix.inputs[1]),
        (metal.outputs[0], mix.inputs[2]),
        (mix.outputs[0], outputs.inputs['Surface']),
    ]:
        tree.links.new(source, target)
    for node, position in zip((coords, noise, inputs, compare, gate, paint, metal, mix, outputs),
                              ((-790, 300), (-580, 300), (-580, -60), (-320, 300), (-110, 300),
                               (-380, -200), (-100, -200), (150, 300), (365, 300))):
        node.location = position
    return tree


def material(layout, name, tree):
    mat = layout.material(name, PAINT[:3])
    graph = mat.node_tree
    graph.nodes.remove(graph.nodes.get('Principled BSDF'))
    group = graph.nodes.new('ShaderNodeGroup')
    group.node_tree = tree
    graph.links.new(group.outputs['Surface'], graph.nodes.get('Material Output').inputs['Surface'])
    return mat, group


def center_rgb(path, x, y):
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        width, height = image.size
        x, y = round(x*width), round(y*height)
        values = [image.pixels[4*(row*width+col):4*(row*width+col)+3]
                  for row in range(y-3, y+4) for col in range(x-3, x+4)]
        return [sum(pixel[c] for pixel in values)/len(values) for c in range(3)]
    finally:
        bpy.data.images.remove(image)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    cases = {}
    with ResearchScene() as layout:
        scene = layout.scene
        tree = wear_shader()
        body_material, body = material(layout, 'Painted faces', tree)
        band_material, band = material(layout, 'Wear eligible bevel', tree)
        housing = layout.box('MotorHousing', (0.68, 0.39, 0.32), body_material)
        housing.data.materials.append(band_material)
        bevel = housing.modifiers.new('ChipBand', 'BEVEL')
        bevel.width, bevel.segments, bevel.material = 0.014, 4, 1
        bevel.harden_normals = True
        floor = layout.box('Bench', (12, 12, 0.04), layout.material('Neutral bench', (0.17, 0.17, 0.17)))
        floor.location.z = -0.045
        camera_data = layout.data('cameras', 'HousingCamera')
        camera_data.type, camera_data.ortho_scale = 'ORTHO', 1.53
        camera = layout.obj('HousingCamera', camera_data)
        camera.location = (1.14, -2.35, 1.12)
        aim(camera, (0, 0, 0.14))
        scene.camera = camera
        lamp_data = layout.data('lights', 'NeutralSoftbox', 'AREA')
        lamp_data.energy, lamp_data.size = 55, 1.25
        lamp = layout.obj('NeutralSoftbox', lamp_data)
        lamp.location = (-0.6, -0.95, 1.65)
        aim(lamp, (0, 0, 0.1))
        scene.world = layout.data('worlds', 'NeutralFill')
        scene.world.use_nodes = True
        scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = 0.40
        scene.render.engine = 'CYCLES'
        scene.cycles.device, scene.cycles.samples = 'CPU', 32
        scene.cycles.use_denoising = True
        scene.render.threads_mode, scene.render.threads = 'FIXED', 6
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 640, 480, 100
        scene.render.image_settings.file_format = 'PNG'
        scene.view_settings.view_transform = 'AgX'
        scene.view_layers[0].update()
        patch = world_to_camera_view(scene, camera, Vector((0, -0.195, 0.17)))
        for name, body_gate, band_gate, threshold in [
            ('blown_mask', 1, 1, -0.01), ('intact_paint', 0, 0, 0.54), ('edge_chips', 0, 1, 0.54),
        ]:
            body.inputs['Edge Band'].default_value = body_gate
            band.inputs['Edge Band'].default_value = band_gate
            for node in (body, band):
                node.inputs['Threshold'].default_value = threshold
            path = output / f'{name}.png'
            scene.render.filepath = str(path)
            with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
                bpy.ops.render.render(scene=scene.name, write_still=True)
            cases[name] = dict(body_gate=body_gate, band_gate=band_gate, threshold=threshold,
                               center_loaded_png_rgb=center_rgb(path, patch.x, patch.y))
        scene_name, housing_name = scene.name, housing.name
        bpy.ops.wm.save_as_mainfile(filepath=str(output / 'painted_metal.blend'), copy=True)
    bpy.ops.wm.open_mainfile(filepath=str(output / 'painted_metal.blend'))
    housing = bpy.data.scenes[scene_name].objects[housing_name]
    assert housing.modifiers['ChipBand'].material == 1
    gates = [next(n for n in mat.node_tree.nodes if n.type == 'GROUP').inputs['Edge Band'].default_value
             for mat in housing.data.materials]
    assert gates == [0, 1]
    payload = dict(version=bpy.app.version_string, engine='CYCLES', resolution=[640, 480],
                   reopened=True, scene_linear_paint_rgba=PAINT, normalized_patch=[patch.x, patch.y],
                   patch_sample='7 x 7 pixels, loaded PNG RGB via Blender Image.pixels, not a scene-linear material estimate',
                   cases=cases)
    (output / 'observations.json').write_text(json.dumps(payload, indent=2), encoding='utf-8')


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
