"""Compare a moved Hook boundary with a bound Laplacian Deform surface."""

import json
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0,str(Path(__file__).parent))
from manual_hook_vertex_parent import empty


COLUMNS = 9
ROWS = 7
LEFT = list(range(0,COLUMNS*ROWS,COLUMNS))
RIGHT = [index+COLUMNS-1 for index in LEFT]


def build():
    vertices = [(col*.1,row*.1,.015*math.sin(math.pi*col/(COLUMNS-1))*math.sin(math.pi*row/(ROWS-1)))
                for row in range(ROWS) for col in range(COLUMNS)]
    faces = [(i,i+1,i+1+COLUMNS,i+COLUMNS) for i in range(COLUMNS*(ROWS-1)) if i % COLUMNS != COLUMNS-1]
    mesh = bpy.data.meshes.new('AnchorGridMesh')
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    obj = bpy.data.objects.new('AnchorGrid',mesh)
    bpy.context.collection.objects.link(obj)
    group = obj.vertex_groups.new(name='AnchorRails')
    group.add(LEFT+RIGHT,1,'REPLACE')
    control = empty('MoveRightRail','CUBE')
    bpy.context.view_layer.update()
    hook = obj.modifiers.new('RightRailHook','HOOK')
    hook.object = control
    hook.vertex_indices_set(RIGHT)
    hook.matrix_inverse = control.matrix_world.inverted() @ obj.matrix_world
    laplacian = obj.modifiers.new('TransferRailMotion','LAPLACIANDEFORM')
    laplacian.vertex_group = group.name
    laplacian.iterations = 5
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    return obj,control,laplacian


def positions(obj):
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    return [list(vertex.co) for vertex in obj.evaluated_get(graph).data.vertices]


def main(output):
    output.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 1
    obj,control,laplacian = build()
    assert bpy.ops.object.laplaciandeform_bind(modifier=laplacian.name) == {'FINISHED'}
    assert laplacian.is_bind
    rest = positions(obj)
    control.location.z = .2
    laplacian.show_viewport = False
    direct = positions(obj)
    laplacian.show_viewport = True
    bound = positions(obj)
    data = dict(version=bpy.app.version_string,left=LEFT,right=RIGHT,hook_translation_z=.2,rest=rest,direct=direct,
                bound=bound,iterations=laplacian.iterations,stack=[modifier.type for modifier in obj.modifiers],
                base=[list(vertex.co) for vertex in obj.data.vertices])
    path = output/'laplacian_anchor_transfer.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path))
    saved = bpy.context.scene.objects['AnchorGrid']
    assert saved.modifiers['TransferRailMotion'].is_bind
    assert all(math.dist(a,b)<1e-6 for a,b in zip(positions(saved),bound,strict=True))
    data['reopened'] = True
    (output/'observations.json').write_text(json.dumps(data,indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
