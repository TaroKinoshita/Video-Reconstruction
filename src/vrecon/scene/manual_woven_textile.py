"""Fixed-camera comparison of a procedural woven textile and a muted control."""

import json
import sys
from math import cos, sin, tau
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vrecon.scene.manual_armrest_throw import aim
from vrecon.scene.manual_construction import ResearchScene


YARN_PITCH = 0.0032


def textile_material(yarn_pitch=YARN_PITCH):
    material = bpy.data.materials.new('Woven throw')
    material.use_nodes = True
    tree = material.node_tree

    def wire(value, socket):
        if isinstance(value, (float, int, tuple)):
            socket.default_value = value
        else:
            tree.links.new(value, socket)

    def math(operation, first, second=0):
        node = tree.nodes.new('ShaderNodeMath')
        node.operation = operation
        wire(first, node.inputs[0])
        wire(second, node.inputs[1])
        return node.outputs[0]

    def mix(factor, first, second):
        node = tree.nodes.new('ShaderNodeMixRGB')
        for value, socket in zip((factor, first, second), node.inputs):
            wire(value, socket)
        return node.outputs[0]

    uv = tree.nodes.new('ShaderNodeUVMap')
    uv.uv_map = 'Rest meters'
    axes = tree.nodes.new('ShaderNodeSeparateXYZ')
    wire(uv.outputs[0], axes.inputs[0])
    u, v = axes.outputs[:2]
    warp = math('ABSOLUTE', math('COSINE', math('MULTIPLY', u, tau / (2 * yarn_pitch))))
    weft = math('ABSOLUTE', math('COSINE', math('MULTIPLY', v, tau / (2 * yarn_pitch))))
    parity = math('MODULO', math('ADD', math('FLOOR', math('ADD', math('DIVIDE', u, yarn_pitch), .5)),
                                 math('FLOOR', math('ADD', math('DIVIDE', v, yarn_pitch), .5))), 2)
    height = math('MAXIMUM', math('MULTIPLY', warp, math('SUBTRACT', 1, math('MULTIPLY', parity, .45))),
                  math('MULTIPLY', weft, math('ADD', .55, math('MULTIPLY', parity, .45))))
    stripes = math('LESS_THAN', math('FRACT', math('DIVIDE', u, .075)), .26)
    cross = math('LESS_THAN', math('FRACT', math('DIVIDE', v, .12)), .16)
    pattern = math('MAXIMUM', stripes, math('MULTIPLY', cross, .65))
    palette = mix(pattern, (.23, .125, .065, 1), (.012, .038, .064, 1))
    yarn = mix(math('MULTIPLY', height, .10), palette, (.35, .24, .15, 1))
    muted = tree.nodes.new('ShaderNodeMixRGB')
    muted.inputs[1].default_value = (.20, .17, .14, 1)
    wire(yarn, muted.inputs[2])
    bump = tree.nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value = yarn_pitch * .13
    wire(height, bump.inputs['Height'])
    shader = tree.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = .76
    shader.inputs['Sheen Weight'].default_value = .19
    wire(muted.outputs[0], shader.inputs['Base Color'])
    wire(bump.outputs[0], shader.inputs['Normal'])
    return material, muted, bump


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    with ResearchScene() as layout:
        scene = layout.scene
        material, muted, bump = textile_material()
        n = 48
        vertices = []
        for row in range(n + 1):
            for col in range(n + 1):
                u, v = col / n * .57, row / n * .43
                vertices.append((u - .285, v - .215, .035 + .015 * cos(u * 39 + v * 7) + .009 * sin(v * 27)))
        faces = [(a, a + 1, a + n + 2, a + n + 1)
                 for row in range(n) for col in range(n) for a in [row * (n + 1) + col]]
        cloth = layout.mesh('Throw swatch', vertices, faces, material)
        uv = cloth.data.uv_layers.new(name='Rest meters')
        for polygon in cloth.data.polygons:
            polygon.use_smooth = True
        for loop in cloth.data.loops:
            x, y, _ = vertices[loop.vertex_index]
            uv.data[loop.index].uv = (x + .285, y + .215)
        table = layout.box('Neutral support', (3, 3, .04), layout.material('Grey', (.13, .13, .13)))
        table.location.z = -.045
        camera_data = layout.data('cameras', 'Fixed orthographic camera')
        camera_data.type, camera_data.ortho_scale = 'ORTHO', .70
        camera = layout.obj('Fixed camera', camera_data)
        camera.location = (.12, -.46, .74)
        aim(camera, (0, 0, .04))
        scene.camera = camera
        lamp_data = layout.data('lights', 'Neutral area', 'AREA')
        lamp_data.energy, lamp_data.size = 32, .50
        lamp = layout.obj('Neutral area', lamp_data)
        lamp.location = (-.42, -.14, .72)
        aim(lamp, (0, 0, 0))
        scene.world = layout.data('worlds', 'Neutral fill')
        scene.world.use_nodes = True
        scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = .28
        scene.render.engine = 'CYCLES'
        scene.cycles.device, scene.cycles.samples = 'CPU', 24
        scene.cycles.use_denoising = True
        scene.render.threads_mode, scene.render.threads = 'FIXED', 6
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 640, 480, 100
        scene.render.image_settings.file_format = 'PNG'
        scene.view_settings.view_transform = 'AgX'
        for label, colour_weight, strength in [('muted_flat', .18, 0), ('contrast_flat', 1, 0), ('woven', 1, .34)]:
            muted.inputs[0].default_value = colour_weight
            bump.inputs['Strength'].default_value = strength
            scene.render.filepath = str(output / f'{label}.png')
            with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
                bpy.ops.render.render(scene=scene.name, write_still=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(output / 'woven_textile.blend'), copy=True)
    (output / 'fixture.json').write_text(json.dumps(dict(blender=bpy.app.version_string,
        engine='CYCLES', resolution=[640, 480], swatch_m=[.57, .43], ortho_width_m=.70,
        yarn_pitch_m=YARN_PITCH, bump_distance_m=YARN_PITCH * .13, bump_strength=.34,
        controls=['muted_flat', 'contrast_flat', 'woven']), indent=2), encoding='utf-8')


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
