"""Verify per-book dye and localized wear on an editable linked bookshelf."""

import json
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vrecon.scene.manual_armrest_throw import aim
from vrecon.scene.manual_bookshelf import book_prototype, put_book
from vrecon.scene.manual_layout import LayoutScene, update
from vrecon.scene.manual_painted_metal_wear import center_rgb


PALE = (0.57, 0.53, 0.44, 1)
PALETTE = [
    (0.20, 0.026, 0.022), (0.026, 0.052, 0.18), (0.024, 0.122, 0.041),
    (0.28, 0.125, 0.018), (0.105, 0.033, 0.10), (0.03, 0.115, 0.13),
]


def cover_shader(layout):
    cover = layout.material('Shared Bookbinding', PALE[:3])
    graph = cover.node_tree
    shader = graph.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = 0.62
    shader.inputs['Sheen Weight'].default_value = 0.12
    info = graph.nodes.new('ShaderNodeObjectInfo')
    coords = graph.nodes.new('ShaderNodeTexCoord')
    separate = graph.nodes.new('ShaderNodeSeparateXYZ')
    graph.links.new(coords.outputs['Generated'], separate.inputs[0])

    def math(operation, label, *inputs):
        node = graph.nodes.new('ShaderNodeMath')
        node.operation = operation
        node.label = label
        for socket, value in zip(node.inputs, inputs):
            if isinstance(value, bpy.types.NodeSocket):
                graph.links.new(value, socket)
            else:
                socket.default_value = value
        return node.outputs[0]

    def edge(axis):
        folded = math('PINGPONG', f'{axis} normalized edge', separate.outputs[axis], 0.5)
        return math('MULTIPLY_ADD', f'{axis} bilateral proximity', folded, -2, 1)

    corners = math('MULTIPLY', 'Only near two intersecting edges', edge('X'), edge('Z'))
    ramp = graph.nodes.new('ShaderNodeMapRange')
    ramp.interpolation_type = 'SMOOTHERSTEP'
    ramp.clamp = True
    graph.links.new(corners, ramp.inputs['Value'])
    ramp.inputs['From Min'].default_value = 0.68
    ramp.inputs['From Max'].default_value = 0.97
    noise = graph.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 17
    noise.inputs['Detail'].default_value = 2
    graph.links.new(coords.outputs['Generated'], noise.inputs['Vector'])
    grain = math('MULTIPLY_ADD', 'Modulate scuffs with grain', noise.outputs['Fac'], 0.75, 0.25)
    mask = math('MULTIPLY', 'Localized contact wear', ramp.outputs['Result'], grain)
    gate = graph.nodes.new('ShaderNodeMath')
    gate.operation = 'MULTIPLY'
    gate.label = 'Wear amount'
    graph.links.new(mask, gate.inputs[0])
    mix = graph.nodes.new('ShaderNodeMixRGB')
    mix.label = 'Object dye to exposed fiber'
    mix.inputs[2].default_value = (0.39, 0.221, 0.11, 1)
    graph.links.new(gate.outputs[0], mix.inputs[0])
    graph.links.new(info.outputs['Color'], mix.inputs[1])
    for node, position in zip((info, coords, separate, ramp, noise, gate, mix, shader),
                              ((-510, 400), (-1290, -180), (-1080, -180), (-400, 40),
                               (-1080, -450), (-330, -330), (-80, 260), (160, 260))):
        node.location = position
    # Arrange the secondary arithmetic by dependency so the saved graph is readable.
    secondary = [node for node in graph.nodes if node.type == 'MATH' and node != gate]
    for node, position in zip(secondary, ((-890, 80), (-690, 80), (-890, -100), (-690, -100),
                                          (-515, -130), (-820, -450), (-560, -360))):
        node.location = position
    return cover, shader, mix, gate


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    cases = {}
    with LayoutScene() as layout:
        scene = layout.scene
        cover, shader, mixer, gate = cover_shader(layout)
        paper = layout.material('Uncoated Page Edges', (0.56, 0.46, 0.31))
        stock = [(0.064, 0.19, 0.246), (0.078, 0.20, 0.274), (0.091, 0.215, 0.30)]
        meshes = [book_prototype(f'HardbackStock{i}', size, cover, paper) for i, size in enumerate(stock)]
        layout.owned['meshes'].extend(meshes)
        cursor = -0.29
        books = []
        gilt = layout.material('Tarnished Gilt', (0.48, 0.29, 0.094))
        for i, (color, index) in enumerate(zip(PALETTE, (0, 1, 2, 0, 2, 1))):
            width, depth, height = stock[index]
            book = put_book(scene, meshes[index], f'Binding{i+1}', cursor+width/2, 0, 0.077, color)
            layout.owned['objects'].append(book)
            roundover = book.modifiers.new('BindingRoundover', 'BEVEL')
            roundover.width, roundover.segments = 0.0015, 3
            books.append((book, width, depth, height))
            for z in (height*0.17, height*0.74, height*0.79):
                rule = layout.box('GiltRule', (width*0.73, 0.0007, 0.0025), gilt)
                rule.parent = book
                rule.location = (0, -depth/2-0.0004, z)
            cursor += width + 0.008
        wood = layout.material('Dark Wood', (0.11, 0.054, 0.029))
        shelf = layout.box('Shelf', (1.22, 0.48, 0.077), wood)
        back = layout.box('Recess', (1.4, 0.05, 0.74), layout.material('Shelf Back', (0.105, 0.082, 0.057)))
        back.location = (0, 0.208, -0.09)
        lens = layout.data('cameras', 'ShelfCamera')
        lens.type, lens.ortho_scale = 'ORTHO', 0.87
        camera = layout.obj('ShelfCamera', lens)
        camera.location = (0.225, -1.60, 0.59)
        aim(camera, (-0.035, 0, 0.22))
        scene.camera = camera
        key = layout.data('lights', 'SoftShelfKey', 'AREA')
        key.energy, key.size = 46, 0.85
        lamp = layout.obj('SoftShelfKey', key)
        lamp.location = (-0.4, -0.95, 1.25)
        aim(lamp, (0, 0, 0.21))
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
        update(layout)
        projections = {}
        for book, width, depth, height in books:
            points = {'center': (0, -depth/2, height*0.48),
                      'near_corner': (-width*0.38, -depth/2, height*0.94)}
            projections[book.name] = {label: world_to_camera_view(scene, camera, book.matrix_world @ Vector(local))[:2]
                                      for label, local in points.items()}
        for name, strength in [('missing_dye_link', None), ('intact_dye', 0), ('localized_scuff', 0.70)]:
            if strength is not None:
                gate.inputs[1].default_value = strength
                cover.node_tree.links.new(mixer.outputs[0], shader.inputs['Base Color'])
            path = output / f'{name}.png'
            scene.render.filepath = str(path)
            with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
                bpy.ops.render.render(scene=scene.name, write_still=True)
            cases[name] = dict(wear_amount=strength, patches={
                book: {label: center_rgb(path, *uv) for label, uv in regions.items()}
                for book, regions in projections.items()})
        scene_name = scene.name
        book_names = [book.name for book, _, _, _ in books]
        bpy.ops.wm.save_as_mainfile(filepath=str(output / 'bookbinding_wear.blend'), copy=True)
    bpy.ops.wm.open_mainfile(filepath=str(output / 'bookbinding_wear.blend'))
    books = [bpy.data.scenes[scene_name].objects[name] for name in book_names]
    mesh_count = len({book.data for book in books})
    assert mesh_count == 3 and len({tuple(book.color) for book in books}) == 6
    assert len({book.data.materials[0] for book in books}) == 1
    assert all(book.data.materials[0].node_tree.nodes.get('Principled BSDF').inputs['Base Color'].is_linked for book in books)
    data = dict(version=bpy.app.version_string, engine='CYCLES', resolution=[640, 480],
                reopened=True, book_count=len(books), mesh_count=mesh_count, shared_cover_material=True,
                palette_rgb=PALETTE, patch_uv=projections, cases=cases)
    (output / 'observations.json').write_text(json.dumps(data, indent=2), encoding='utf-8')


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
