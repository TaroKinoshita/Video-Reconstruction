"""Verify four card checkers on corresponding Blender fixtures and broken controls."""

import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vrecon.scene import (
    check_circular_trim_end_clearance as trim,
    check_painted_metal_edge_chips as paint,
    check_tablecloth_drape as drape,
    check_through_cut_motor_vents as vents,
)
from vrecon.scene.manual_arc_trim_clearance import HEAD_DIAMETER
from vrecon.scene.manual_drape import advance, build, freeze
from vrecon.scene.manual_layout import LayoutScene, update
from vrecon.scene.manual_recessed_vents import FACE_Y, PITCH, VENT_COUNT


def open_scene(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    for window in bpy.context.window_manager.windows:
        window.scene = next(scene for scene in bpy.data.scenes if scene.camera)
    return bpy.context.scene


def trim_cases(root):
    scene = open_scene(root / 'feedback_49/arc_trim_clearance.blend')
    heads = sorted((obj for obj in scene.objects if obj.name.startswith('Brass head')), key=lambda obj: obj.name)
    normal = (0, 1, 0)
    good = trim.check(heads, normal, HEAD_DIAMETER)
    heads[1].location = heads[0].location
    bpy.context.view_layer.update()
    return dict(fixture=good, broken=trim.check(heads, normal, HEAD_DIAMETER))


def vent_cases(root):
    scene = open_scene(root / 'feedback_42/recessed_vents.blend')
    plate, backing = (scene.objects['ManualResearch_' + name] for name in ('Motor Front Plate', 'Vent Baffle'))
    centres = [(0, FACE_Y, .165 + row * PITCH) for row in range(VENT_COUNT)]
    good = vents.check(scene, plate, backing, centres)
    plate.modifiers['Seven True Vents'].show_viewport = False
    bpy.context.view_layer.update()
    return dict(fixture=good, broken=vents.check(scene, plate, backing, centres))


def drape_cases(output):
    densities = []
    for count in (16, 24, 32):
        with LayoutScene() as layout:
            obj, mod, table, _ = build(layout, n=count, end=60)
            mod.settings.mass = .03 * 17**2 / (count + 1)**2
            edge_ratio = 16 / count
            mod.settings.bending_stiffness = .08 * edge_ratio**2
            mod.settings.tension_stiffness = mod.settings.compression_stiffness = 15 * edge_ratio
            for vertex in obj.data.vertices:
                vertex.co.z = .73
            pin = obj.vertex_groups.new(name='Fixture tabletop anchor')
            pin.add([vertex.index for vertex in obj.data.vertices
                     if max(abs(vertex.co.x), abs(vertex.co.y)) <= .28], 1, 'REPLACE')
            mod.settings.vertex_group_mass = pin.name
            mod.collision_settings.distance_min = .004
            table.collision.thickness_outer = .004
            update(layout)
            with bpy.context.temp_override(scene=layout.scene, view_layer=layout.scene.view_layers[0]):
                sides = ('x-', 'y-')
                broken = drape.check(obj, table, sides)
                advance(layout, obj, 60)
                frozen = freeze(layout, obj)
                result = drape.check(frozen, table, sides)
                if count == 16:
                    obj.hide_render = True
                    obj.hide_set(True, view_layer=layout.scene.view_layers[0])
                    bpy.ops.wm.save_as_mainfile(filepath=str(output / 'tablecloth_check.blend'), copy=True)
                densities.append(dict(quads_per_axis=count, edge_m=1.8/count,
                    mass_per_vertex=mod.settings.mass, tension=mod.settings.tension_stiffness,
                    bending=mod.settings.bending_stiffness, result=result))
    return dict(fixture=densities[0]['result'], broken=broken, density_sweep=densities)


def export_paint_masks(root, output):
    scene = open_scene(root / 'feedback_34/painted_metal.blend')
    housing = scene.objects['ManualResearch_MotorHousing']
    for obj in scene.objects:
        if obj != housing and obj.type == 'MESH':
            obj.hide_render = True
    scene.render.film_transparent = True
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.cycles.samples = 8
    scene.cycles.use_denoising = False
    groups = []
    for index, material in enumerate(housing.data.materials):
        node = next(n for n in material.node_tree.nodes if n.type == 'GROUP')
        groups.append(node)
        node.node_tree = node.node_tree.copy()
        tree = node.node_tree
        mix = next(n for n in tree.nodes if n.type == 'MIX_SHADER')
        actual_mask = mix.inputs[0].links[0].from_socket
        colour = tree.nodes.new('ShaderNodeCombineColor')
        tree.links.new(actual_mask, colour.inputs[0])
        colour.inputs[1].default_value = index
        colour.inputs[2].default_value = 1
        emission = tree.nodes.new('ShaderNodeEmission')
        tree.links.new(colour.outputs[0], emission.inputs[0])
        tree.links.new(emission.outputs[0], next(n for n in tree.nodes if n.type == 'GROUP_OUTPUT').inputs['Surface'])
    results = {}
    for label in ('fixture', 'broken'):
        if label == 'broken':
            for group in groups:
                group.inputs['Edge Band'].default_value = 1
                group.inputs['Threshold'].default_value = -.01
        mask = output / f'paint_mask_{label}.png'
        scene.render.filepath = str(mask)
        bpy.ops.render.render(write_still=True)
        results[label] = paint.check(mask)
    return results


def run(output):
    root = output.parent
    results = dict(through_cut_motor_vents=vent_cases(root),
                   circular_trim_end_clearance=trim_cases(root),
                   tablecloth_drape=drape_cases(output),
                   painted_metal_edge_chips=export_paint_masks(root, output))
    (output / 'checker_controls.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
    for name, result in results.items():
        assert (result['fixture']['status'], result['broken']['status']) == ('pass', 'fail'), (name, result)


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
