"""Read evaluated axes for rotation composition and a two-axis alignment."""

import json
import math
import sys
from pathlib import Path

import bpy


FIELDS = ('local_x','local_z','global_x','global_z','aligned_x','aligned_z')


def build():
    mesh = bpy.data.meshes.new('AxisProbeMesh')
    mesh.from_pydata([(0,0,0)],[],[])
    mesh.update()
    obj = bpy.data.objects.new('RotationProbe',mesh)
    bpy.context.collection.objects.link(obj)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    tree = bpy.data.node_groups.new('Rotation Composition and Alignment','GeometryNodeTree')
    for direction in ('INPUT','OUTPUT'):
        tree.interface.new_socket(name='Geometry',in_out=direction,socket_type='NodeSocketGeometry')

    def node(kind,label,location):
        value = tree.nodes.new(kind)
        value.label = label
        value.location = location
        return value

    incoming = node('NodeGroupInput','One point',(-700,450))
    base = node('FunctionNodeEulerToRotation','Base X = 90 degrees',(-680,120))
    base.inputs['Euler'].default_value = (math.pi/2,0,0)
    addition = node('FunctionNodeEulerToRotation','Add Z = 90 degrees',(-680,-100))
    addition.inputs['Euler'].default_value = (0,0,math.pi/2)
    rotations = {}
    for idx,space in enumerate(('LOCAL','GLOBAL')):
        rotation = node('FunctionNodeRotateRotation',space,(-430,120-idx*235))
        rotation.rotation_space = space
        tree.links.new(base.outputs['Rotation'],rotation.inputs['Rotation'])
        tree.links.new(addition.outputs['Rotation'],rotation.inputs['Rotate By'])
        rotations[space.lower()] = rotation.outputs['Rotation']
    align = node('FunctionNodeAxesToRotation','Normal and nonorthogonal tangent',(-430,-350))
    align.primary_axis = 'Z'
    align.secondary_axis = 'X'
    align.inputs['Primary Axis'].default_value = (0,1,1)
    align.inputs['Secondary Axis'].default_value = (1,1,1)
    rotations['aligned'] = align.outputs['Rotation']

    geometry = incoming.outputs['Geometry']
    for idx,key in enumerate(FIELDS):
        mode,axis = key.split('_')
        probe = node('FunctionNodeRotateVector',key,(-160,200-idx*185))
        probe.inputs['Vector'].default_value = (1,0,0) if axis == 'x' else (0,0,1)
        tree.links.new(rotations[mode],probe.inputs['Rotation'])
        store = node('GeometryNodeStoreNamedAttribute',key,(140+idx*210,450))
        store.domain = 'POINT'
        store.data_type = 'FLOAT_VECTOR'
        store.inputs['Name'].default_value = key
        tree.links.new(geometry,store.inputs['Geometry'])
        tree.links.new(probe.outputs['Vector'],store.inputs['Value'])
        geometry = store.outputs['Geometry']
    outgoing = node('NodeGroupOutput','Measured directions',(1400,450))
    tree.links.new(geometry,outgoing.inputs['Geometry'])
    obj.modifiers.new('Rotation diagnostics','NODES').node_group = tree
    return obj


def measure(obj):
    bpy.context.view_layer.update()
    mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    return {name:list(mesh.attributes[name].data[0].vector) for name in FIELDS}


def main(output):
    output.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    directions = measure(build())
    path = output/'rotation_composition_cases.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path))
    assert measure(bpy.context.scene.objects['RotationProbe']) == directions
    (output/'observations.json').write_text(
        json.dumps(dict(version=bpy.app.version_string,directions=directions,reopened=True),indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
