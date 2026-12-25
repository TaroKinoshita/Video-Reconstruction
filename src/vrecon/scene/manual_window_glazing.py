"""Controlled closed-pane window renders in the exterior study room."""
import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
from manual_feedback_01 import box, material
from manual_room_light import build
from manual_window_exterior import facade


def main(output):
    output.mkdir(parents=True, exist_ok=True)
    scene, _, _, haze = build()
    haze.hide_render = True
    sky = scene.world.node_tree.nodes['Background']
    sky.inputs['Color'].default_value = (.40, .57, .80, 1)
    sky.inputs['Strength'].default_value = .30
    stone = material('ExteriorWarmMasonry', (.44,.25,.13), .79)
    distant = material('ExteriorMutedMasonry', (.24,.28,.31), .82)
    inset = material('DarkInsetPanels', (.034,.063,.078), .34)
    trim = material('ExteriorTrim', (.60,.54,.42), .72)
    facade('NearFacade', (-2.10,1.8), 4.8, 4.4, 3, 3, stone, inset, trim)
    facade('FarFacade', (-5,-1.7), 8.8, 3.65, 2, 2, distant, inset, trim)
    glazing = bpy.data.materials.new('WindowGlass')
    glazing.use_nodes = True
    tree = glazing.node_tree
    tree.nodes.remove(tree.nodes['Principled BSDF'])
    glass = tree.nodes.new('ShaderNodeBsdfGlass')
    glass.inputs['Color'].default_value = (1,1,1,1)
    glass.inputs['IOR'].default_value = 1.45
    tree.links.new(glass.outputs['BSDF'], tree.nodes['Material Output'].inputs['Surface'])
    panes = []
    for column, (left,right) in enumerate([(-1.83,-1.115),(-1.115,-.40)]):
        for row, (lower,upper) in enumerate([(.78,1.48),(1.48,2.18)]):
            pane = box(f'Glazing_{column}_{row}', (right-left-.044,.006,upper-lower-.044),
                       ((left+right)/2,1.71,(lower+upper)/2), glazing)
            pane.modifiers[0].width = .0004
            panes.append(pane)
    records = []
    cases = [('open', True, .0, True), ('clear', False, .0, True),
             ('rough', False, .22, True), ('clear_shadow_override', False, .0, False)]
    for name, hidden, roughness, shadow in cases:
        for pane in panes:
            pane.hide_render = hidden
            pane.visible_shadow = shadow
        glass.inputs['Roughness'].default_value = roughness
        scene.render.filepath = str(output / f'{name}.png')
        bpy.ops.render.render(write_still=True)
        records.append(dict(case=name,image=scene.render.filepath,render_invocations=1,version=bpy.app.version_string,
            engine=scene.render.engine,device=scene.cycles.device,samples=scene.cycles.samples,
            hide_render=hidden,roughness=roughness,visible_shadow=shadow))
    for pane in panes:
        pane.visible_shadow = True
    file = output / 'clear_glazing.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(file))
    bpy.ops.wm.open_mainfile(filepath=str(file))
    saved = [obj for obj in bpy.context.scene.objects if obj.name.startswith('Glazing_')]
    saved_glass = next(node for node in bpy.data.materials['WindowGlass'].node_tree.nodes if node.type == 'BSDF_GLASS')
    assert len(saved) == 4
    assert all(not obj.hide_render and obj.visible_shadow for obj in saved)
    assert all(abs(obj.dimensions.y-.006) < 1e-6 for obj in saved)
    observations = dict(records=records,reopened=True,pane_thickness_m=.006,
        ior=saved_glass.inputs['IOR'].default_value,pane_meshes=[obj.data.name for obj in saved],
        transmission_bounces=bpy.context.scene.cycles.transmission_bounces,
        reflective_caustics=bpy.context.scene.cycles.caustics_reflective,
        refractive_caustics=bpy.context.scene.cycles.caustics_refractive,
        sun_shadow_caustics=getattr(bpy.data.lights['WindowSun'],'is_caustics_light',None),
        saved_visible_shadow=True)
    (output/'observations.json').write_text(json.dumps(observations,indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
