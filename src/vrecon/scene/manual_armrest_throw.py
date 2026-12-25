"""Matched 640-pixel controls for a simulated throw over a rounded arm."""

import json
import sys
from math import dist
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vrecon.scene.manual_drape import advance, build, freeze, sample
from vrecon.scene.manual_layout import LayoutScene, update


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    observations = {}
    for mode in ('flat', 'no_collision', 'contact'):
        with LayoutScene() as layout:
            scene = layout.scene
            n, end = 28, 72
            cloth, solver, _, _ = build(layout, n=n, end=end, table=False, collision=mode == 'contact')
            anchors = []
            for i, vertex in enumerate(cloth.data.vertices):
                row, col = divmod(i, n + 1)
                u, v = col / n, row / n
                vertex.co = (-0.09 + 0.78*u, -0.37 + 0.74*v, 0.88 + 0.015*u*(v-0.5))
                if col == 0:
                    anchors.append(i)
            pins = cloth.vertex_groups.new(name='InboardEdge')
            pins.add(anchors, 1, 'REPLACE')
            solver.settings.vertex_group_mass = pins.name
            solver.settings.mass = 0.012
            solver.settings.bending_stiffness = 0.08
            solver.collision_settings.use_self_collision = True
            solver.collision_settings.self_distance_min = 0.006
            fabric = cloth.data.materials[0].node_tree.nodes.get('Principled BSDF')
            fabric.inputs['Base Color'].default_value = (0.32, 0.075, 0.035, 1)

            upholstery = layout.material('Upholstery', (0.15, 0.18, 0.135))
            arm = layout.box('RoundedArm', (0.34, 1.04, 0.32), upholstery)
            arm.location.z = 0.51
            bevel = arm.modifiers.new('ArmCornerRadius', 'BEVEL')
            bevel.width, bevel.segments = 0.12, 6
            arm.modifiers.new('ArmCollider', 'COLLISION')
            arm.collision.thickness_outer = 0.007
            arm.collision.cloth_friction = 12
            seat = layout.box('Seat', (0.69, 0.91, 0.18), upholstery)
            seat.location = (-0.43, 0, 0.37)
            seat_bevel = seat.modifiers.new('SeatCornerRadius', 'BEVEL')
            seat_bevel.width, seat_bevel.segments = 0.07, 4
            post = layout.box('ArmSupport', (0.13, 0.78, 0.56), layout.material('Walnut', (0.15, 0.065, 0.032)))
            floor = layout.box('Floor', (200, 200, 0.05), layout.material('Floor', (0.23, 0.20, 0.17)))
            floor.location.z = -0.04

            update(layout)
            frame = 1 if mode == 'flat' else end
            poses = advance(layout, cloth, frame)
            frozen = freeze(layout, cloth)
            frozen.name = 'EditableThrow'
            cloth.hide_render = True
            cloth.hide_set(True, view_layer=scene.view_layers[0])
            smooth = frozen.modifiers.new('FinishSubdivision', 'SUBSURF')
            smooth.levels = smooth.render_levels = 1
            thick = frozen.modifiers.new('FinishThickness', 'SOLIDIFY')
            thick.thickness = 0.003
            thick.offset = 0

            camera_data = layout.data('cameras', 'ThrowView')
            camera_data.type, camera_data.ortho_scale = 'ORTHO', 3.28
            camera = layout.obj('ThrowView', camera_data)
            camera.location = (2.1, -3.2, 1.75)
            aim(camera, (-0.05, 0, 0.54))
            scene.camera = camera
            light_data = layout.data('lights', 'Softbox', 'AREA')
            light_data.energy, light_data.size = 410, 2.0
            light = layout.obj('Softbox', light_data)
            light.location = (-1.6, -2.3, 3.0)
            aim(light, (0, 0, 0.6))
            scene.world = layout.data('worlds', 'ThrowWorld')
            scene.world.use_nodes = True
            scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = 0.25
            scene.render.engine = 'CYCLES'
            scene.cycles.device, scene.cycles.samples = 'CPU', 24
            scene.cycles.use_denoising = True
            scene.render.threads_mode, scene.render.threads = 'FIXED', 6
            scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 640, 480, 100
            scene.render.image_settings.file_format = 'PNG'
            scene.view_settings.view_transform = 'AgX'
            scene.render.filepath = str(output / f'{mode}.png')

            points = poses[str(frame)]
            center = points[len(points)//2]
            free_edge = [points[i] for i in range(n, len(points), n+1)]
            crossed_arm_core = sum(abs(x) < 0.05 and abs(y) < 0.39 and 0.53 < z < 0.82 for x, y, z in points)
            pin_drift = max(dist(points[i], poses['1'][i]) for i in anchors)
            freeze_error = max(dist(frozen.matrix_world @ v.co, p) for v, p in zip(frozen.data.vertices, points))
            assert pin_drift < 1e-4 and freeze_error < 1e-6
            observations[mode] = dict(frame=frame, pin_drift_m=pin_drift, center=list(center),
                min_free_edge_z_m=min(p[2] for p in free_edge), arm_core_vertices=crossed_arm_core,
                frozen_max_error_m=freeze_error, vertices=len(points))
            with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
                bpy.ops.render.render(scene=scene.name, write_still=True)
            if mode == 'contact':
                scene_name = scene.name
                saved_points = [tuple(v.co) for v in frozen.data.vertices]
                bpy.ops.wm.save_as_mainfile(filepath=str(output / 'armrest_throw.blend'), copy=True)
    bpy.ops.wm.open_mainfile(filepath=str(output / 'armrest_throw.blend'))
    reopened = bpy.data.scenes[scene_name].objects['EditableThrow']
    assert [tuple(v.co) for v in reopened.data.vertices] == saved_points
    assert [m.type for m in reopened.modifiers] == ['SUBSURF', 'SOLIDIFY']
    (output / 'observations.json').write_text(json.dumps(dict(version=bpy.app.version_string,
        resolution=[640, 480], engine='CYCLES', reopened=True, cases=observations), indent=2), encoding='utf-8')


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
