"""Original room fixture and controlled window key, fill and haze comparisons."""
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
from manual_feedback_01 import box, camera, material, setup


def emitter(scene, name, kind, color, energy, position, direction):
    data = bpy.data.lights.new(name, kind)
    data.color = color
    data.energy = energy
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = position
    obj.rotation_euler = Vector(direction).to_track_quat('-Z', 'Y').to_euler()
    return obj


def build():
    scene = setup('RoomLight')
    scene.render.resolution_x = 640
    scene.render.resolution_y = 480
    scene.cycles.samples = 16
    wall = material('Plaster', (.44, .36, .27), .78)
    floor = material('FloorWood', (.22, .135, .068), .48)
    frame = material('PaintedFrame', (.32, .26, .18), .6)
    cloth = material('SageFabric', (.095, .145, .10), .75)
    timber = material('FurnitureWood', (.23, .12, .057), .45)
    box('Floor', (5, 6, .14), (0, -1.2, -.07), floor)
    box('Ceiling', (5, 6, .14), (0, -1.2, 2.77), wall)
    for sign, side in [(-1, 'Left'), (1, 'Right')]:
        box(side + 'Wall', (.15, 6, 2.7), (sign*2.425, -1.2, 1.35), wall)
    box('CameraSideWall', (5, .15, 2.7), (0, -4.125, 1.35), wall)
    x0, x1, z0, z1 = -1.83, -.40, .78, 2.18
    for name, lo, hi in [('WindowLeftPier', -2.35, x0), ('WindowRightPier', x1, 2.35)]:
        box(name, (hi-lo, .16, 2.7), ((lo+hi)/2, 1.72, 1.35), wall)
    for name, lo, hi in [('SillWall', 0, z0), ('Lintel', z1, 2.7)]:
        box(name, (x1-x0, .16, hi-lo), ((x0+x1)/2, 1.72, (lo+hi)/2), wall)
    center = (x0+x1)/2
    for x in [x0, center, x1]:
        box('WindowVertical', (.045, .12, z1-z0), (x, 1.71, (z0+z1)/2), frame)
    for z in [z0, (z0+z1)/2, z1]:
        box('WindowHorizontal', (x1-x0, .12, .045), (center, 1.71, z), frame)
    for x in [.47, 1.23]:
        for y in [.10, .91]:
            box('ChairLeg', (.07, .07, .34), (x, y, .17), timber)
    for name, size, pos in [
        ('Seat', (.88, .92, .23), (.85,.50,.45)),
        ('Back', (.88,.24,.68), (.85,.96,.78)),
        ('ArmLeft', (.16,.87,.22), (.43,.50,.66)),
        ('ArmRight', (.16,.87,.22), (1.27,.50,.66)),
    ]:
        obj = box(name, size, pos, cloth)
        obj.modifiers[0].width = .07
        obj.modifiers[0].segments = 5
    box('TableTop', (.54, .52, .065), (1.76, .68, .64), timber)
    box('TableSupport', (.10, .10, .61), (1.76, .68, .305), timber)
    box('TableFoot', (.36, .36, .055), (1.76, .68, .0275), timber)
    lamp_mat = material('LampShade', (.72,.51,.26), .65)
    shade = lamp_mat.node_tree.nodes['Principled BSDF']
    shade.inputs['Emission Color'].default_value = (1,.45,.12,1)
    shade.inputs['Emission Strength'].default_value = 1.2
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=.18, radius2=.10, depth=.22, location=(1.76,.68,1.08))
    bpy.context.object.name = 'LampShade'
    bpy.context.object.data.materials.append(lamp_mat)
    box('LampStem', (.032,.032,.32), (1.76,.68,.83), timber)
    practical = emitter(scene, 'LampPool', 'POINT', (1,.53,.27), 32, (1.76,.68,.935), (0,0,-1))
    practical.data.shadow_soft_size = .08
    sun = emitter(scene, 'WindowSun', 'SUN', (1,.77,.53), 3.2, (0,0,4), (.57,-1,-.60))
    sun.data.angle = math.radians(.8)
    fill = emitter(scene, 'CameraFill', 'AREA', (.80,.88,1), 42, (-.7,-2.8,2.1), (.3,1,-.48))
    fill.data.shape = 'DISK'
    fill.data.size = 2.5
    cam = camera((-.40,-3.78,1.58), (-.18,1.0,1.23), 4.2)
    cam.data.type = 'PERSP'
    cam.data.lens = 30
    haze_mat = bpy.data.materials.new('BoundedHaze')
    haze_mat.use_nodes = True
    nodes = haze_mat.node_tree.nodes
    nodes.remove(nodes.get('Principled BSDF'))
    scatter = nodes.new('ShaderNodeVolumeScatter')
    scatter.inputs['Density'].default_value = .035
    scatter.inputs['Anisotropy'].default_value = .15
    haze_mat.node_tree.links.new(scatter.outputs['Volume'], nodes.get('Material Output').inputs['Volume'])
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-.25,.78,1.25))
    haze = bpy.context.object
    haze.name = 'HazeRegion'
    haze.dimensions = (3.3,1.6,2.45)
    haze.data.materials.append(haze_mat)
    return scene, sun, fill, haze


def main(output):
    output.mkdir(parents=True, exist_ok=True)
    scene, sun, fill, haze = build()
    cases = [
        ('window_key', (.57,-1,-.60), 42, False),
        ('redirected_key', (.10,-1,-.60), 42, False),
        ('strong_fill', (.57,-1,-.60), 270, False),
        ('bounded_haze', (.57,-1,-.60), 42, True),
    ]
    records = []
    for name, direction, watts, fog in cases:
        sun.rotation_euler = Vector(direction).to_track_quat('-Z','Y').to_euler()
        fill.data.energy = watts
        haze.hide_render = not fog
        start = time.perf_counter()
        scene.render.filepath = str(output / (name + '.png'))
        bpy.ops.render.render(write_still=True)
        result = dict(case=name, image=scene.render.filepath, render_invocations=1,
                      version=bpy.app.version_string, engine=scene.render.engine,
                      device=scene.cycles.device, resolution=[640,480], samples=16, seed=7)
        records.append(dict(result, direction=list(Vector(direction).normalized()),
                            fill_watts=watts, haze=fog, render_seconds=time.perf_counter()-start))
    haze.hide_render = True
    path = output / 'room_light.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path))
    assert bpy.data.objects['CameraFill'].data.energy == 42
    assert bpy.data.objects['HazeRegion'].hide_render
    data = dict(records=records, reopened=True, sun_strength=3.2, sun_angle_degrees=.8,
                aperture_x=[-1.83,-.40], aperture_z=[.78,2.18], aperture_inner_y=1.64,
                practical_watts=32, haze_box_m=[3.3,1.6,2.45], haze_density=.035,
                haze_anisotropy=.15)
    (output/'observations.json').write_text(json.dumps(data,indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
