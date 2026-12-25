"""Render a short camera-motion diagnostic of the saved woven chair fixture."""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    camera = scene.camera
    initial_location = camera.location.copy()
    scene.frame_start, scene.frame_end = 1, 12
    scene.render.fps, scene.render.fps_base = 24, 1
    scene.cycles.device, scene.cycles.samples = 'CPU', 16
    scene.render.threads_mode, scene.render.threads = 'FIXED', 6
    scene.cycles.seed = 0
    scene.cycles.use_animated_seed = False
    scene.render.use_motion_blur = False
    delta = Vector((.035, .035, 0))
    for frame, location in ((1, initial_location - delta), (12, initial_location + delta)):
        camera.location = location
        camera.keyframe_insert(data_path='location', frame=frame)
    action = camera.animation_data.action
    slot = camera.animation_data.action_slot
    for curve in action.layers[0].strips[0].channelbag(slot).fcurves:
        for key in curve.keyframe_points:
            key.interpolation = 'LINEAR'
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = str(output / 'frame_')
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(output / 'woven_throw_motion.blend'), copy=True)
    camera_path = []
    for frame in range(1, 13):
        scene.frame_set(frame)
        camera_path.append(list(camera.location))
    assert (Vector(camera_path[-1]) - Vector(camera_path[0])).length > .09
    bpy.ops.render.render(animation=True)
    payload = dict(runtime=bpy.app.version_string, resolution=[640, 480], fps=24, frames=12,
                   camera_path=camera_path, samples=16, seed=0, motion_blur=False)
    (output / 'motion.json').write_text(json.dumps(payload, indent=2), encoding='utf-8')


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
