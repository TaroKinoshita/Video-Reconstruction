"""Exercise native Edit Mode symmetry tools on independent mesh copies."""

import json
import sys
from pathlib import Path

import bpy


VERTICES = [(-1,0,0),(-1,1,0),(0,0,0),(0,1,0),(1.04,.02,0),(1.05,1.06,0),(1.21,.52,0)]
FACES = [(0,2,3,1),(2,4,6,5,3)]


def build_case(name, offset):
    mesh = bpy.data.meshes.new(f'{name}Mesh')
    mesh.from_pydata(VERTICES,[],FACES)
    mesh.update()
    mark = mesh.uv_layers.new(name='FixtureUV')
    for poly in mesh.polygons:
        for loop_index in poly.loop_indices:
            corner = mesh.loops[loop_index].vertex_index
            mark.uv[loop_index].vector = (.25 + .5*poly.index, VERTICES[corner][1])
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = (3 + offset,-2,.5)
    obj.rotation_euler.z = .4
    return obj


def snapshot(obj):
    mesh = obj.data
    uv = mesh.uv_layers['FixtureUV']
    return dict(vertices=[list(v.co) for v in mesh.vertices],edges=[list(e.vertices) for e in mesh.edges],
                faces=[list(f.vertices) for f in mesh.polygons],face_uvs=[[list(uv.uv[i].vector)
                for i in f.loop_indices] for f in mesh.polygons],location=list(obj.location),rotation=list(obj.rotation_euler))


def edit(obj,operator,arguments):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    result = operator(**arguments)
    bpy.ops.object.mode_set(mode='OBJECT')
    assert result == {'FINISHED'}


def main(output):
    output.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    records = {}
    options = dict(direction='NEGATIVE_X',threshold=.12,factor=1,use_center=True,use_topology=False)
    cases = [('snap_from_negative',bpy.ops.mesh.symmetry_snap,options),
             ('snap_average',bpy.ops.mesh.symmetry_snap,dict(options,factor=.5)),
             ('snap_tight',bpy.ops.mesh.symmetry_snap,dict(options,threshold=.01)),
             ('symmetrize_from_negative',bpy.ops.mesh.symmetrize,dict(direction='NEGATIVE_X',threshold=.001))]
    for index,(name,operator,arguments) in enumerate(cases):
        obj = build_case(name,index*3)
        before = snapshot(obj)
        edit(obj,operator,arguments)
        records[name] = dict(operator=operator.idname_py(),arguments=arguments,before=before,after=snapshot(obj))

    blend = output/'mesh_symmetry_cases.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    for name,row in records.items():
        assert snapshot(bpy.context.scene.objects[name]) == row['after']
    (output/'observations.json').write_text(
        json.dumps(dict(version=bpy.app.version_string,cases=records,reopened=True),indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
