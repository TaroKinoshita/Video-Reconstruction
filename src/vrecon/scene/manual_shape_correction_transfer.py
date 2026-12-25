"""Compare native shape-key edits on independent copies of one mesh."""

import json
import sys
from pathlib import Path

import bpy


def build(name, column):
    mesh = bpy.data.meshes.new(f'{name}Mesh')
    mesh.from_pydata([(0,0,0),(1,0,0),(1,1,0),(0,1,0)],[],[(0,1,2,3)])
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    obj.location.x = column*1.5
    keys = {}
    for key_name,z,control in [('Basis',0,0),('Reference',.1,.05),('Source',.4,.15),('Target',-.2,-.25)]:
        key = obj.shape_key_add(name=key_name,from_mix=False)
        key.data[0].co.z = z
        key.data[1].co.z = control
        keys[key_name] = key
    keys['Source'].relative_key = keys['Reference']
    obj.active_shape_key_index = 3
    obj.show_only_shape_key = True
    return obj


def snapshot(obj):
    return {key.name:dict(reference=key.relative_key.name,points=[list(point.co) for point in key.data])
            for key in obj.data.shape_keys.key_blocks}


def edit(obj, operator, arguments):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.context.scene.tool_settings.mesh_select_mode = (True,False,False)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.object.mode_set(mode='OBJECT')
    obj.data.vertices[0].select = True
    bpy.ops.object.mode_set(mode='EDIT')
    result = operator(**arguments)
    bpy.ops.object.mode_set(mode='OBJECT')
    assert result == {'FINISHED'}


def main(output):
    output.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    blend = bpy.ops.mesh.blend_from_shape
    cases = [('absolute_blend',blend,dict(shape='Source',blend=.5,add=False)),
             ('relative_delta',blend,dict(shape='Source',blend=.5,add=True)),
             ('propagate_positions',bpy.ops.mesh.shape_propagate_to_all,{})]
    records = {}
    for column,(name,operator,arguments) in enumerate(cases):
        obj = build(name,column)
        before = snapshot(obj)
        edit(obj,operator,arguments)
        records[name] = dict(operator=operator.idname_py(),arguments=arguments,before=before,after=snapshot(obj))
    path = output/'shape_correction_cases.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path))
    assert all(snapshot(bpy.context.scene.objects[name]) == row['after'] for name,row in records.items())
    (output/'observations.json').write_text(
        json.dumps(dict(version=bpy.app.version_string,cases=records,reopened=True),indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
