"""Verify that local loss of velvet sheen can leave a deep-green base intact."""

import json
import sys
from math import exp
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vrecon.scene.manual_armrest_throw import aim
from vrecon.scene.manual_cushion import shell
from vrecon.scene.manual_layout import LayoutScene, update
from vrecon.scene.manual_painted_metal_wear import center_rgb


GREEN = (0.022, 0.095, 0.032, 1)
PALE = (0.30, 0.54, 0.33, 1)


def build_upholstery(layout):
    pad, _ = shell(layout)
    pad.name = 'VelvetSeat'
    pad.location.z = 0.29
    for vertex in pad.data.vertices:
        x, y, z = vertex.co
        edge = max(abs(x)/0.4, abs(y)/0.3)
        vertex.co.z += 0.05*(1-edge**2)*(z/0.06)
    pad.data.update()
    mask = pad.data.attributes.new('rubbed_nap', 'FLOAT', 'POINT')
    for vertex, value in zip(pad.data.vertices, mask.data):
        x, y, z = vertex.co
        # Local wear is strongest on the front-left lip, with soft edges.
        value.value = exp(-((x+0.20)/0.15)**2 - ((y+0.285)/0.088)**2 - ((z-0.037)/0.10)**2)
    roundover = pad.modifiers.new('CushionRoundover', 'SUBSURF')
    roundover.levels = roundover.render_levels = 2
    mat = pad.data.materials[0]
    mat.name = 'Deep Green Velvet'
    graph = mat.node_tree
    shader = graph.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = 0.70
    shader.inputs['Sheen Roughness'].default_value = 0.45
    attribute = graph.nodes.new('ShaderNodeAttribute')
    attribute.attribute_name = mask.name
    attribute.location = (-640, -200)
    attenuation = graph.nodes.new('ShaderNodeMath')
    attenuation.operation = 'MULTIPLY_ADD'
    attenuation.use_clamp = True
    attenuation.label = 'Rubbed nap attenuates sheen only'
    attenuation.location = (-380, -200)
    graph.links.new(attribute.outputs['Fac'], attenuation.inputs[0])
    graph.links.new(attenuation.outputs[0], shader.inputs['Sheen Weight'])
    return pad, shader, attenuation


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    cases = {}
    with LayoutScene() as layout:
        scene = layout.scene
        pad, shader, attenuation = build_upholstery(layout)
        plinth = layout.box('WalnutDisplayBase', (0.81, 0.61, 0.226), layout.material('Walnut Base', (0.085, 0.035, 0.015)))
        plinth.location.z = -0.001
        bevel = plinth.modifiers.new('RailRadius', 'BEVEL')
        bevel.width, bevel.segments = 0.022, 4
        floor = layout.box('Floor', (40, 40, 0.05), layout.material('Neutral Floor', (0.16, 0.16, 0.16)))
        floor.location.z = -0.055
        camera_data = layout.data('cameras', 'SeatCamera')
        camera_data.type, camera_data.ortho_scale = 'ORTHO', 1.65
        camera = layout.obj('SeatCamera', camera_data)
        camera.location = (1.05, -2.35, 1.22)
        aim(camera, (0, 0, 0.25))
        scene.camera = camera
        lamp_data = layout.data('lights', 'NeutralRakingKey', 'AREA')
        lamp_data.energy, lamp_data.size = 82, 0.72
        lamp = layout.obj('NeutralRakingKey', lamp_data)
        lamp.location = (-0.65, -0.48, 1.36)
        aim(lamp, (0, 0, 0.31))
        scene.world = layout.data('worlds', 'NeutralFill')
        scene.world.use_nodes = True
        scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = 0.26
        scene.render.engine = 'CYCLES'
        scene.cycles.device, scene.cycles.samples = 'CPU', 40
        scene.cycles.use_denoising = True
        scene.render.threads_mode, scene.render.threads = 'FIXED', 6
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 640, 480, 100
        scene.render.image_settings.file_format = 'PNG'
        scene.view_settings.view_transform = 'AgX'
        update(layout)
        coordinates = {'untouched_top': (0.13, 0.068, 0.384), 'rubbed_lip': (-0.18, -0.28, 0.325)}
        patches = {key: world_to_camera_view(scene, camera, Vector(point))[:2] for key, point in coordinates.items()}
        for name, base, tint, wear in [
            ('washed_out', PALE, (1, 1, 1, 1), 0.0),
            ('intact_green', GREEN, (0.26, 0.42, 0.28, 1), 0.0),
            ('rubbed_green', GREEN, (0.26, 0.42, 0.28, 1), -0.80),
        ]:
            shader.inputs['Base Color'].default_value = base
            shader.inputs['Sheen Tint'].default_value = tint
            attenuation.inputs[1].default_value = wear
            attenuation.inputs[2].default_value = 0.90
            path = output / f'{name}.png'
            scene.render.filepath = str(path)
            with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
                bpy.ops.render.render(scene=scene.name, write_still=True)
            cases[name] = dict(base_rgba=base, sheen_tint=tint, local_attenuation=wear,
                               patches={key: center_rgb(path, *uv) for key, uv in patches.items()})
        scene_name, pad_name = scene.name, pad.name
        mask_values = [value.value for value in pad.data.attributes['rubbed_nap'].data]
        bpy.ops.wm.save_as_mainfile(filepath=str(output / 'velvet_wear.blend'), copy=True)
        graph = pad.data.materials[0].node_tree
        emit = graph.nodes.new('ShaderNodeEmission')
        graph.links.new(attenuation.inputs[0].links[0].from_socket, emit.inputs['Color'])
        graph.links.new(emit.outputs[0], graph.nodes.get('Material Output').inputs['Surface'])
        mask_path = output / 'mask_diagnostic.png'
        scene.render.filepath = str(mask_path)
        with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
            bpy.ops.render.render(scene=scene.name, write_still=True)
        mask_patches = {key: center_rgb(mask_path, *uv) for key, uv in patches.items()}
    bpy.ops.wm.open_mainfile(filepath=str(output / 'velvet_wear.blend'))
    pad = bpy.data.scenes[scene_name].objects[pad_name]
    assert [value.value for value in pad.data.attributes['rubbed_nap'].data] == mask_values
    reopened = pad.data.materials[0].node_tree.nodes.get('Principled BSDF')
    assert all(abs(a-b) < 1e-6 for a, b in zip(reopened.inputs['Base Color'].default_value, GREEN))
    assert reopened.inputs['Sheen Weight'].is_linked
    payload = dict(version=bpy.app.version_string, engine='CYCLES', resolution=[640, 480], reopened=True,
                   patch_type='Fixed 7x7 pixel patches from loaded PNG, not material input values.',
                   patch_uv=patches, mask_range=[min(mask_values), max(mask_values)], cases=cases,
                   emissive_mask_patches=mask_patches)
    (output / 'observations.json').write_text(json.dumps(payload, indent=2), encoding='utf-8')


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
