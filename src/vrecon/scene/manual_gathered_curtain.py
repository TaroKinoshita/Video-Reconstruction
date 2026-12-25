"""Gather a pinned cloth header and compare a held pose to an ungathered panel."""

import json
import sys
from math import dist, pi, sin
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vrecon.scene.manual_armrest_throw import aim
from vrecon.scene.manual_drape import advance, build, freeze
from vrecon.scene.manual_layout import LayoutScene, update


def build_panel(layout, gathered):
    n, end = 32, 90
    panel, solver, _, _ = build(layout, n=n, end=end, table=False)
    for i, vertex in enumerate(panel.data.vertices):
        j, k = divmod(i, n+1)
        u, v = k/n, j/n
        # A small offset breaks symmetry so the solver has a direction to buckle.
        depth = (0.012*sin(2*pi*4*u) + 0.006*sin(2*pi*7*u+v)) * (0.55+0.45*v)
        vertex.co = (2.12*(u-0.5), depth, 0.23+1.66*v)
    fabric = panel.data.materials[0].node_tree.nodes.get('Principled BSDF')
    fabric.inputs['Base Color'].default_value = (0.35, 0.095, 0.038, 1)
    fabric.inputs['Roughness'].default_value = 0.72
    group = panel.vertex_groups.new(name='HeaderPins')
    clip_material = layout.material('Header clip metal', (0.095, 0.065, 0.035))
    anchors = []
    for k in range(0, n+1, 4):
        index = n*(n+1)+k
        group.add([index], 1, 'REPLACE')
        control = layout.obj(f'HeaderPin{k//4:02d}', None)
        point = panel.data.vertices[index].co.copy()
        control.location = point
        update(layout)
        hook = panel.modifiers.new(control.name, 'HOOK')
        hook.object = control
        hook.matrix_inverse = control.matrix_world.inverted()
        hook.center = point
        hook.vertex_indices_set([index])
        panel.modifiers.move(len(panel.modifiers)-1, len(anchors))
        control.keyframe_insert(data_path='location', frame=1)
        if gathered:
            control.location.x *= 0.65
        control.keyframe_insert(data_path='location', frame=44)
        clip = layout.box(f'HeaderClip{k//4:02d}', (0.022, 0.036, 0.070), clip_material)
        clip.parent = control
        clip.location.z = -0.028
        anchors.append((index, list(control.location)))
    solver.settings.vertex_group_mass = group.name
    solver.settings.mass = 0.025
    solver.settings.air_damping = 4
    solver.settings.quality = 10
    solver.settings.bending_stiffness = 0.10
    solver.collision_settings.use_self_collision = True
    solver.collision_settings.self_distance_min = 0.007
    return panel, anchors, n, end


def scene_setup(layout):
    scene = layout.scene
    wall = layout.box('WallCollider', (3.4, 0.08, 2.4), layout.material('Warm plaster', (0.25, 0.22, 0.18)))
    wall.location.y = 0.27
    wall.modifiers.new('WallCollision', 'COLLISION')
    wall.collision.thickness_outer = 0.007
    rod = layout.box('HeaderRail', (2.26, 0.032, 0.04), layout.material('Bronze rail', (0.12, 0.075, 0.039)))
    rod.location.z = 1.905
    floor = layout.box('Floor', (40, 40, 0.05), layout.material('Floor', (0.21, 0.17, 0.13)))
    floor.location.z = -0.05
    camera_data = layout.data('cameras', 'CurtainCamera')
    camera_data.type, camera_data.ortho_scale = 'ORTHO', 3.48
    camera = layout.obj('CurtainCamera', camera_data)
    camera.location = (1.55, -4.7, 1.72)
    aim(camera, (0, 0, 1.02))
    scene.camera = camera
    lamp_data = layout.data('lights', 'RakingSoftbox', 'AREA')
    lamp_data.energy, lamp_data.size = 390, 1.55
    lamp = layout.obj('RakingSoftbox', lamp_data)
    lamp.location = (-1.9, -1.6, 2.7)
    aim(lamp, (0, 0, 1.05))
    scene.world = layout.data('worlds', 'CurtainFill')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = 0.21
    scene.render.engine = 'CYCLES'
    scene.cycles.device, scene.cycles.samples = 'CPU', 32
    scene.cycles.use_denoising = True
    scene.render.threads_mode, scene.render.threads = 'FIXED', 6
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 640, 480, 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    update(layout)
    return wall


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    cases = {}
    for name in ('flat_header', 'gathered_header'):
        gathered = name == 'gathered_header'
        with LayoutScene() as layout:
            scene = layout.scene
            wall = scene_setup(layout)
            panel, anchors, n, frame = build_panel(layout, gathered)
            pose = advance(layout, panel, frame)[str(frame)]
            frozen = freeze(layout, panel)
            frozen.name = 'EditableGatheredPanel'
            panel.hide_render = True
            panel.hide_set(True, view_layer=scene.view_layers[0])
            smooth = frozen.modifiers.new('DisplaySubdivision', 'SUBSURF')
            smooth.levels = smooth.render_levels = 1
            thickness = frozen.modifiers.new('DisplayThickness', 'SOLIDIFY')
            thickness.thickness = 0.0025
            thickness.offset = 0
            wall_front = wall.location.y - wall.dimensions.y/2
            middle = pose[(n//2)*(n+1):(n//2+1)*(n+1)]
            bottom = pose[:n+1]
            depth_span = max(v[1] for v in middle) - min(v[1] for v in middle)
            pin_error = max(dist(pose[index], target) for index, target in anchors)
            frozen_error = max(dist(frozen.matrix_world @ v.co, target) for v, target in zip(frozen.data.vertices, pose))
            assert pin_error < 0.001 and frozen_error < 1e-6
            cases[name] = dict(frame=frame, pin_count=len(anchors), pin_target_error_m=pin_error,
                pin_span_m=pose[anchors[-1][0]][0]-pose[anchors[0][0]][0],
                mid_row_depth_range_m=depth_span, minimum_floor_clearance_m=min(v[2] for v in bottom),
                sampled_vertices_beyond_wall_front=sum(p[1] >= wall_front for p in pose),
                minimum_wall_clearance_m=wall_front-max(p[1] for p in pose), frozen_error_m=frozen_error)
            scene.render.filepath = str(output / f'{name}.png')
            with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
                bpy.ops.render.render(scene=scene.name, write_still=True)
            if gathered:
                scene_name = scene.name
                saved_points = [tuple(v.co) for v in frozen.data.vertices]
                bpy.ops.wm.save_as_mainfile(filepath=str(output / 'gathered_curtain.blend'), copy=True)
    bpy.ops.wm.open_mainfile(filepath=str(output / 'gathered_curtain.blend'))
    reopened = bpy.data.scenes[scene_name].objects['EditableGatheredPanel']
    assert [tuple(v.co) for v in reopened.data.vertices] == saved_points
    assert [m.type for m in reopened.modifiers] == ['SUBSURF', 'SOLIDIFY']
    (output / 'observations.json').write_text(json.dumps(dict(version=bpy.app.version_string,
        resolution=[640, 480], engine='CYCLES', reopened=True, cases=cases), indent=2), encoding='utf-8')


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
