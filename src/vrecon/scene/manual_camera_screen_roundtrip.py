"""Evaluate the installed camera projection and reconstruction node assets."""

import json
import math
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


POINTS = dict(center=(0,0,0),offset=(1,.5,0),off_frame=(6,0,0),
              before_near=(.03,0,4.95),beyond_far=(1,0,-12),behind=(.3,.1,6))
ASSET_NAMES = ('3D to Screen Space','Screen to 3D Space')


def load_assets():
    path = Path(bpy.utils.system_resource('DATAFILES'))/'assets/nodes/geometry_nodes_essentials.blend'
    with bpy.data.libraries.load(str(path),link=False) as (available,load):
        assert all(name in available.node_groups for name in ASSET_NAMES)
        load.node_groups = list(ASSET_NAMES)
    return path,tuple(load.node_groups)


def camera(name,kind):
    data = bpy.data.cameras.new(name)
    data.type = kind
    data.lens = 50
    data.ortho_scale = 3.6
    data.clip_start = .1
    data.clip_end = 10
    obj = bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    obj.location.z = 5
    return obj


def make_probe(name,cam,clamp,assets,offset,world_input):
    mesh = bpy.data.meshes.new(f'{name}Mesh')
    mesh.from_pydata(list(POINTS.values()),[],[])
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = offset
    tree = bpy.data.node_groups.new(f'{name} Camera Probe','GeometryNodeTree')
    for direction in ('INPUT','OUTPUT'):
        tree.interface.new_socket(name='Geometry',in_out=direction,socket_type='NodeSocketGeometry')
    incoming = tree.nodes.new('NodeGroupInput')
    incoming.location = (-580,240)
    position = tree.nodes.new('GeometryNodeInputPosition')
    position.location = (-580,0)
    project = tree.nodes.new('GeometryNodeGroup')
    project.location = (-360,0)
    project.node_tree = assets[0]
    project.inputs['Camera'].default_value = cam
    project.inputs['Clamp Depth'].default_value = clamp
    back = tree.nodes.new('GeometryNodeGroup')
    back.location = (-100,0)
    back.node_tree = assets[1]
    back.inputs['Camera'].default_value = cam
    coordinate = position.outputs[0]
    if world_input:
        transform = tree.nodes.new('FunctionNodeCombineTransform')
        transform.location = (-820,-200)
        transform.inputs['Translation'].default_value = offset
        world_point = tree.nodes.new('FunctionNodeTransformPoint')
        world_point.location = (-580,-180)
        tree.links.new(transform.outputs['Transform'],world_point.inputs['Transform'])
        tree.links.new(coordinate,world_point.inputs['Vector'])
        coordinate = world_point.outputs['Vector']
    tree.links.new(coordinate,project.inputs['Vector'])
    for field in ('Normalized','Depth'):
        tree.links.new(project.outputs[field],back.inputs[field])
    geometry = incoming.outputs['Geometry']
    fields = [('screen','FLOAT2',project.outputs['Normalized']),('depth','FLOAT',project.outputs['Depth']),
              ('reconstructed','FLOAT_VECTOR',back.outputs['Vector'])]
    for index,(attribute,kind,value) in enumerate(fields):
        store = tree.nodes.new('GeometryNodeStoreNamedAttribute')
        store.location = (170+index*220,240)
        store.domain = 'POINT'
        store.data_type = kind
        store.inputs['Name'].default_value = attribute
        tree.links.new(geometry,store.inputs['Geometry'])
        tree.links.new(value,store.inputs['Value'])
        geometry = store.outputs['Geometry']
    outgoing = tree.nodes.new('NodeGroupOutput')
    outgoing.location = (830,240)
    tree.links.new(geometry,outgoing.inputs['Geometry'])
    obj.modifiers.new('Camera diagnostics','NODES').node_group = tree
    return obj


def measure(obj):
    bpy.context.view_layer.update()
    mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    return {key:dict(screen=list(mesh.attributes['screen'].data[i].vector),
                     depth=mesh.attributes['depth'].data[i].value,
                     reconstructed=list(mesh.attributes['reconstructed'].data[i].vector))
            for i,key in enumerate(POINTS)}


def reconstruct_ortho_world(scene,cam,screen_depth):
    u,v,depth = screen_depth
    frame = cam.data.view_frame(scene=scene)
    left,right = min(co.x for co in frame),max(co.x for co in frame)
    bottom,top = min(co.y for co in frame),max(co.y for co in frame)
    local = Vector((left+u*(right-left),bottom+v*(top-bottom),-depth))
    return list(cam.matrix_world.normalized() @ local)


def main(output):
    output.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.resolution_x = 640
    scene.render.resolution_y = 400
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    scene.unit_settings.system = 'METRIC'
    asset_path,assets = load_assets()
    perspective = camera('Perspective','PERSP')
    ortho = camera('Orthographic','ORTHO')
    scene.camera = perspective
    records = {}
    cases = [('perspective_open',perspective,False,(0,0,0),False),('perspective_clamped',perspective,True,(0,0,0),False),
             ('orthographic_open',ortho,False,(0,0,0),False),('translated_probe',perspective,False,(.5,-.25,0),False),
             ('translated_world_input',perspective,False,(.5,-.25,0),True)]
    for name,cam,clamp,offset,world_input in cases:
        obj = make_probe(name,cam,clamp,assets,offset,world_input)
        values = measure(obj)
        reference = {key:list(world_to_camera_view(scene,cam,obj.matrix_world @ Vector(co))) for key,co in POINTS.items()}
        records[name] = dict(camera=cam.data.type,clamp_depth=clamp,object_location=offset,world_input=world_input,
                             values=values,python_world=reference)
    ortho_control = {key:reconstruct_ortho_world(scene,ortho,value) for key,value in records['orthographic_open']['python_world'].items()}
    path = output/'camera_screen_roundtrip.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path))
    for name,row in records.items():
        observed = measure(bpy.context.scene.objects[name])
        assert observed == row['values']
    (output/'observations.json').write_text(json.dumps(dict(version=bpy.app.version_string,asset_library=str(asset_path),
        points=POINTS,cases=records,orthographic_python_control=ortho_control,reopened=True),indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
