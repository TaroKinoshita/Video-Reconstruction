"""Compare a perimeter cord and an inset seam on the same draped cloth."""

import json
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
from manual_feedback_01 import area, box, camera, material, mesh, setup


SIZE = 40
INSET = 2
PROFILE = 10
RADIUS = 0.0019
ATTR = 'Inset stitch path'


def build_cloth(paint):
    n = SIZE + 1
    vertices = [(0.56*i/SIZE-0.28, 0.56*j/SIZE-0.32, 0.421)
                for j in range(n) for i in range(n)]
    faces = [(j*n+i, j*n+i+1, (j+1)*n+i+1, (j+1)*n+i)
             for j in range(SIZE) for i in range(SIZE)]
    obj = mesh('Draped napkin', vertices, faces, paint)
    for face in obj.data.polygons:
        face.use_smooth = True
    attribute = obj.data.attributes.new(ATTR, 'BOOLEAN', 'EDGE')
    outer, inner = 0, 0
    for edge in obj.data.edges:
        a, b = edge.vertices
        x1, y1, x2, y2 = a % n, a // n, b % n, b // n
        inset = (x1 == x2 and x1 in (INSET, SIZE-INSET) and INSET <= min(y1,y2) < SIZE-INSET
                 or y1 == y2 and y1 in (INSET, SIZE-INSET) and INSET <= min(x1,x2) < SIZE-INSET)
        attribute.data[edge.index].value = inset
        outer += int((x1 == x2 and x1 in (0, SIZE)) or (y1 == y2 and y1 in (0, SIZE)))
        inner += int(inset)
    obj.shape_key_add(name='Basis')
    drape = obj.shape_key_add(name='Drape')
    for point in drape.data:
        x,y,z = point.co
        fall = max(0, min(1, (-y-0.10)/0.22))
        ripple = math.sin(42*x+5*y) + 0.35*math.sin(69*x-4*y)
        point.co.y += 0.078*fall**2 + 0.007*fall*ripple
        point.co.z = z - 0.217*fall**1.25 + 0.012*(0.30+fall)*ripple
    drape.value = 1.0
    return obj, {'perimeter': outer, 'inset': inner}


def build_stitch_graph(obj, yarn, cloth):
    graph = bpy.data.node_groups.new('Cloth contour to piping or inset stitch line', 'GeometryNodeTree')
    for direction in ('INPUT', 'OUTPUT'):
        graph.interface.new_socket(name='Geometry', in_out=direction, socket_type='NodeSocketGeometry')
    start = graph.nodes.new('NodeGroupInput')
    finish = graph.nodes.new('NodeGroupOutput')
    count = graph.nodes.new('GeometryNodeInputMeshEdgeNeighbors')
    compare = graph.nodes.new('FunctionNodeCompare')
    compare.data_type, compare.operation = 'INT', 'EQUAL'
    by_name = {s.name: s for s in compare.inputs if s.enabled}
    by_name['B'].default_value = 1
    marked = graph.nodes.new('GeometryNodeInputNamedAttribute')
    marked.data_type = 'BOOLEAN'
    marked.inputs['Name'].default_value = ATTR
    path = graph.nodes.new('GeometryNodeMeshToCurve')
    circle = graph.nodes.new('GeometryNodeCurvePrimitiveCircle')
    circle.inputs['Resolution'].default_value = PROFILE
    circle.inputs['Radius'].default_value = RADIUS
    tube = graph.nodes.new('GeometryNodeCurveToMesh')
    mat = graph.nodes.new('GeometryNodeSetMaterial')
    mat.inputs['Material'].default_value = yarn
    bulk = graph.nodes.new('GeometryNodeExtrudeMesh')
    bulk.mode = 'FACES'
    bulk.inputs['Individual'].default_value = False
    bulk.inputs['Offset Scale'].default_value = -0.0009
    bulk.inputs['Offset'].default_value = (0,0,0)
    cloth_mat = graph.nodes.new('GeometryNodeSetMaterial')
    cloth_mat.inputs['Material'].default_value = cloth
    join = graph.nodes.new('GeometryNodeJoinGeometry')
    for node, x, y in ((start,-780,300),(count,-780,30),(compare,-550,30),(marked,-550,-180),
                       (path,-320,40),(circle,-320,-240),(tube,-100,40),(mat,110,40),(bulk,-490,420),
                       (cloth_mat,0,420),(join,350,240),(finish,560,240)):
        node.location = (x,y)
    for source, target in [
        (count.outputs['Face Count'], by_name['A']),
        (start.outputs['Geometry'], path.inputs['Mesh']),
        (path.outputs['Curve'], tube.inputs['Curve']),
        (circle.outputs['Curve'], tube.inputs['Profile Curve']),
        (tube.outputs['Mesh'], mat.inputs['Geometry']),
        (start.outputs['Geometry'], bulk.inputs['Mesh']),
        (bulk.outputs['Mesh'], cloth_mat.inputs['Geometry']),
        (cloth_mat.outputs['Geometry'], join.inputs['Geometry']),
        (mat.outputs['Geometry'], join.inputs['Geometry']),
        (join.outputs['Geometry'], finish.inputs['Geometry']),
    ]:
        graph.links.new(source, target)
    obj.modifiers.new('Follow the deformed cloth', 'NODES').node_group = graph
    return graph, path.inputs['Selection'], compare.outputs['Result'], marked.outputs['Attribute']


def measure(obj, yarn):
    bpy.context.view_layer.update()
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    yarn_slots = {i for i, material in enumerate(evaluated.materials)
                  if material is not None and material.original == yarn}
    faces = [face for face in evaluated.polygons if face.material_index in yarn_slots]
    points = {index for face in faces for index in face.vertices}
    if not points:
        return dict(profile_faces=0, profile_vertices=0, z_span_m=0, x_span_m=0)
    coords = [evaluated.vertices[index].co for index in points]
    spans = [max(p[axis] for p in coords)-min(p[axis] for p in coords) for axis in (0,2)]
    return dict(profile_faces=len(faces), profile_vertices=len(coords), x_span_m=spans[0], z_span_m=spans[1])


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    scene = setup('Draped napkin stitch path')
    scene.render.resolution_x, scene.render.resolution_y = 640, 480
    cloth = material('Indigo linen', (0.023, 0.084, 0.158), 0.91)
    coat = cloth.node_tree.nodes['Principled BSDF']
    coat.inputs['Sheen Weight'].default_value = 0.22
    yarn = material('Warm ivory cotton thread', (0.69, 0.46, 0.20), 0.82)
    obj, expected = build_cloth(cloth)
    graph, selection, boundary, marked = build_stitch_graph(obj, yarn, cloth)
    box('Oak table edge', (1.45,0.84,0.085), (0,0.3,0.358), material('Pale oak', (0.30,0.17,0.085), 0.63))
    box('Floor', (5,5,0.04), (0,0,-0.02), material('Backdrop', (0.14,0.13,0.115)))
    camera((0.71,-1.62,1.37), (0,-0.06,0.335), 0.91)
    area((-0.41,-0.74,1.53), (0,0,0.3), 91, 1.05)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.29
    results = {}
    for case, source in [('plain', None), ('perimeter', boundary), ('inset', marked)]:
        if selection.is_linked:
            graph.links.remove(selection.links[0])
        selection.default_value = False
        if source is not None:
            graph.links.new(source, selection)
        obj.update_tag()
        results[case] = measure(obj, yarn)
        assert results[case]['profile_faces'] == expected.get(case, 0)*PROFILE
        scene.render.filepath = str(output / f'{case}.png')
        bpy.ops.render.render(write_still=True)
    obj.data.shape_keys.key_blocks['Drape'].value = 0
    flat = measure(obj, yarn)
    assert flat['profile_faces'] == results['inset']['profile_faces']
    assert flat['z_span_m'] < 0.005 < results['inset']['z_span_m']
    obj.data.shape_keys.key_blocks['Drape'].value = 1
    saved = output / 'cloth_stitch_path.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(saved))
    bpy.ops.wm.open_mainfile(filepath=str(saved))
    restored = measure(bpy.data.objects['Draped napkin'], bpy.data.materials['Warm ivory cotton thread'])
    assert restored == results['inset']
    data = dict(version=bpy.app.version_string, engine='CYCLES', resolution=[640,480], reopened=True,
                radius_m=RADIUS, profile_resolution=PROFILE, expected_path_edges=expected,
                results=results, flat_inset=flat, restored=restored)
    (output / 'observations.json').write_text(json.dumps(data, indent=2), encoding='utf-8')


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
