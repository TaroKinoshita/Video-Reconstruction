"""Build the common editable blockout for the final lighthouse scene."""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def box(name, xyz, dimensions):
    bpy.ops.mesh.primitive_cube_add(size=1, location=xyz)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return obj


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def main(output):
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    box('Floor', (0, 0, -.10), (6.6, 6, .20))
    box('Left wall', (-3.20, .2, 1.65), (.18, 5.7, 3.3))
    box('Right wall', (3.20, .2, 1.65), (.18, 5.7, 3.3))
    # Four separate pieces leave an actual opening for the future glazing.
    box('Window wall left', (-2.45, 2.85, 1.65), (1.60, .18, 3.3))
    box('Window wall right', (2.05, 2.85, 1.65), (2.30, .18, 3.3))
    box('Window wall below', (-.375, 2.85, .56), (2.55, .18, 1.12))
    box('Window wall above', (-.375, 2.85, 3.06), (2.55, .18, .48))
    box('Cabinet placeholder', (-.95, 1.62, .51), (2.45, .90, 1.02))
    box('Drawer placeholder', (-.95, 1.14, .87), (2.26, .08, .23))
    box('Radio placeholder', (-1.52, 1.72, 1.22), (.65, .34, .40))
    box('Closed service panel placeholder', (-1.52, 1.535, 1.22), (.60, .03, .32))
    box('Work light base placeholder', (.96, 1.55, .88), (.27, .27, .06))
    box('Work light stem placeholder', (.96, 1.55, 1.10), (.045, .045, .42))
    box('Work light shade placeholder', (.96, 1.55, 1.36), (.40, .40, .18))
    box('Right bench placeholder', (1.68, 1.68, .43), (1.76, .78, .86))
    box('Exterior water level', (-12, 31, -.82), (64, 56, .10))
    for i, (x, y, z) in enumerate([(-2.2, 5.6, -.35), (.9, 7.7, -.40), (2.7, 10.1, -.43)]):
        box(f'Rock depth marker {i + 1}', (x, y, z), (1.9, 1.4, .58))

    vertices = [(x, y, z) for y, z in [(1.26, 1.04), (1.17, 1.04), (1.13, .99), (1.12, .68)]
                for x in (-.38, .32)]
    mesh = bpy.data.meshes.new('Drape extent')
    mesh.from_pydata(vertices, [], [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(3)])
    cloth = bpy.data.objects.new('Canvas placeholder', mesh)
    scene.collection.objects.link(cloth)

    bpy.ops.object.camera_add(location=(2.65, -4.55, 2.38))
    camera = bpy.context.object
    camera.name = 'Shared camera'
    camera.data.lens = 35
    aim(camera, (-.30, 1.65, 1.44))
    scene.camera = camera
    bpy.ops.object.light_add(type='AREA', location=(.2, -1.6, 3))
    light = bpy.context.object
    light.name = 'Neutral starter area light'
    light.data.energy = 500
    light.data.shape = 'DISK'
    light.data.size = 3
    aim(light, (-.3, 1.3, 1))
    scene.world = bpy.data.worlds.new('Neutral starter world')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = .35
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 32
    scene.render.resolution_x, scene.render.resolution_y = 960, 540
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    scene.render.filepath = '//delivery.png'
    scene.render.fps = 24
    scene.frame_start, scene.frame_end = 1, 72
    scene.render.film_transparent = False
    bpy.ops.wm.save_as_mainfile(filepath=str(output / 'starter.blend'))
    record = dict(runtime=bpy.app.version_string, objects=len(scene.objects), camera=camera.name,
                  resolution=[960, 540], samples=32, fps=24, frames=[1, 72], units='metres')
    (output / 'starter.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
    scene.cycles.samples = 8
    scene.render.resolution_percentage = 60
    scene.render.filepath = str(output / 'starter_preview.png')
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
