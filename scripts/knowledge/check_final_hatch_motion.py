"""Verify sampled radio hatch motion after loading a submitted blend."""

import json
import math
import sys
from pathlib import Path

import bpy


FRAMES = (1, 24, 48, 72)


def check(scene, hinge):
    matrices = []
    for frame in FRAMES:
        scene.frame_set(frame)
        obj = hinge.evaluated_get(bpy.context.evaluated_depsgraph_get())
        matrices.append(obj.matrix_world.copy())
    origin = matrices[0].translation
    rotation = matrices[0].to_quaternion()
    angles = [min(angle, 360 - angle) for angle in
              (math.degrees(rotation.rotation_difference(m.to_quaternion()).angle) for m in matrices)]
    drift = max((m.translation - origin).length for m in matrices)
    closed_to_open = 15 <= angles[1] <= 55 and abs(angles[2] - 68) <= 3
    held = abs(angles[3] - angles[2]) <= 1
    return dict(status='pass' if closed_to_open and held and drift <= .002 else 'fail',
                frames=list(FRAMES), angles_degrees=angles, maximum_pivot_drift_m=drift,
                closed_to_open=closed_to_open, held=held,
                scope='Sampled hinge motion only. Inspect the panel and clearances in the reopened blend.')


def reference():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    hinge = bpy.data.objects.new('RadioHatchHinge', None)
    bpy.context.collection.objects.link(hinge)
    hinge.location = (-1.82, 1.95, 1.22)
    for frame, angle in [(1, 0), (48, 68), (72, 68)]:
        hinge.rotation_euler.z = math.radians(angle)
        hinge.keyframe_insert(data_path='rotation_euler', index=2, frame=frame)
    data = hinge.animation_data
    curve = data.action.layers[0].strips[0].channelbag(data.action_slot).fcurves.find('rotation_euler', index=2)
    for point in curve.keyframe_points:
        point.interpolation = 'LINEAR'
    curve.update()
    return scene, hinge


if __name__ == '__main__':
    index = sys.argv.index('--') + 1
    output = Path(sys.argv[index]).resolve()
    if '--reference' in sys.argv[index + 1:]:
        scene, hinge = reference()
    else:
        scene, hinge = bpy.context.scene, bpy.data.objects.get('RadioHatchHinge')
    result = check(scene, hinge) if hinge else dict(status='fail', reason='RadioHatchHinge is missing.')
    output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))
