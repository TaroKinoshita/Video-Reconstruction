"""Check glazing and curtain occlusion in the same fixed reading-room view."""

import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0,str(Path(__file__).parent))
from manual_feedback_01 import box
from manual_reading_room_curtains import DRAWN, points


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT/'runs/knowledge_pilot/feedback_10/reading_room_curtains.blend'


def build_panes():
    material = bpy.data.materials.new('ReadingRoomClearGlass')
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.remove(tree.nodes['Principled BSDF'])
    glass = tree.nodes.new('ShaderNodeBsdfGlass')
    glass.inputs['Roughness'].default_value = 0
    glass.inputs['IOR'].default_value = 1.45
    tree.links.new(glass.outputs['BSDF'],tree.nodes['Material Output'].inputs['Surface'])
    panes = []
    for column,(left,right) in enumerate([(-1.83,-1.115),(-1.115,-.40)]):
        for row,(lower,upper) in enumerate([(.78,1.48),(1.48,2.18)]):
            pane = box(f'ReadingRoomPane_{column}_{row}',(right-left-.044,.006,upper-lower-.044),
                       ((left+right)/2,1.71,(lower+upper)/2),material)
            pane.modifiers[0].width = .0004
            panes.append(pane)
    return panes


def main(output):
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    scene.cycles.samples = 8
    panes = build_panes()
    curtains = [scene.objects[f'CurtainPanel_{i}'] for i in range(2)]
    open_positions = [[vertex.co.copy() for vertex in panel.data.vertices] for panel in curtains]
    drawn_positions = [list(points(*bounds,sign)) for bounds,sign in zip(DRAWN,(-1,1))]
    records = []
    for name,hide,shadow,drawn in [('open_unglazed',True,True,False),('open_clear',False,True,False),
                                   ('open_override',False,False,False),('drawn_override',False,False,True)]:
        for pane in panes:
            pane.hide_render = hide
            pane.visible_shadow = shadow
        for panel,positions in zip(curtains,drawn_positions if drawn else open_positions):
            assert len(panel.data.vertices) == len(positions)
            for vertex,co in zip(panel.data.vertices,positions):
                vertex.co = co
            panel.data.update()
        scene.render.filepath = str(output/f'{name}.png')
        bpy.ops.render.render(write_still=True)
        records.append(dict(case=name,image=scene.render.filepath,panes_hidden=hide,pane_visible_shadow=shadow,
                            drawn=drawn,render_invocations=1))

    for pane in panes:
        pane.visible_shadow = True
    for panel,positions in zip(curtains,open_positions):
        for vertex,co in zip(panel.data.vertices,positions):
            vertex.co = co
        panel.data.update()
    scene.render.filepath = str(output/'open_clear.png')
    blend = output/'reading_room_glazing.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    scene = bpy.context.scene
    saved = [obj for obj in scene.objects if obj.name.startswith('ReadingRoomPane_')]
    assert len(saved) == 4 and len({obj.data.name for obj in saved}) == 4
    assert all(not obj.hide_render and obj.visible_shadow and abs(obj.dimensions.y-.006)<1e-6 for obj in saved)
    assert all(abs(vertex.co.x-expected.x)<1e-6 for i,coords in enumerate(open_positions)
               for vertex,expected in zip(scene.objects[f'CurtainPanel_{i}'].data.vertices,coords))
    data = dict(records=records,reopened=dict(panes=[obj.name for obj in saved],visible_shadow=True,curtains='open'),
                versions=dict(blender=bpy.app.version_string,engine=scene.render.engine,device=scene.cycles.device),
                samples=scene.cycles.samples,diffuse_bounces=scene.cycles.diffuse_bounces,
                transmission_bounces=scene.cycles.transmission_bounces,ior=1.45,pane_thickness_m=.006)
    (output/'observations.json').write_text(json.dumps(data,indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
