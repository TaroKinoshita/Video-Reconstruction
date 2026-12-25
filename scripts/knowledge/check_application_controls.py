"""Build objective Blender controls for four saved-manual application tasks."""

import json
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def face_object(name):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def run():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    array = face_object('Array control')
    modifier = array.modifiers.new('Constant advance', 'ARRAY')
    modifier.use_relative_offset = False
    modifier.use_constant_offset = True
    modifier.constant_offset_displace = (3, 0, 0)
    modifier.count = 3
    thick = face_object('Thickness control')
    modifier = thick.modifiers.new('Symmetric shell', 'SOLIDIFY')
    modifier.thickness = .2
    modifier.offset = 0
    divided = face_object('Subdivision control')
    modifier = divided.modifiers.new('One simple level', 'SUBSURF')
    modifier.subdivision_type = 'SIMPLE'
    modifier.levels = 1
    camera_data = bpy.data.cameras.new('Projection camera')
    camera = bpy.data.objects.new('Projection camera', camera_data)
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    controls = {
        'application-18397': dict(inputs='One quad, X offset 3 m, count 3', expected=[0, 3, 6]),
        'application-18684': dict(inputs='One quad, thickness 0.2 m, centered offset', expected=[-.1, .1]),
        'application-18710': dict(inputs='One quad, Simple subdivision level 1', expected=4),
        'application-21147': dict(inputs='1 m segment at depths 2 and 4 m', expected=[2, 1]),
    }

    def mesh_of(obj):
        return obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data

    bpy.context.view_layer.update()
    array_mesh = mesh_of(array)
    centres = sorted(round(sum(array_mesh.vertices[i].co.x for i in p.vertices) / len(p.vertices), 6)
                     for p in array_mesh.polygons)
    controls['application-18397']['actual'] = centres
    controls['application-18684']['actual'] = sorted({round(v.co.z, 6) for v in mesh_of(thick).vertices})
    controls['application-18710']['actual'] = len(mesh_of(divided).polygons)
    ratios = []
    for mode in ('PERSP', 'ORTHO'):
        camera_data.type = mode
        widths = []
        for depth in (2, 4):
            xs = [world_to_camera_view(scene, camera, Vector((x, 0, -depth))).x for x in (-.5, .5)]
            widths.append(xs[1] - xs[0])
        ratios.append(round(widths[0] / widths[1], 6))
    controls['application-21147']['actual'] = ratios
    for control in controls.values():
        control['status'] = 'pass' if control['actual'] == control['expected'] else 'fail'
    return controls


if __name__ == '__main__':
    output = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    controls = run()
    output.write_text(json.dumps(dict(runtime=bpy.app.version_string, controls=controls), indent=2),
                      encoding='utf-8')
    assert all(control['status'] == 'pass' for control in controls.values()), controls
