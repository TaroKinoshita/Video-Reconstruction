"""Exercise native Merge by Distance on close panel boundaries."""

import json
import sys
from collections import Counter
from pathlib import Path

import bpy

sys.path.insert(0,str(Path(__file__).parent))
from manual_mesh_symmetry_repair import edit, snapshot


def build_panels(name, offset, scale_x):
    vertices, faces = [], []
    for left,right in ((0,1),(1.002,2),(2.01,3)):
        first = len(vertices)
        vertices.extend([(left,0,0),(right,0,0),(right,1,0),(left,1,0)])
        faces.append(tuple(range(first,first+4)))
    mesh = bpy.data.meshes.new(f'{name}Mesh')
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    uv = mesh.uv_layers.new(name='FixtureUV')
    for poly in mesh.polygons:
        start = .25*poly.index
        for loop_index,value in zip(poly.loop_indices,((start,0),(start+.2,0),(start+.2,1),(start,1))):
            uv.uv[loop_index].vector = value
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    obj.location.y = offset
    obj.scale.x = scale_x
    return obj


def inspect_panels(obj):
    state = snapshot(obj)
    edge_uses = Counter(tuple(sorted(edge)) for face in obj.data.polygons for edge in face.edge_keys)
    state.update(shared_edges=sum(uses==2 for uses in edge_uses.values()),scale=list(obj.scale))
    return state


def main(output):
    output.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    merge = bpy.ops.mesh.remove_doubles
    dissolve = bpy.ops.mesh.dissolve_degenerate
    cases = [('below_seams',merge,.001,1),('joins_target_seam',merge,.003,1),('closes_intentional_gap',merge,.012,1),
             ('unapplied_x_scale',merge,.003,10),('degenerate_dissolve',dissolve,.012,1)]
    records = {}
    for index,(name,operator,threshold,scale) in enumerate(cases):
        obj = build_panels(name,index*2,scale)
        before = inspect_panels(obj)
        edit(obj,operator,dict(threshold=threshold))
        records[name] = dict(operator=operator.idname_py(),threshold=threshold,before=before,after=inspect_panels(obj))
    blend = output/'cleanup_seam_cases.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    for name,row in records.items():
        assert inspect_panels(bpy.context.scene.objects[name]) == row['after']
    (output/'observations.json').write_text(
        json.dumps(dict(version=bpy.app.version_string,cases=records,reopened=True),indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
