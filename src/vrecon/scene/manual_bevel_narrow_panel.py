"""Measure a weighted bevel next to a narrow strip on an editable panel."""

import json
import sys
from pathlib import Path

import bpy


def build_panel(name, strip_width, clamp, requested_width, row, materials):
    # Cross section in the panel's local YZ plane, counterclockwise.
    profile = [(0,0),(.30,0),(.30,.10)]
    if strip_width is not None:
        profile.append((strip_width,.10))
    profile.append((0,.10))
    count = len(profile)
    vertices = [(x,y,z) for x in (0,1) for y,z in profile]
    faces = [tuple(reversed(range(count))),tuple(range(count,2*count))]
    for i in range(count):
        j = (i+1) % count
        faces.append((i,j,j+count,i+count))
    mesh = bpy.data.meshes.new(f'{name}Mesh')
    mesh.from_pydata(vertices,[],faces)
    for mat in materials:
        mesh.materials.append(mat)
    mesh.polygons[count].material_index = 1
    weights = mesh.attributes.new('bevel_weight_edge','FLOAT','EDGE')
    edge = next(e for e in mesh.edges if set(e.vertices) == {count-1,2*count-1})
    weights.data[edge.index].value = 1
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    obj.location.y = row*.45
    bevel = obj.modifiers.new('Front edge bevel','BEVEL')
    bevel.limit_method = 'WEIGHT'
    bevel.offset_type = 'OFFSET'
    bevel.width = requested_width
    bevel.segments = 3
    bevel.use_clamp_overlap = clamp
    bevel.material = 2
    return obj,bevel


def measure(obj):
    bpy.context.view_layer.update()
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        strip = next(face for face in mesh.polygons if face.material_index == 1)
        bevel_faces = [face for face in mesh.polygons if face.material_index == 2]
        assert len(bevel_faces) == 3
        vertices = {index for face in bevel_faces for index in face.vertices}
        return dict(vertices=len(mesh.vertices),faces=len(mesh.polygons),bevel_faces=len(bevel_faces),
                    top_setback=max(mesh.vertices[i].co.y for i in vertices),
                    strip_normal_z=strip.normal.z,strip_area=strip.area,
                    zero_area_faces=sum(face.area < 1e-8 for face in mesh.polygons))
    finally:
        evaluated.to_mesh_clear()


def main(output):
    output.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 1
    materials = [bpy.data.materials.new(name) for name in ('Panel','AdjacentStrip','BevelFaces')]
    for mat,color in zip(materials,((.34,.19,.09,1),(.34,.55,.72,1),(.86,.64,.26,1))):
        mat.diffuse_color = color
    cases = [('plain_clamped',None,True,.02),('narrow_clamped',.006,True,.02),
             ('narrow_unclamped',.006,False,.02),('narrow_smaller',.006,True,.004),
             ('wider_strip',.04,True,.02)]
    records = {}
    for row,(name,strip,clamp,width) in enumerate(cases):
        obj,bevel = build_panel(name,strip,clamp,width,row,materials)
        records[name] = dict(strip_width=strip,clamp=clamp,requested_width=bevel.width,
                             base_faces=len(obj.data.polygons),evaluated=measure(obj))
    blend = output/'panel_bevel_cases.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    for name,row in records.items():
        obj = bpy.context.scene.objects[name]
        assert obj.modifiers[0].use_clamp_overlap == row['clamp']
        reopened = measure(obj)
        assert all(abs(reopened[k]-v)<1e-6 for k,v in row['evaluated'].items())
    (output/'observations.json').write_text(
        json.dumps(dict(version=bpy.app.version_string,cases=records,reopened=True),indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
