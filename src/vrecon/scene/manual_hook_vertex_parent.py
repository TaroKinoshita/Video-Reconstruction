"""Compare a Hook controller and children bound to evaluated mesh vertices."""

import json
import math
import sys
from pathlib import Path

import bpy


BASE_VERTICES = [(0,0,0),(1,0,0),(0,1,0),(2,2,0)]


def empty(name, display):
    obj = bpy.data.objects.new(name,None)
    bpy.context.collection.objects.link(obj)
    obj.empty_display_type = display
    obj.empty_display_size = .22
    return obj


def build():
    mesh = bpy.data.meshes.new('AnchorPatchMesh')
    mesh.from_pydata(BASE_VERTICES,[],[(0,1,2)])
    mesh.update()
    patch = bpy.data.objects.new('AnchorPatch',mesh)
    bpy.context.collection.objects.link(patch)
    control = empty('HookControl','CUBE')
    bpy.context.view_layer.update()
    hook = patch.modifiers.new('Move anchor triangle','HOOK')
    hook.object = control
    hook.vertex_indices_set([0,1,2])
    hook.matrix_inverse = control.matrix_world.inverted() @ patch.matrix_world

    for name,parent_type,indices in [('ObjectChild','OBJECT',(0,0,0)),('PointChild','VERTEX',(0,0,0)),
                                     ('TriangleChild','VERTEX_3',(0,1,2))]:
        child = empty(name,'ARROWS')
        child.parent = patch
        child.parent_type = parent_type
        child.parent_vertices = indices
    return control


def state(scene):
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    patch = scene.objects['AnchorPatch']
    evaluated = patch.evaluated_get(graph)
    children = {}
    for name in ('ObjectChild','PointChild','TriangleChild'):
        child = scene.objects[name].evaluated_get(graph)
        children[name] = dict(location=list(child.matrix_world.translation),rotation=list(child.matrix_world.to_quaternion()),
                              parent_type=child.parent_type,indices=list(child.parent_vertices))
    return dict(base_local=[list(v.co) for v in patch.data.vertices],
                evaluated_world=[list(evaluated.matrix_world @ v.co) for v in evaluated.data.vertices],children=children)


def main(output):
    output.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    control = build()
    rest = state(scene)
    control.location = (.25,-.1,.2)
    control.rotation_euler.z = math.pi/4
    moved = state(scene)
    path = output/'hook_vertex_parent_cases.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path))
    reopened = state(bpy.context.scene)
    assert reopened == moved
    binding = bpy.context.scene.objects['AnchorPatch'].modifiers[0]
    assert binding.object.name == 'HookControl' and list(binding.vertex_indices) == [0,1,2]
    data = dict(version=bpy.app.version_string,rest=rest,moved=moved,reopened=True,hook_vertices=[0,1,2])
    (output/'observations.json').write_text(json.dumps(data,indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
