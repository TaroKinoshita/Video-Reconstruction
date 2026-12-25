"""Compare fan-rib relief depth on the same curved furniture knee."""

import json
import sys
from math import cos, dist, pi, sin, sqrt
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vrecon.scene.manual_armrest_throw import aim
from vrecon.scene.manual_claw_surface_contact import shaft
from vrecon.scene.manual_layout import LayoutScene, update


RIBS = 7
ANGULAR_SEGMENTS = 112
RADIAL_SEGMENTS = 20
MAX_RELIEF = 0.008


def build_shell(layout, material):
    vertices, displacement = [], []
    for row in range(RADIAL_SEGMENTS+1):
        v = row/RADIAL_SEGMENTS
        for col in range(ANGULAR_SEGMENTS+1):
            u = col/ANGULAR_SEGMENTS
            angle = 2.64*(u-0.5)
            profile = (0.5+0.5*cos(2*pi*RIBS*u))**1.5
            radial = 0.014+v*(0.206+0.007*profile)
            z = 0.58+radial*cos(angle)
            t = (z-0.405)/0.54
            radius = 0.065+0.067*t*t
            center_x = -0.037*sin(2*pi*t)+0.05*t
            local = 0.85*(radial/0.227)*sin(angle)/sin(1.32)
            x = center_x+radius*local
            shaft_front = 0.035*t-0.77*radius*sqrt(1-local*local)
            # Low rounded backing, plus a tapered editable profile above it.
            backing = 0.0026+0.008*sin(pi*v)**0.8
            vertices.append((x, shaft_front-backing, z))
            displacement.append(MAX_RELIEF*profile*(0.35*v+0.65*sin(pi*v)))
    stride = ANGULAR_SEGMENTS+1
    faces = [(j*stride+k, j*stride+k+1, (j+1)*stride+k+1, (j+1)*stride+k)
             for j in range(RADIAL_SEGMENTS) for k in range(ANGULAR_SEGMENTS)]
    shell = layout.mesh('ScallopRelief', vertices, faces, material)
    for face in shell.data.polygons:
        face.use_smooth = True
    shell.shape_key_add(name='Basis')
    ribs = shell.shape_key_add(name='Fan Rib Depth')
    for point, height in zip(ribs.data, displacement):
        point.co.y -= height
    thickness = shell.modifiers.new('Relief Backing', 'SOLIDIFY')
    thickness.thickness = 0.014
    thickness.offset = -1
    return shell, ribs, displacement


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    observations = {}
    with LayoutScene() as layout:
        scene = layout.scene
        walnut = layout.material('Warm Walnut', (0.19, 0.078, 0.033))
        walnut.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value = 0.49
        shaft(layout, walnut)
        shell, ribs, displacement = build_shell(layout, walnut)
        backdrop = layout.box('Backdrop', (8, 0.16, 5), layout.material('Backdrop', (0.13, 0.115, 0.097)))
        backdrop.location = (0, 0.44, -1.5)
        lens = layout.data('cameras', 'OrnamentCamera')
        lens.type, lens.ortho_scale = 'ORTHO', 0.99
        camera = layout.obj('OrnamentCamera', lens)
        camera.location = (0.25, -2.25, 0.91)
        aim(camera, (0.012, 0, 0.677))
        scene.camera = camera
        key = layout.data('lights', 'RakingArea', 'AREA')
        key.energy, key.size = 46, 0.48
        lamp = layout.obj('RakingArea', key)
        lamp.location = (-0.69, -0.59, 1.12)
        aim(lamp, (0, 0, 0.71))
        scene.world = layout.data('worlds', 'OrnamentFill')
        scene.world.use_nodes = True
        scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = 0.22
        scene.render.engine = 'CYCLES'
        scene.cycles.device, scene.cycles.samples = 'CPU', 36
        scene.cycles.use_denoising = True
        scene.render.threads_mode, scene.render.threads = 'FIXED', 6
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 640, 480, 100
        scene.render.image_settings.file_format = 'PNG'
        scene.view_settings.view_transform = 'AgX'
        update(layout)
        basis = [vertex.co.copy() for vertex in shell.data.vertices]
        uv = [world_to_camera_view(scene, camera, shell.matrix_world @ point) for point in basis]
        footprint = [(max(p.x for p in uv)-min(p.x for p in uv))*640,
                     (max(p.y for p in uv)-min(p.y for p in uv))*480]
        for name, strength in [('no_ribs', 0), ('shallow_ribs', 0.125), ('deep_ribs', 1)]:
            ribs.value = strength
            update(layout)
            with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
                evaluated = shell.evaluated_get(bpy.context.evaluated_depsgraph_get())
                positions = [evaluated.data.vertices[i].co.copy() for i in range(len(basis))]
                error = max(abs(dist(a, b)-depth*strength) for a,b,depth in zip(basis, positions, displacement))
                assert error < 1e-6
                observations[name] = dict(shape_key=strength,
                    evaluated_max_displacement_m=max(dist(a,b) for a,b in zip(basis, positions)),
                    maximum_measurement_error_m=error)
                scene.render.filepath = str(output / f'{name}.png')
                bpy.ops.render.render(scene=scene.name, write_still=True)
        scene_name, shell_name = scene.name, shell.name
        bpy.ops.wm.save_as_mainfile(filepath=str(output / 'shell_relief.blend'), copy=True)
    bpy.ops.wm.open_mainfile(filepath=str(output / 'shell_relief.blend'))
    reopened = bpy.data.scenes[scene_name].objects[shell_name]
    key = reopened.data.shape_keys.key_blocks['Fan Rib Depth']
    assert key.value == 1 and len(key.data) == len(basis)
    assert max(abs(dist(point.co, base)-depth) for point,base,depth in zip(key.data,basis,displacement)) < 1e-6
    (output / 'observations.json').write_text(json.dumps(dict(version=bpy.app.version_string,
        engine='CYCLES', resolution=[640, 480], surface_projected_footprint_px=footprint,
        reopened=True, ribs=RIBS, cases=observations), indent=2), encoding='utf-8')


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
