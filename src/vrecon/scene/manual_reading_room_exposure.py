"""Export exposure variants from one room render for comparison with local fill."""

import json
import sys
from pathlib import Path

import bpy


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT/'runs/knowledge_pilot/feedback_11/reading_room_light_balance.blend'


def main(output):
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    assert scene.view_settings.exposure == 0 and scene.view_settings.view_transform == 'AgX'
    assert scene.objects['CameraFill'].data.energy == 42
    assert scene.render.image_settings.file_format == 'PNG'
    bpy.ops.render.render()
    render = bpy.data.images['Render Result']
    exports = []
    for exposure in (0, .75, 1, 1.25):
        scene.view_settings.exposure = exposure
        path = output/f'exposure_{exposure:g}.png'
        render.save_render(str(path),scene=scene)
        exports.append(dict(exposure=exposure,image=path.name))
    data = dict(exports=exports,render_invocations=1,engine=scene.render.engine,device=scene.cycles.device,
                version=bpy.app.version_string,samples=scene.cycles.samples,view_transform=scene.view_settings.view_transform,
                look=scene.view_settings.look,gamma=scene.view_settings.gamma)
    (output/'observations.json').write_text(json.dumps(data,indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
