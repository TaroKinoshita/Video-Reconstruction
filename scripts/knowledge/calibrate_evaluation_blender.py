"""Build objective calibration fixtures for the Mirror and interpolation tasks."""

import json
import sys
from pathlib import Path

import bpy


def mirror_fixture():
    mesh = bpy.data.meshes.new('Single face at positive X')
    mesh.from_pydata([(2, 0, 0), (3, 0, 0), (2, 1, 0)], [], [(0, 1, 2)])
    obj = bpy.data.objects.new('Mirror fixture', mesh)
    bpy.context.collection.objects.link(obj)
    modifier = obj.modifiers.new('X reflection', 'MIRROR')
    modifier.use_axis = (True, False, False)
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return {
        'faces': len(evaluated.data.polygons),
        'x_coordinates': sorted(vertex.co.x for vertex in evaluated.data.vertices),
        'editable_source_faces': len(obj.data.polygons),
    }


def interpolation_fixture():
    scene = bpy.context.scene
    obj = bpy.data.objects.new('Linear versus constant fixture', None)
    bpy.context.collection.objects.link(obj)
    for frame, x in [(1, 0), (11, 10)]:
        obj.location.x = x
        obj.keyframe_insert(data_path='location', index=0, frame=frame)
    data = obj.animation_data
    channelbag = data.action.layers[0].strips[0].channelbag(data.action_slot)
    curve = channelbag.fcurves.find('location', index=0)
    results = {}
    for mode in ('LINEAR', 'CONSTANT'):
        for key in curve.keyframe_points:
            key.interpolation = mode
        curve.update()
        results[mode] = [curve.evaluate(frame) for frame in (1, 6, 11)]
    scene.frame_set(6)
    return results


def main(output):
    mirror = mirror_fixture()
    interp = interpolation_fixture()
    assert mirror == {'faces': 2, 'x_coordinates': [-3, -2, -2, 2, 2, 3], 'editable_source_faces': 1}
    assert interp == {'LINEAR': [0, 5, 10], 'CONSTANT': [0, 0, 10]}
    bpy.ops.wm.save_as_mainfile(filepath=str(output / 'calibration.blend'))
    record = dict(runtime=bpy.app.version_string, mirror=mirror, interpolation=interp)
    (output / 'calibration.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
    print(json.dumps(record))


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
