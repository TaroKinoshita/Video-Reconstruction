"""Fit the contact face of a carved claw to a ball while preserving its relief."""

import json
import sys
from math import cos, dist, pi, sin
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vrecon.scene.manual_armrest_throw import aim
from vrecon.scene.manual_layout import LayoutScene, update


RADIUS = 0.175
BALL_CENTER = Vector((0, 0, RADIUS + 0.004))
STEPS, SIDES = 20, 12


def tube_faces(rings, sides):
    faces = [(j*sides+k, j*sides+(k+1)%sides, (j+1)*sides+(k+1)%sides, (j+1)*sides+k)
             for j in range(rings-1) for k in range(sides)]
    return faces + [tuple(reversed(range(sides))), tuple((rings-1)*sides+k for k in range(sides))]


def sphere(layout, material):
    mesh = layout.data('meshes', 'Ball')
    bm = bmesh.new()
    try:
        bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=RADIUS)
        bm.to_mesh(mesh)
    finally:
        bm.free()
    ball = layout.obj('Ball', mesh)
    ball.location = BALL_CENTER
    ball.data.materials.append(material)
    for face in ball.data.polygons:
        face.use_smooth = True
    return ball


def shaft(layout, material):
    points = []
    for j in range(25):
        t = j/24
        x = -0.037*sin(2*pi*t)+0.05*t
        radius = 0.065+0.067*t*t
        y = 0.035*t
        for k in range(24):
            angle = 2*pi*k/24
            points.append((x+radius*cos(angle), y+0.77*radius*sin(angle), 0.405+0.54*t))
    wood = layout.mesh('CurvedFootShank', points, tube_faces(25, 24), material)
    for face in wood.data.polygons:
        face.use_smooth = True


def claw(layout, azimuth, index, material):
    horizontal = Vector((cos(azimuth), sin(azimuth), 0))
    side = Vector((-sin(azimuth), cos(azimuth), 0))
    points, weights = [], {}
    for j in range(STEPS+1):
        t = j/STEPS
        theta = 0.14+1.89*t
        direction = horizontal*sin(theta)+Vector((0, 0, cos(theta)))
        # A hoof-like controlling profile tapers from the shank to a tile-sized tip.
        height = 0.006+0.032*(1-t)**0.75
        width = 0.006+0.034*(1-t)**0.58
        gap = 0.033+0.012*sin(pi*t)
        for k in range(SIDES):
            turn = 2*pi*k/SIDES
            radial = RADIUS+gap+height*(1-cos(turn))
            point = BALL_CENTER+direction*radial+side*(width*sin(turn))
            point.z += 0.11*(1-t)**5
            points.append(point)
            weight = max(0, cos(turn)) * min(1, max(0, (t-0.18)/0.38))
            if weight:
                weights[j*SIDES+k] = weight
    mesh = layout.mesh(f'CarvedClaw{index+1}', points, tube_faces(STEPS+1, SIDES), material)
    # The radial cross-section frame points along the path, so orient its faces outward.
    for face in mesh.data.polygons:
        face.use_smooth = True
    group = mesh.vertex_groups.new(name='BallContact')
    for i, weight in weights.items():
        group.add([i], weight, 'REPLACE')
    return mesh, group


def evaluated_coordinates(scene, obj):
    with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
        depsgraph = bpy.context.evaluated_depsgraph_get()
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            return [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
        finally:
            evaluated.to_mesh_clear()


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    with LayoutScene() as layout:
        scene = layout.scene
        walnut = layout.material('Warm Walnut', (0.15, 0.055, 0.021))
        ball = sphere(layout, layout.material('Warm Turned Ball', (0.21, 0.118, 0.065)))
        shaft(layout, walnut)
        claws = [claw(layout, angle*pi/180, i, walnut) for i, angle in enumerate((-151, -91, -31))]
        floor = layout.box('Floor', (40, 40, 0.045), layout.material('Floor', (0.2, 0.18, 0.15)))
        floor.location.z = -0.049
        lens = layout.data('cameras', 'FootCamera')
        lens.type, lens.ortho_scale = 'ORTHO', 1.30
        camera = layout.obj('FootCamera', lens)
        camera.location = (0.62, -2.35, 0.82)
        aim(camera, (0, 0, 0.43))
        scene.camera = camera
        light = layout.data('lights', 'Softbox', 'AREA')
        light.energy, light.size = 82, 0.85
        lamp = layout.obj('Softbox', light)
        lamp.location = (-0.65, -1.02, 1.34)
        aim(lamp, (0, 0, 0.30))
        scene.world = layout.data('worlds', 'FootFill')
        scene.world.use_nodes = True
        scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = 0.30
        scene.render.engine = 'CYCLES'
        scene.cycles.device, scene.cycles.samples = 'CPU', 36
        scene.cycles.use_denoising = True
        scene.render.threads_mode, scene.render.threads = 'FIXED', 6
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 640, 480, 100
        scene.render.image_settings.file_format = 'PNG'
        scene.view_settings.view_transform = 'AgX'
        update(layout)
        surface = BVHTree.FromPolygons([ball.matrix_world @ v.co for v in ball.data.vertices],
                                       [tuple(f.vertices) for f in ball.data.polygons])
        strip = [(j*SIDES, j*SIDES+SIDES//2) for j in range(12, 19)]
        shrinkwraps = []
        for obj, _ in claws:
            modifier = obj.modifiers.new('Conform Contact Face', 'SHRINKWRAP')
            modifier.target = ball
            modifier.wrap_method = 'NEAREST_SURFACEPOINT'
            modifier.wrap_mode = 'ABOVE_SURFACE'
            modifier.offset = 0.0007
            shrinkwraps.append(modifier)
        cases = {}
        for name in ('floating', 'full_wrap', 'weighted_contact'):
            for modifier, (_, group) in zip(shrinkwraps, claws):
                modifier.show_viewport = modifier.show_render = name != 'floating'
                modifier.vertex_group = group.name if name == 'weighted_contact' else ''
            update(layout)
            cases[name] = []
            for obj, _ in claws:
                coords = evaluated_coordinates(scene, obj)
                gap = [surface.find_nearest(coords[inner])[3] for inner, _ in strip]
                relief = [surface.find_nearest(coords[outer])[3] for _, outer in strip]
                cases[name].append(dict(object=obj.name, max_contact_clearance_m=max(gap),
                    min_outer_relief_m=min(relief), center_outer=list(coords[strip[len(strip)//2][1]])))
            scene.render.filepath = str(output / f'{name}.png')
            with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
                bpy.ops.render.render(scene=scene.name, write_still=True)
        scene_name = scene.name
        bpy.ops.wm.save_as_mainfile(filepath=str(output / 'claw_contact.blend'), copy=True)
    bpy.ops.wm.open_mainfile(filepath=str(output / 'claw_contact.blend'))
    reopened = bpy.data.scenes[scene_name]
    for original in cases['weighted_contact']:
        obj = reopened.objects[original['object']]
        modifier = obj.modifiers['Conform Contact Face']
        assert modifier.vertex_group == 'BallContact' and modifier.target
        coords = evaluated_coordinates(reopened, obj)
        assert dist(coords[strip[len(strip)//2][1]], original['center_outer']) < 1e-6
    (output / 'observations.json').write_text(json.dumps(dict(version=bpy.app.version_string,
        engine='CYCLES', resolution=[640, 480], reopened=True, offset_m=0.0007, cases=cases),
        indent=2), encoding='utf-8')


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
