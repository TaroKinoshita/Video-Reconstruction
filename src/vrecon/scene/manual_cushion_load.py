"""Use a controlled moving collider to set a compression pose on a cloth cushion."""

import json
import sys
from math import dist
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vrecon.scene.manual_armrest_throw import aim
from vrecon.scene.manual_cushion import build, metrics
from vrecon.scene.manual_drape import advance, freeze
from vrecon.scene.manual_layout import LayoutScene, update


END = 75
LOAD_HEIGHT = 0.135


def build_case(layout, mode):
    scene = layout.scene
    panel, solver, initial, pins = build(layout, 'pressure_on')
    assert initial['boundary_edges'] == initial['nonmanifold_edges'] == 0
    panel.location.z = 0.115
    scene.frame_end = END
    solver.point_cache.frame_end = END
    solver.settings.quality = 12
    solver.settings.air_damping = 3
    solver.settings.mass = 0.015
    solver.settings.uniform_pressure_force = 0.6
    solver.settings.pressure_factor = 0.10
    solver.collision_settings.use_collision = True
    solver.collision_settings.collision_quality = 8
    solver.collision_settings.distance_min = 0.004
    solver.collision_settings.use_self_collision = True
    solver.collision_settings.self_distance_min = 0.004
    cushion_fabric = panel.data.materials[0].node_tree.nodes.get('Principled BSDF')
    cushion_fabric.inputs['Base Color'].default_value = (0.12, 0.25, 0.20, 1)

    stand = layout.box('SeatBase', (0.86, 0.67, 0.044), layout.material('Oak Seat Base', (0.14, 0.071, 0.032)))
    stand.modifiers.new('SeatDeflection', 'COLLISION')
    stand.collision.thickness_outer = 0.003
    load = layout.box('RoundedLoadProxy', (0.36, 0.28, 0.11), layout.material('Load Proxy Clay', (0.31, 0.16, 0.075)))
    bevel = load.modifiers.new('RoundedLowerEdge', 'BEVEL')
    bevel.width, bevel.segments = 0.025, 5
    load_deflection = load.modifiers.new('LoadDeflection', 'COLLISION')
    load_deflection.show_viewport = load_deflection.show_render = mode != 'no_contact'
    load.collision.thickness_outer = 0.003
    load.location = (-0.065, -0.035, 0.32)
    load.keyframe_insert(data_path='location', frame=1)
    load.keyframe_insert(data_path='location', frame=20)
    if mode != 'rest':
        load.location.z = LOAD_HEIGHT
    load.keyframe_insert(data_path='location', frame=59)
    load.hide_render = mode == 'rest'
    scene.frame_set(1)
    update(layout)
    return panel, pins, load


def setup_view(layout):
    scene = layout.scene
    floor = layout.box('Floor', (40, 40, 0.055), layout.material('Floor', (0.17, 0.16, 0.145)))
    floor.location.z = -0.058
    lens = layout.data('cameras', 'SeatCamera')
    lens.type, lens.ortho_scale = 'ORTHO', 1.33
    camera = layout.obj('SeatCamera', lens)
    camera.location = (0.68, -1.92, 0.83)
    aim(camera, (0, 0, 0.123))
    scene.camera = camera
    light = layout.data('lights', 'Softbox', 'AREA')
    light.energy, light.size = 82, 0.98
    lamp = layout.obj('Softbox', light)
    lamp.location = (-0.87, -0.95, 1.47)
    aim(lamp, (0, 0, 0.11))
    scene.world = layout.data('worlds', 'SeatFill')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = 0.27
    scene.render.engine = 'CYCLES'
    scene.cycles.device, scene.cycles.samples = 'CPU', 36
    scene.cycles.use_denoising = True
    scene.render.threads_mode, scene.render.threads = 'FIXED', 6
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 640, 480, 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    cases = {}
    for mode in ('rest', 'no_contact', 'compressed'):
        with LayoutScene() as layout:
            scene = layout.scene
            panel, pins, load = build_case(layout, mode)
            setup_view(layout)
            samples = advance(layout, panel, END)
            pose = samples[str(END)]
            frozen = freeze(layout, panel)
            panel.hide_render = True
            panel.hide_set(True, view_layer=scene.view_layers[0])
            frozen.name = 'EditableCompressedCushion'
            smooth = frozen.modifiers.new('DisplaySubdivision', 'SUBSURF')
            smooth.levels = smooth.render_levels = 1
            # Measured rectangular region is strictly inside the proxy's rounded footprint.
            core = [p for p in pose if abs(p[0]-load.location.x) < 0.112 and abs(p[1]-load.location.y) < 0.076]
            assert core
            intrusions = sum(load.location.z+0.001 < p[2] < load.location.z+0.109 for p in core)
            freeze_error = max(dist(frozen.matrix_world @ v.co, p) for v,p in zip(frozen.data.vertices, pose))
            assert freeze_error < 1e-6
            cases[mode] = dict(frame=END, proxy_bottom_m=load.location.z, central_max_z_m=max(p[2] for p in core),
                proxy_core_vertex_count=len(core), sampled_proxy_intrusions=intrusions, frozen_error_m=freeze_error,
                geometry=metrics(panel, pose, samples['1'], pins))
            scene.render.filepath = str(output / f'{mode}.png')
            with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
                bpy.ops.render.render(scene=scene.name, write_still=True)
            if mode == 'compressed':
                scene_name = scene.name
                saved_points = [tuple(v.co) for v in frozen.data.vertices]
                bpy.ops.wm.save_as_mainfile(filepath=str(output / 'cushion_load.blend'), copy=True)
    bpy.ops.wm.open_mainfile(filepath=str(output / 'cushion_load.blend'))
    reopened = bpy.data.scenes[scene_name].objects['EditableCompressedCushion']
    assert [tuple(v.co) for v in reopened.data.vertices] == saved_points
    assert [m.type for m in reopened.modifiers] == ['SUBSURF']
    (output / 'observations.json').write_text(json.dumps(dict(version=bpy.app.version_string,
        resolution=[640, 480], engine='CYCLES', reopened=True, cases=cases), indent=2), encoding='utf-8')


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
