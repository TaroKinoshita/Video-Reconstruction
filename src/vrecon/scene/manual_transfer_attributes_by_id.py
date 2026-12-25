"""Compare stable point IDs with raw index for a reordered target mesh."""

import json
import sys
from pathlib import Path

import bpy


SOURCE_IDS = (101,102,103)
SOURCE_VALUES = (.20,.45,.80)
TARGET_IDS = (103,101,999,102)
TARGET_VALUES = (.91,.92,.99,.93)


def mesh_object(name,ids,y,values):
    mesh = bpy.data.meshes.new(f'{name}Mesh')
    mesh.from_pydata([(i*.3,y,0) for i in range(len(ids))],[],[])
    mesh.update()
    identity = mesh.attributes.new('stable_id','INT','POINT')
    identity.data.foreach_set('value',ids)
    if values is not None:
        value = mesh.attributes.new('finish_mix','FLOAT','POINT')
        value.data.foreach_set('value',values)
    control = mesh.attributes.new('keep_tag','INT','POINT')
    control.data.foreach_set('value',[1000+i for i in range(len(ids))])
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def add_probe(obj,source,use_index):
    tree = bpy.data.node_groups.new(f'{obj.name} Transfer Probe','GeometryNodeTree')
    for in_out in ('INPUT','OUTPUT'):
        tree.interface.new_socket(name='Geometry',in_out=in_out,socket_type='NodeSocketGeometry')
    incoming = tree.nodes.new('NodeGroupInput')
    incoming.location = (-500,150)
    source_info = tree.nodes.new('GeometryNodeObjectInfo')
    source_info.location = (-500,-100)
    source_info.inputs['Object'].default_value = source
    key = tree.nodes.new('GeometryNodeInputIndex' if use_index else 'GeometryNodeInputNamedAttribute')
    key.location = (-500,-400)
    if not use_index:
        key.data_type = 'INT'
        key.inputs['Name'].default_value = 'stable_id'
    transfer = tree.nodes.new('GeometryNodeTransferAttributes')
    transfer.location = (-200,150)
    transfer.inputs['Pattern Mode'].default_value = 'Exact'
    names = tree.nodes.new('GeometryNodeGetAttributeNames')
    names.location = (-500,-570)
    names.inputs['Filter Data Type'].default_value = True
    names.inputs['Data Type'].default_value = 'Float'
    names.inputs['Filter Domain'].default_value = True
    names.inputs['Domain'].default_value = 'Point'
    tree.links.new(source_info.outputs['Geometry'],names.inputs['Geometry'])
    tree.links.new(names.outputs['Names'],transfer.inputs['Attribute Names'])
    tree.links.new(incoming.outputs['Geometry'],transfer.inputs['Target'])
    tree.links.new(source_info.outputs['Geometry'],transfer.inputs['Source'])
    for side in ('Target','Source'):
        tree.links.new(key.outputs[0],transfer.inputs[f'{side} Point ID'])
    outgoing = tree.nodes.new('NodeGroupOutput')
    outgoing.location = (90,150)
    tree.links.new(transfer.outputs['Target'],outgoing.inputs['Geometry'])
    obj.modifiers.new('Transfer finish_mix only','NODES').node_group = tree


def snapshot(mesh):
    fields = ('stable_id','finish_mix','keep_tag')
    return dict(points=[list(v.co) for v in mesh.vertices],fields={
        key:[item.value for item in mesh.attributes[key].data] for key in fields if key in mesh.attributes})


def evaluated(obj):
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    return snapshot(obj.evaluated_get(graph).data)


def main(output):
    output.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    source = mesh_object('Source',SOURCE_IDS,0,SOURCE_VALUES)
    cases = [('StableExisting',False,TARGET_VALUES),('IndexExisting',True,TARGET_VALUES),('StableNew',False,None)]
    records = {}
    for row,(name,use_index,values) in enumerate(cases,1):
        obj = mesh_object(name,TARGET_IDS,row*.5,values)
        add_probe(obj,source,use_index)
        records[name] = dict(use_index=use_index,base=snapshot(obj.data),result=evaluated(obj))
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    path = output/'transfer_attributes_id_cases.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path))
    assert all(evaluated(bpy.context.scene.objects[name]) == record['result'] for name,record in records.items())
    data = dict(version=bpy.app.version_string,source=snapshot(bpy.context.scene.objects['Source'].data),cases=records,reopened=True)
    (output/'observations.json').write_text(json.dumps(data,indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
