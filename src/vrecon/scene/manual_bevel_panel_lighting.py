"""Render the measured panel cases from one view with a visible inlay material."""

import json
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0,str(Path(__file__).parent))
from manual_feedback_01 import camera, material
from manual_room_light import emitter


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT/'runs/knowledge_pilot/feedback_20/panel_bevel_cases.blend'
CASES = ('narrow_clamped','narrow_smaller','wider_strip')


def main(output):
    output.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    wood = material('PanelWalnut',(.23,.115,.052),.36)
    inlay = material('DarkInlay',(.042,.023,.013),.47)
    panels = list(scene.objects)
    for obj in panels:
        obj.location = (0,0,0)
        obj.data.materials[0] = wood
        obj.data.materials[1] = inlay
        obj.data.materials[2] = wood
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.cycles.seed = 7
    scene.render.resolution_x = 640
    scene.render.resolution_y = 480
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = 0
    scene.world = bpy.data.worlds.new('PanelPreviewWorld')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .35
    sun = emitter(scene,'GrazingKey','SUN',(1,.90,.77),2,(0,0,1),(0,.64,-.77))
    sun.data.angle = math.radians(14)
    camera((.50,-.62,.45),(.50,.024,.094),.22)
    records = []
    for case in CASES:
        for panel in panels:
            panel.hide_render = panel.name != case
        scene.render.filepath = str(output/f'{case}.png')
        bpy.ops.render.render(write_still=True)
        records.append(dict(case=case,image=scene.render.filepath,render_invocations=1))

    for panel in panels:
        visible = panel.name == 'narrow_smaller'
        panel.hide_render = not visible
        panel.hide_set(not visible)
    scene.render.filepath = str(output/'narrow_smaller.png')
    path = output/'panel_bevel_visual.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene
    assert scene.camera and not scene.objects['narrow_smaller'].hide_render
    assert all(scene.objects[name].hide_render for name in CASES if name != 'narrow_smaller')
    data = dict(records=records,reopened=True,version=bpy.app.version_string,engine=scene.render.engine,
                device=scene.cycles.device,samples=scene.cycles.samples,view=scene.view_settings.view_transform,
                ortho_scale=scene.camera.data.ortho_scale)
    (output/'observations.json').write_text(json.dumps(data,indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
