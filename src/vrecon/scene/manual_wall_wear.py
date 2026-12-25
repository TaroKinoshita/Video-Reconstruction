"""Matched wall wear controls in Blender 5.2. Run in a disposable process."""
import json
import sys
from pathlib import Path

import bpy
import bmesh

sys.path.insert(0, str(Path(__file__).parent))
from manual_feedback_01 import area, box, camera, material, render, setup


def plaster():
    mat = material('Plaster', (.46, .39, .30), .79)
    tree = mat.node_tree

    def math(operation, a, b):
        node = tree.nodes.new('ShaderNodeMath')
        node.operation = operation
        for socket, value in zip(node.inputs, (a, b)):
            if isinstance(value, (float, int)):
                socket.default_value = value
            else:
                tree.links.new(value, socket)
        return node.outputs[0]

    coord = tree.nodes.new('ShaderNodeTexCoord').outputs['Object']
    xyz = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(coord, xyz.inputs['Vector'])
    # Wall origin is at mid-height. The lower edge is local Z=-1.2 m.
    height = math('ADD', xyz.outputs['Z'], 1.2)
    band = math('MAXIMUM', math('SUBTRACT', 1, math('DIVIDE', height, .55)), 0)
    noise = tree.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 5
    noise.inputs['Detail'].default_value = 2
    tree.links.new(coord, noise.inputs['Vector'])
    breakup = math('MINIMUM', math('MULTIPLY', noise.outputs['Factor'], 1.5), 1)
    mask = math('MULTIPLY', band, breakup)
    amount = tree.nodes.new('ShaderNodeAttribute')
    amount.attribute_type = 'OBJECT'
    amount.attribute_name = 'WearAmount'
    blend = tree.nodes.new('ShaderNodeMixRGB')
    blend.inputs[1].default_value = (.46, .39, .30, 1)
    blend.inputs[2].default_value = (.17, .124, .078, 1)
    tree.links.new(math('MULTIPLY', mask, amount.outputs['Factor']), blend.inputs[0])
    tree.links.new(blend.outputs[0], tree.nodes['Principled BSDF'].inputs['Base Color'])
    return mat


def main(output):
    output.mkdir(parents=True, exist_ok=True)
    scene = setup('WallWear')
    wall = box('PlasterWall', (3.8, .14, 2.4), (0, .3, 1.2), plaster())
    box('Floor', (4.4, 3.2, .08), (0, -1.08, -.04),
                material('FloorMaterial', (.18, .135, .09)))
    box('Skirting', (3.8, .032, .105), (0, .207, .055),
               material('PaintedTrim', (.31, .224, .143), .67))
    box('SwitchPlate', (.083, .014, .12), (.48, .222, 1.08),
                 material('SwitchPlastic', (.63, .59, .52), .44))
    box('Rocker', (.036, .01, .05), (.48, .21, 1.08),
                 material('RockerPlastic', (.52, .48, .41), .42))
    camera((1.3, -4.8, 1.9), (0, .2, 1.02), 3.5)
    area((-2.2, -2.7, 3.5), (0, .24, .8), 650, 2.5)
    records = []
    for wear, case in ((0, 'clean'), (.55, 'local_wear'), (1, 'heavy_wear')):
        wall['WearAmount'] = float(wear)
        wall.update_tag()
        bpy.context.view_layer.update()
        records.append(dict(render(scene, output, case), wear_amount=wear))
    wall['WearAmount'] = .55
    bpy.ops.wm.save_as_mainfile(filepath=str(output / 'wall_wear.blend'))
    bpy.ops.wm.open_mainfile(filepath=str(output / 'wall_wear.blend'))
    parts = {}
    for name in ('PlasterWall', 'Floor', 'Skirting', 'SwitchPlate', 'Rocker'):
        obj = bpy.data.objects[name]
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        parts[name] = dict(dimensions=list(obj.dimensions), mesh=obj.data.name,
                           nonmanifold_edges=sum(not edge.is_manifold for edge in bm.edges))
        bm.free()
    wall = bpy.data.objects['PlasterWall']
    attribute = next(node for node in wall.data.materials[0].node_tree.nodes if node.type == 'ATTRIBUTE')
    evidence = dict(records=records, parts=parts, reopened_wear_amount=wall['WearAmount'],
                    attribute_name=attribute.attribute_name, attribute_type=attribute.attribute_type,
                    mask_height_m=.55, saved_file_reopened=True)
    (output / 'observations.json').write_text(json.dumps(evidence, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
