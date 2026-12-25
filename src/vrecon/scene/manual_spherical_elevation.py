"""Verify the bundled spherical assets and render a finial's latitude band."""

import json
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
from manual_feedback_01 import area, box, camera, material, mesh, setup


NAMES = ('Separate Spherical', 'Combine Spherical')


def load_assets(host):
    assets = Path(bpy.utils.system_resource('DATAFILES')) / 'assets' / 'nodes'
    path = assets / f'{host}_nodes_essentials.blend'
    with bpy.data.libraries.load(str(path), link=False, assets_only=True) as (source, target):
        assert all(name in source.node_groups for name in NAMES)
        target.node_groups = list(NAMES)
    return target.node_groups


def coordinates(tree, group, x):
    node = tree.nodes.new('GeometryNodeGroup' if tree.bl_idname == 'GeometryNodeTree' else 'ShaderNodeGroup')
    node.node_tree = group
    node.location = (x, 280)
    return node


def evaluate_vectors(separate, combine):
    probes = {'equator_x': (1, 0, 0), 'equator_y': (0, 1, 0),
              'upper': (1, 0, 1), 'lower': (1, 0, -1), 'pole_top': (0, 0, 1),
              'pole_bottom': (0, 0, -1), 'rear_quadrant': (-2, -3, 4)}
    obj = mesh('Spherical probe points', list(probes.values()), [], None)
    graph = bpy.data.node_groups.new('Spherical axis and round-trip checks', 'GeometryNodeTree')
    for direction in ('INPUT', 'OUTPUT'):
        graph.interface.new_socket(name='Geometry', in_out=direction, socket_type='NodeSocketGeometry')
    start = graph.nodes.new('NodeGroupInput')
    finish = graph.nodes.new('NodeGroupOutput')
    splitter = coordinates(graph, separate, -390)
    builder = coordinates(graph, combine, -160)
    position = graph.nodes.new('GeometryNodeInputPosition')
    position.location = (-600, 280)
    start.location, finish.location = (-620, -40), (1050, -40)
    graph.links.new(position.outputs['Position'], splitter.inputs['Vector'])
    geometry = start.outputs['Geometry']
    for name in ('R', 'Phi', 'Theta'):
        graph.links.new(splitter.outputs[name], builder.inputs[name])
    for index, (name, value, data_type) in enumerate((
        ('R', splitter.outputs['R'], 'FLOAT'), ('Phi', splitter.outputs['Phi'], 'FLOAT'),
        ('Theta', splitter.outputs['Theta'], 'FLOAT'), ('round_trip', builder.outputs['Vector'], 'FLOAT_VECTOR'),
    )):
        store = graph.nodes.new('GeometryNodeStoreNamedAttribute')
        store.location = (index*220, -40)
        store.data_type, store.domain = data_type, 'POINT'
        store.inputs['Name'].default_value = name
        graph.links.new(geometry, store.inputs['Geometry'])
        graph.links.new(value, store.inputs['Value'])
        geometry = store.outputs['Geometry']
    graph.links.new(geometry, finish.inputs['Geometry'])
    obj.modifiers.new('Evaluate bundled spherical groups', 'NODES').node_group = graph
    depsgraph = bpy.context.evaluated_depsgraph_get()
    attrs = obj.evaluated_get(depsgraph).data.attributes
    records = {}
    for index, (name, vector) in enumerate(probes.items()):
        round_trip = list(attrs['round_trip'].data[index].vector)
        records[name] = dict(vector=vector, radius=attrs['R'].data[index].value,
                             phi_deg=math.degrees(attrs['Phi'].data[index].value),
                             theta_deg=math.degrees(attrs['Theta'].data[index].value),
                             round_trip=round_trip, error=math.dist(vector, round_trip))
    obj.hide_render = True
    return records


def finial_material(shading_separate):
    finish = material('Enamel with brass latitude inlay', (0.023, 0.108, 0.112), 0.28)
    graph = finish.node_tree
    coords = graph.nodes.new('ShaderNodeTexCoord')
    coords.location = (-650, 280)
    separate = coordinates(graph, shading_separate, -420)
    window = graph.nodes.new('ShaderNodeMath')
    window.operation = 'COMPARE'
    window.inputs[2].default_value = math.radians(3.5)
    window.location = (-210, 280)
    enamel = graph.nodes['Principled BSDF']
    enamel.location = (10, 260)
    brass = graph.nodes.new('ShaderNodeBsdfPrincipled')
    brass.inputs['Base Color'].default_value = (0.62, 0.36, 0.10, 1)
    brass.inputs['Metallic'].default_value = 0.76
    brass.inputs['Roughness'].default_value = 0.27
    brass.location = (10, -70)
    mix = graph.nodes.new('ShaderNodeMixShader')
    mix.location = (290, 280)
    output = graph.nodes['Material Output']
    output.location = (490, 280)
    for source, target in [
        (coords.outputs['Object'], separate.inputs['Vector']),
        (separate.outputs['Theta'], window.inputs[0]),
        (window.outputs[0], mix.inputs[0]),
        (enamel.outputs[0], mix.inputs[1]),
        (brass.outputs[0], mix.inputs[2]),
        (mix.outputs[0], output.inputs['Surface']),
    ]:
        graph.links.new(source, target)
    return finish, window


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    scene = setup('Finial elevation convention')
    scene.render.resolution_x, scene.render.resolution_y = 640, 480
    separate, combine = load_assets('geometry')
    records = evaluate_vectors(separate, combine)
    for key, angle in [('equator_x', 0), ('upper', 45), ('lower', -45), ('pole_top', 90), ('pole_bottom', -90)]:
        assert abs(records[key]['theta_deg'] - angle) < 0.001, records
    assert max(case['error'] for case in records.values()) < 2e-6
    shading_separate, _ = load_assets('shading')
    finish, window = finial_material(shading_separate)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=64, radius=0.235, location=(0, 0, 0.34))
    orb = bpy.context.object
    orb.name = 'Enamel finial'
    orb.data.materials.append(finish)
    for face in orb.data.polygons:
        face.use_smooth = True
    bronze = material('Patinated bronze pedestal', (0.15, 0.086, 0.035), 0.36)
    bronze.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.65
    for name, radius, depth, z in [('Foot', 0.19, 0.057, 0.0285), ('Shoulder', 0.136, 0.038, 0.076),
                                    ('Collar', 0.092, 0.055, 0.113)]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=radius, depth=depth, location=(0, 0, z))
        part = bpy.context.object
        part.name = name
        part.data.materials.append(bronze)
        bevel = part.modifiers.new('Rim roundover', 'BEVEL')
        bevel.width, bevel.segments = 0.007, 4
        part.modifiers.new('Weighted normals', 'WEIGHTED_NORMAL')
    box('Display surface', (4, 4, 0.05), (0, 0, -0.025), material('Neutral stone', (0.13, 0.12, 0.11)))
    camera((0.55, -1.95, 0.87), (0, 0, 0.28), 0.94)
    area((-0.57, -1.12, 1.33), (0, 0, 0.29), 107, 1.05)
    area((0.53, 0.34, 0.91), (0, 0, 0.34), 33, 0.47)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.26
    targets = {'colatitude_sent_as_elevation': 70, 'converted_to_elevation': 20}
    for case, degrees in targets.items():
        window.inputs[1].default_value = math.radians(degrees)
        scene.render.filepath = str(output / f'{case}.png')
        bpy.ops.render.render(write_still=True)
    path = output / 'spherical_finial.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path))
    reopened = bpy.data.objects['Enamel finial'].data.materials[0].node_tree
    threshold = next(node for node in reopened.nodes if node.type == 'MATH')
    assert abs(math.degrees(threshold.inputs[1].default_value) - 20) < 0.001
    data = dict(version=bpy.app.version_string, engine='CYCLES', resolution=[640, 480],
                reopened=True, probes=records, shader_target_deg=targets, band_half_width_deg=3.5)
    (output / 'observations.json').write_text(json.dumps(data, indent=2), encoding='utf-8')


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
