"""Evaluate Geometry Nodes matrix operations on named point attributes."""

import json
import math
import sys
from pathlib import Path

import bpy


INPUT = (1,2,-1)


def build(name,scale,offset):
    mesh = bpy.data.meshes.new(f'{name}Mesh')
    mesh.from_pydata([INPUT],[],[])
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    obj.location.x = offset
    tree = bpy.data.node_groups.new(f'{name} Matrix Probe','GeometryNodeTree')
    for direction in ('INPUT','OUTPUT'):
        tree.interface.new_socket(name='Geometry',in_out=direction,socket_type='NodeSocketGeometry')

    def node(kind,label,location):
        value = tree.nodes.new(kind)
        value.label = label
        value.location = location
        return value

    incoming = node('NodeGroupInput','One input point',(-700,450))
    position = node('GeometryNodeInputPosition','Original coordinates',(-700,170)).outputs[0]
    rotation = node('FunctionNodeEulerToRotation','Quarter turn about Z',(-700,-100))
    rotation.inputs['Euler'].default_value = (0,0,math.pi/2)
    transform = node('FunctionNodeCombineTransform','Translation, rotation and scale',(-470,-100))
    transform.inputs['Translation'].default_value = (10,20,30)
    transform.inputs['Scale'].default_value = scale
    tree.links.new(rotation.outputs['Rotation'],transform.inputs['Rotation'])
    matrix = transform.outputs['Transform']
    point = node('FunctionNodeTransformPoint','Forward point',(-200,200))
    direction = node('FunctionNodeTransformDirection','Same components as a direction',(-200,20))
    inverse = node('FunctionNodeInvertMatrix','Check invertibility',(-200,-160))
    determinant = node('FunctionNodeMatrixDeterminant','Determinant',(-200,-340))
    recovered = node('FunctionNodeTransformPoint','Inverse applied to transformed point',(40,-100))
    tree.links.new(matrix,point.inputs['Transform'])
    tree.links.new(matrix,direction.inputs['Transform'])
    tree.links.new(matrix,inverse.inputs['Matrix'])
    tree.links.new(matrix,determinant.inputs['Matrix'])
    tree.links.new(position,point.inputs['Vector'])
    tree.links.new(position,direction.inputs['Direction'])
    tree.links.new(inverse.outputs['Matrix'],recovered.inputs['Transform'])
    tree.links.new(point.outputs['Vector'],recovered.inputs['Vector'])
    project_matrix = node('FunctionNodeCombineMatrix','Diagnostic homogeneous W = -2',(-470,-550))
    for col in range(1,5):
        for row in range(1,5):
            value = 0 if row != col else (-2 if row == 4 else 1)
            project_matrix.inputs[f'Column {col} Row {row}'].default_value = value
    project = node('FunctionNodeProjectPoint','Apply perspective division',(-180,-550))
    tree.links.new(position,project.inputs['Vector'])
    tree.links.new(project_matrix.outputs['Matrix'],project.inputs['Transform'])

    geometry = incoming.outputs['Geometry']
    fields = [('forward_point','FLOAT_VECTOR',point.outputs['Vector']),
              ('forward_direction','FLOAT_VECTOR',direction.outputs['Direction']),
              ('inverse_result','FLOAT_VECTOR',recovered.outputs['Vector']),
              ('invertible','BOOLEAN',inverse.outputs['Invertible']),
              ('determinant','FLOAT',determinant.outputs['Determinant']),
              ('project_negative_w','FLOAT_VECTOR',project.outputs['Vector'])]
    for index,(attribute,kind,value) in enumerate(fields):
        store = node('GeometryNodeStoreNamedAttribute',attribute,(300+index*220,450))
        store.domain = 'POINT'
        store.data_type = kind
        store.inputs['Name'].default_value = attribute
        tree.links.new(geometry,store.inputs['Geometry'])
        tree.links.new(value,store.inputs['Value'])
        geometry = store.outputs['Geometry']
    outgoing = node('NodeGroupOutput','Measured attributes',(1620,450))
    tree.links.new(geometry,outgoing.inputs['Geometry'])
    obj.modifiers.new('Matrix diagnostics','NODES').node_group = tree
    return obj


def measure(obj):
    bpy.context.view_layer.update()
    mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    values = {key:list(mesh.attributes[key].data[0].vector) for key in (
        'forward_point','forward_direction','inverse_result','project_negative_w')}
    values['invertible'] = mesh.attributes['invertible'].data[0].value
    values['determinant'] = mesh.attributes['determinant'].data[0].value
    return values


def main(output):
    output.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    records = {name:dict(scale=scale,values=measure(build(name,scale,offset))) for name,scale,offset in (
        ('RegularMatrix',(2,3,4),0),('SingularMatrix',(2,0,4),2))}
    path = output/'matrix_point_direction_cases.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path))
    assert all(measure(bpy.context.scene.objects[name]) == row['values'] for name,row in records.items())
    (output/'observations.json').write_text(
        json.dumps(dict(version=bpy.app.version_string,input=INPUT,cases=records,reopened=True),indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
