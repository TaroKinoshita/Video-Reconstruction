"""Compare flat, raised and through-cut vents on one editable equipment panel."""

import json
import sys
from math import cos, pi, sin
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vrecon.scene.manual_armrest_throw import aim
from vrecon.scene.manual_layout import LayoutScene, update


VENT_COUNT, PITCH = 7, 0.034
FACE_Y = -0.20


def build_tools(layout, material):
    vertices, faces = [], []
    for row in range(VENT_COUNT):
        z = 0.165+row*PITCH
        outline = [(side*0.153+0.009*cos(angle), z+0.009*sin(angle))
                   for side, start in ((1,-pi/2),(-1,pi/2))
                   for angle in (start+j*pi/10 for j in range(11))]
        n, start = len(outline), len(vertices)
        vertices.extend((x, y, zz) for y in (-0.221, -0.146) for x,zz in outline)
        faces.extend([tuple(start+i for i in range(n)), tuple(start+n+i for i in reversed(range(n)))])
        faces.extend((start+i, start+n+i, start+n+(i+1)%n, start+(i+1)%n) for i in range(n))
    cutters = layout.mesh('Seven Capsule Cutters', vertices, faces, material)
    cutters.hide_render = True
    cutters.display_type = 'WIRE'
    return cutters


def topology(scene, obj):
    with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        bm = bmesh.new()
        try:
            bm.from_mesh(mesh)
            info = dict(vertices=len(bm.verts), faces=len(bm.faces), nonmanifold_edges=sum(not e.is_manifold for e in bm.edges))
            tree = BVHTree.FromPolygons([evaluated.matrix_world @ v.co for v in mesh.vertices],
                                       [tuple(f.vertices) for f in mesh.polygons])
            return info, tree
        finally:
            bm.free()
            evaluated.to_mesh_clear()


def slot_hits(tree):
    origin_y = FACE_Y-0.18
    forward = Vector((0, 1, 0))
    return [tree.ray_cast(Vector((0, origin_y, 0.165+row*PITCH)), forward, 0.5)[0]
            for row in range(VENT_COUNT)]


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    results = {}
    with LayoutScene() as layout:
        scene = layout.scene
        paint = layout.material('Enamel Green', (0.055, 0.19, 0.105))
        dark = layout.material('Recess Dark Steel', (0.027, 0.031, 0.026))
        plate = layout.box('Motor Front Plate', (0.64, 0.034, 0.39), paint)
        plate.location = (0, FACE_Y+0.017, 0.075)
        baffle = layout.box('Vent Baffle', (0.62, 0.024, 0.35), dark)
        baffle.location = (0, -0.127, 0.090)
        body = layout.box('Motor Housing', (0.645, 0.30, 0.405), paint)
        body.location = (0, 0.035, 0.07)
        body_bevel = body.modifiers.new('Housing Corners', 'BEVEL')
        body_bevel.width, body_bevel.segments = 0.024, 5
        stand = layout.box('Equipment Foot', (0.54, 0.29, 0.067), dark)
        stand.location.y = 0.007
        cutters = build_tools(layout, dark)
        raised = layout.obj('Raised Slot Control', cutters.data)
        raised.scale.y = 0.18
        raised.location.y = -0.169
        cut = plate.modifiers.new('Seven True Vents', 'BOOLEAN')
        cut.operation, cut.solver, cut.object = 'DIFFERENCE', 'EXACT', cutters
        decorate = plate.modifiers.new('Machined Rim', 'BEVEL')
        decorate.width, decorate.segments = 0.002, 3
        floor = layout.box('Bench', (25, 25, 0.045), layout.material('Bench', (0.17, 0.16, 0.145)))
        floor.location.z = -0.047
        lens = layout.data('cameras', 'PanelCamera')
        lens.type, lens.ortho_scale = 'ORTHO', 1.16
        camera = layout.obj('PanelCamera', lens)
        camera.location = (0.62, -1.50, 0.58)
        aim(camera, (0, 0, 0.25))
        scene.camera = camera
        light = layout.data('lights', 'Softbox', 'AREA')
        light.energy, light.size = 82, 0.74
        lamp = layout.obj('Softbox', light)
        lamp.location = (-0.67, -1.02, 1.16)
        aim(lamp, (0, 0, 0.27))
        scene.world = layout.data('worlds', 'HousingFill')
        scene.world.use_nodes = True
        scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = 0.29
        scene.render.engine = 'CYCLES'
        scene.cycles.device, scene.cycles.samples = 'CPU', 36
        scene.cycles.use_denoising = True
        scene.render.threads_mode, scene.render.threads = 'FIXED', 6
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 640, 480, 100
        scene.render.image_settings.file_format = 'PNG'
        scene.view_settings.view_transform = 'AgX'
        update(layout)
        _, baffle_tree = topology(scene, baffle)
        assert all(hit is not None for hit in slot_hits(baffle_tree))
        for name in ('plain_panel', 'raised_slots', 'cut_slots'):
            cut.show_viewport = cut.show_render = name == 'cut_slots'
            raised.hide_render = name != 'raised_slots'
            raised.hide_set(raised.hide_render, view_layer=scene.view_layers[0])
            update(layout)
            info, front_tree = topology(scene, plate)
            front_hits = slot_hits(front_tree)
            _, bars_tree = topology(scene, raised) if name == 'raised_slots' else (None,None)
            bars_hits = slot_hits(bars_tree) if bars_tree else [None]*VENT_COUNT
            results[name] = dict(front=info, panel_center_ray_hits=sum(hit is not None for hit in front_hits),
                raised_center_ray_hits=sum(hit is not None for hit in bars_hits),
                raised_tip_y=min(hit.y for hit in bars_hits if hit is not None) if bars_tree else None,
                backing_center_ray_hits=sum(hit is not None for hit in slot_hits(baffle_tree)))
            scene.render.filepath = str(output / f'{name}.png')
            with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
                bpy.ops.render.render(scene=scene.name, write_still=True)
        cutters.hide_set(True, view_layer=scene.view_layers[0])
        scene_name, plate_name = scene.name, plate.name
        bpy.ops.wm.save_as_mainfile(filepath=str(output / 'recessed_vents.blend'), copy=True)
    bpy.ops.wm.open_mainfile(filepath=str(output / 'recessed_vents.blend'))
    scene = bpy.data.scenes[scene_name]
    plate = scene.objects[plate_name]
    assert plate.modifiers['Seven True Vents'].object is not None
    reopened_info, tree = topology(scene, plate)
    assert reopened_info['nonmanifold_edges'] == 0 and not any(slot_hits(tree))
    (output / 'observations.json').write_text(json.dumps(dict(version=bpy.app.version_string,
        engine='CYCLES', resolution=[640,480], nominal_face_y=FACE_Y, slot_pitch_m=PITCH,
        vent_count=VENT_COUNT, reopened=True, cases=results), indent=2), encoding='utf-8')


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
