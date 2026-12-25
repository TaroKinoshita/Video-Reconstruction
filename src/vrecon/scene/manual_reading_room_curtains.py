"""Compare curtain coverage and diffuse transmission in the assembled room."""
import json
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0,str(Path(__file__).parent))
from manual_feedback_01 import material, mesh

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT/'runs/knowledge_pilot/feedback_09/final/reading_room.blend'
WIDTH_SEGMENTS = 72
HEIGHT_SEGMENTS = 20
OPEN = [(-2.16,-1.64),(-.58,-.06)]
DRAWN = [(-2.16,-1.13),(-1.10,-.06)]


def points(left, right, side):
    for row in range(HEIGHT_SEGMENTS+1):
        v = row/HEIGHT_SEGMENTS
        for column in range(WIDTH_SEGMENTS+1):
            u = column/WIDTH_SEGMENTS
            phase = math.tau*(7*u+.075*(1-v)*math.sin(math.tau*u))
            y = 1.49 + (.035+.018*(1-v))*math.cos(phase)
            x = left+(right-left)*u + side*.015*(1-v)*math.sin(math.pi*u)
            z = .08+(2.32-.08)*v + .016*(1-v)*math.sin(phase)
            yield (x,y,z)


def fabric():
    mat = material('WindowCurtainFabric',(.50,.29,.135),.74)
    tree = mat.node_tree
    shader = tree.nodes.new('ShaderNodeBsdfTranslucent')
    shader.inputs['Color'].default_value = (.61,.37,.17,1)
    mix = tree.nodes.new('ShaderNodeMixShader')
    tree.links.new(tree.nodes['Principled BSDF'].outputs['BSDF'],mix.inputs[1])
    tree.links.new(shader.outputs['BSDF'],mix.inputs[2])
    tree.links.new(mix.outputs[0],tree.nodes['Material Output'].inputs['Surface'])
    return mat,mix


def curtain(name, interval, side, mat):
    columns = WIDTH_SEGMENTS+1
    faces = []
    for row in range(HEIGHT_SEGMENTS):
        for column in range(WIDTH_SEGMENTS):
            v = row*columns+column
            faces.append((v,v+1,v+columns+1,v+columns))
    obj = mesh(name,list(points(*interval,side)),faces,mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def main(output):
    output.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    rod_material = material('CurtainRodBronze',(.16,.095,.045),.32)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=.016,depth=2.2,
                                        location=(-1.11,1.49,2.348),rotation=(0,math.pi/2,0))
    rod = bpy.context.object
    rod.name = 'CurtainRod'
    rod.data.materials.append(rod_material)
    mat,mix = fabric()
    panels = [curtain(f'CurtainPanel_{i}',interval,side,mat)
              for i,(interval,side) in enumerate(zip(OPEN,[-1,1]))]

    def set_state(intervals,factor):
        mix.inputs[0].default_value = factor
        for obj,interval,side in zip(panels,intervals,[-1,1]):
            for vertex,co in zip(obj.data.vertices,points(*interval,side)):
                vertex.co = co
            obj.data.update()
        bpy.context.view_layer.update()

    records=[]
    for name,intervals,factor in [('open_opaque',OPEN,0),('drawn_opaque',DRAWN,0),
                                  ('drawn_diffuse',DRAWN,.65),('open_diffuse',OPEN,.65)]:
        set_state(intervals,factor)
        scene.render.filepath=str(output/f'{name}.png')
        bpy.ops.render.render(write_still=True)
        records.append(dict(case=name,image=scene.render.filepath,render_invocations=1,version=bpy.app.version_string,
            engine=scene.render.engine,device=scene.cycles.device,samples=scene.cycles.samples,resolution=[640,480],
            fold_count=7,panel_x_m=intervals,translucent_mix=factor))
    path = output/'reading_room_curtains.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path))
    panels=[bpy.data.objects[f'CurtainPanel_{i}'] for i in range(2)]
    mix = next(n for n in bpy.data.materials['WindowCurtainFabric'].node_tree.nodes if n.type=='MIX_SHADER')
    panels_saved = [dict(name=o.name,mesh=o.data.name,vertices=len(o.data.vertices),
                         faces=len(o.data.polygons),bounds=[list(row) for row in o.bound_box]) for o in panels]
    assert len({o.data.name for o in panels}) == 2 and abs(mix.inputs[0].default_value-.65)<1e-6
    assert bpy.data.objects['CurtainRod'].type=='MESH'
    observations = dict(records=records,reopened=True,panels=panels_saved,
                        saved_translucent_mix=mix.inputs[0].default_value,surface='Analytic single-layer fabric')
    (output/'observations.json').write_text(json.dumps(observations,indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
