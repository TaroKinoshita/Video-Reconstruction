"""Reuse a fixed animation fixture and change only shutter position."""

import json
import sys
from pathlib import Path

import bpy


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT/'runs/knowledge_pilot/feedback_25/motion_blur_channels.blend'


def main(output):
    output.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    render = scene.render
    assert scene.frame_current == 2 and render.use_motion_blur and render.motion_blur_shutter == .75
    assert render.motion_blur_position == 'CENTER' and scene.objects['DeformMotion'].cycles.use_deform_motion
    records = []
    for position in ('START','END'):
        render.motion_blur_position = position
        scene.frame_set(2)
        render.filepath = str(output/f'shutter_{position.lower()}.png')
        bpy.ops.render.render(write_still=True)
        records.append(dict(case=position.lower(),position=render.motion_blur_position,
                            image=render.filepath,shutter_frames=render.motion_blur_shutter,render_invocations=1))
    data = dict(records=records,version=bpy.app.version_string,engine=render.engine,device=scene.cycles.device,
                samples=scene.cycles.samples,frame=scene.frame_current)
    (output/'observations.json').write_text(json.dumps(data,indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
