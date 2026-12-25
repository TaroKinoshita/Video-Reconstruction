"""Render transform motion and a shape-key edge at the same shutter settings."""

import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0,str(Path(__file__).parent))
from manual_feedback_01 import camera, mesh, setup


def emission():
    mat = bpy.data.materials.new('MotionDiagnosticWhite')
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.remove(tree.nodes['Principled BSDF'])
    light = tree.nodes.new('ShaderNodeEmission')
    tree.links.new(light.outputs[0],tree.nodes['Material Output'].inputs['Surface'])
    return mat


def linear_keys(owner):
    animation = owner.animation_data
    bag = animation.action.layers[0].strips[0].channelbag(animation.action_slot)
    for curve in bag.fcurves:
        for key in curve.keyframe_points:
            key.interpolation = 'LINEAR'


def patch(name, y, material):
    points = [(-.22,y-.10,0),(.22,y-.10,0),(.22,y+.10,0),(-.22,y+.10,0)]
    return mesh(name,points,[(0,1,2,3)],material)


def main(output):
    output.mkdir(parents=True,exist_ok=True)
    scene = setup('MotionBlurChannels')
    scene.render.resolution_x = 640
    scene.render.resolution_y = 400
    scene.cycles.samples = 32
    scene.cycles.use_denoising = False
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0
    scene.render.motion_blur_position = 'CENTER'
    camera((0,0,4),(0,0,0),2.6)
    surface = emission()
    moving = patch('ObjectMotion',.36,surface)
    shape = patch('DeformMotion',-.36,surface)
    moving.cycles.use_motion_blur = True
    shape.cycles.use_motion_blur = True
    shape.cycles.motion_steps = 3
    moving.location.x = -.95
    moving.keyframe_insert(data_path='location',index=0,frame=1)
    moving.location.x = .95
    moving.keyframe_insert(data_path='location',index=0,frame=3)
    shape.shape_key_add(name='Basis',from_mix=False)
    stretch = shape.shape_key_add(name='ExtendRightEdge',from_mix=False)
    for index in (1,2):
        stretch.data[index].co.x += .90
    stretch.value = 0
    stretch.keyframe_insert(data_path='value',frame=1)
    stretch.value = 1
    stretch.keyframe_insert(data_path='value',frame=3)
    linear_keys(moving)
    linear_keys(shape.data.shape_keys)
    scene.frame_set(2)
    assert abs(moving.location.x)<1e-6 and abs(stretch.value-.5)<1e-6
    records = []
    cases = [('shutter_off',False,.25,True),('shutter_quarter',True,.25,True),
             ('shutter_three_quarters',True,.75,True),('deform_blur_off',True,.75,False)]
    for name,blur,shutter,deform in cases:
        scene.render.use_motion_blur = blur
        scene.render.motion_blur_shutter = shutter
        shape.cycles.use_deform_motion = deform
        scene.frame_set(2)
        scene.render.filepath = str(output/f'{name}.png')
        bpy.ops.render.render(write_still=True)
        records.append(dict(case=name,image=scene.render.filepath,blur=blur,shutter_frames=shutter,
                            deform_motion=deform,render_invocations=1))
    shape.cycles.use_deform_motion = True
    scene.render.filepath = str(output/'shutter_three_quarters.png')
    blend = output/'motion_blur_channels.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    scene = bpy.context.scene
    assert scene.frame_current == 2 and scene.render.use_motion_blur and scene.render.motion_blur_shutter == .75
    assert scene.objects['DeformMotion'].cycles.use_deform_motion
    data = dict(records=records,reopened=True,version=bpy.app.version_string,engine=scene.render.engine,
                device=scene.cycles.device,samples=scene.cycles.samples,frame=scene.frame_current,
                position=scene.render.motion_blur_position,deform_motion_steps=scene.objects['DeformMotion'].cycles.motion_steps)
    (output/'observations.json').write_text(json.dumps(data,indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
