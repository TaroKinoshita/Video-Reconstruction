"""Check in-frame target points against the first modeled surface on a ray."""

import json
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view


POINTS = dict(occluded=(0,0,0),visible=(1,0,0),miss=(2.6,0,0))
ORIGIN = (0,0,5)
FIELDS = dict(hit='BOOLEAN',hit_position='FLOAT_VECTOR',hit_distance='FLOAT',surface_id='INT',
              intended_distance='FLOAT',ray_length='FLOAT')


def mesh_object(name,vertices,faces):
    mesh = bpy.data.meshes.new(f'{name}Mesh')
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def build():
    scene = bpy.context.scene
    camera = bpy.data.objects.new('ProbeCamera',bpy.data.cameras.new('ProbeCamera'))
    bpy.context.collection.objects.link(camera)
    camera.location = ORIGIN
    camera.data.lens = 32
    scene.camera = camera
    scene.render.resolution_x = 640
    scene.render.resolution_y = 400
    scene.render.resolution_percentage = 100
    target = mesh_object('RaycastSurfaces',[(-2.2,-1,0),(2.2,-1,0),(2.2,1,0),(-2.2,1,0),
                         (-.3,-.3,2),(.3,-.3,2),(.3,.3,2),(-.3,.3,2)],[(0,1,2,3),(4,5,6,7)])
    ids = target.data.attributes.new('surface_id','INT','FACE')
    ids.data[0].value = 11
    ids.data[1].value = 22
    probe = mesh_object('VisibilitySamples',list(POINTS.values()),[])
    probe.select_set(True)
    bpy.context.view_layer.objects.active = probe
    tree = bpy.data.node_groups.new('Camera first surface test','GeometryNodeTree')
    for in_out in ('INPUT','OUTPUT'):
        tree.interface.new_socket(name='Geometry',in_out=in_out,socket_type='NodeSocketGeometry')

    def node(kind,label,location):
        result = tree.nodes.new(kind)
        result.label = label
        result.location = location
        return result

    target_info = node('GeometryNodeObjectInfo','Modeled surfaces',(-860,-100))
    target_info.transform_space = 'RELATIVE'
    target_info.inputs['Object'].default_value = target
    attribute = node('GeometryNodeInputNamedAttribute','Face ID',(-860,-340))
    attribute.data_type = 'INT'
    attribute.inputs['Name'].default_value = 'surface_id'
    position = node('GeometryNodeInputPosition','Candidate 3D point',(-1080,180))
    delta = node('ShaderNodeVectorMath','Point minus camera',(-860,180))
    delta.operation = 'SUBTRACT'
    delta.inputs[1].default_value = ORIGIN
    tree.links.new(position.outputs[0],delta.inputs[0])
    direction = node('ShaderNodeVectorMath','Unit ray direction',(-610,180))
    direction.operation = 'NORMALIZE'
    length = node('ShaderNodeVectorMath','Distance to candidate',(-610,-40))
    length.operation = 'LENGTH'
    tree.links.new(delta.outputs['Vector'],direction.inputs[0])
    tree.links.new(delta.outputs['Vector'],length.inputs[0])
    limit = node('ShaderNodeMath','Include the candidate surface',(-390,-100))
    limit.operation = 'ADD'
    limit.inputs[1].default_value = .001
    tree.links.new(length.outputs['Value'],limit.inputs[0])
    raycast = node('GeometryNodeRaycast','First intersection',(-145,80))
    raycast.data_type = 'INT'
    raycast.inputs['Source Position'].default_value = ORIGIN
    for field,socket in [('Target Geometry',target_info.outputs['Geometry']),('Attribute',attribute.outputs['Attribute']),
                         ('Ray Direction',direction.outputs['Vector']),('Ray Length',limit.outputs[0])]:
        tree.links.new(socket,raycast.inputs[field])
    incoming = node('NodeGroupInput','Input samples',(-1080,490))
    geometry = incoming.outputs['Geometry']
    outputs = [raycast.outputs[field] for field in ('Is Hit','Hit Position','Hit Distance','Attribute')]
    outputs.extend([length.outputs['Value'],limit.outputs[0]])
    for index,((name,kind),socket) in enumerate(zip(FIELDS.items(),outputs,strict=True)):
        store = node('GeometryNodeStoreNamedAttribute',name,(150+index*210,490))
        store.data_type = kind
        store.domain = 'POINT'
        store.inputs['Name'].default_value = name
        tree.links.new(geometry,store.inputs['Geometry'])
        tree.links.new(socket,store.inputs['Value'])
        geometry = store.outputs['Geometry']
    outgoing = node('NodeGroupOutput','Measured fields',(1430,490))
    tree.links.new(geometry,outgoing.inputs['Geometry'])
    probe.modifiers.new('Camera visibility fields','NODES').node_group = tree
    return probe,raycast


def measure(obj):
    bpy.context.view_layer.update()
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    scene = bpy.context.scene
    records = {}
    for index,key in enumerate(POINTS):
        mesh = evaluated.data
        row = {name:(list(mesh.attributes[name].data[index].vector) if kind=='FLOAT_VECTOR'
                     else mesh.attributes[name].data[index].value) for name,kind in FIELDS.items()}
        row['screen_depth'] = list(world_to_camera_view(scene,scene.camera,obj.matrix_world @ obj.data.vertices[index].co))
        records[key] = row
    return records


def main(output):
    output.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    probe,raycast = build()
    unlinked_origin = measure(probe)
    tree = probe.modifiers['Camera visibility fields'].node_group
    origin = tree.nodes.new('ShaderNodeCombineXYZ')
    origin.label = 'Explicit camera origin'
    origin.location = (-390,-320)
    for axis,value in zip('XYZ',ORIGIN,strict=True):
        origin.inputs[axis].default_value = value
    tree.links.new(origin.outputs['Vector'],raycast.inputs['Source Position'])
    records = measure(probe)
    path = output/'camera_raycast_visibility.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path))
    assert measure(bpy.context.scene.objects['VisibilitySamples']) == records
    (output/'observations.json').write_text(
        json.dumps(dict(version=bpy.app.version_string,origin=ORIGIN,points=POINTS,cases=records,
                        unlinked_source_position=unlinked_origin,reopened=True),indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
