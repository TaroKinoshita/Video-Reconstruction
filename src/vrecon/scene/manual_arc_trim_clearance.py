"""Fit equal circular-arc intervals with physical gaps and centered ends."""

import json
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
from manual_feedback_01 import area, box, camera, material, mesh, setup


RADIUS = 0.31
HEAD_DIAMETER = 0.034
START = math.radians(25)
END = math.radians(155)
LENGTH = RADIUS * (END - START)
CENTER_Z = 0.10
END_MARGIN = 0.04
GAP = 0.008


def xyz(distance, radius=RADIUS, y=-0.058):
    angle = START + distance / RADIUS
    return radius * math.cos(angle), y, CENTER_Z + radius * math.sin(angle)


def cut_arc_rail(walnut):
    sections = 96
    verts = [xyz(i * LENGTH / sections, radius, y)
             for i in range(sections + 1)
             for radius, y in ((0.276, -0.055), (0.344, -0.055), (0.344, 0), (0.276, 0))]
    faces = [(3, 2, 1, 0)]
    for i in range(sections):
        a = i * 4
        faces.extend((a + j, a + (j + 1) % 4, a + 4 + (j + 1) % 4, a + 4 + j) for j in range(4))
    faces.append(tuple(range(sections * 4, sections * 4 + 4)))
    rail = mesh('Walnut arc with cut ends', verts, faces, walnut)
    bevel = rail.modifiers.new('Eased walnut edges', 'BEVEL')
    bevel.width, bevel.segments = 0.006, 4
    rail.modifiers.new('Weighted normals', 'WEIGHTED_NORMAL')


def measure(objects):
    bpy.context.view_layer.update()
    centers = [tuple(obj.matrix_world.translation) for obj in objects]
    angles = [math.atan2(z - CENTER_Z, x) for x, _, z in centers]
    chords = [math.dist(a, b) for a, b in zip(centers, centers[1:])]
    surface_gaps = [distance - HEAD_DIAMETER for distance in chords]
    return dict(count=len(centers), minimum_head_gap_m=min(surface_gaps),
                negative_neighbor_gaps=sum(gap < 0 for gap in surface_gaps),
                end_center_margins_m=[RADIUS * (angles[0] - START), RADIUS * (END - angles[-1])],
                centers=centers)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    scene = setup('Brass nailheads on a circular rail')
    scene.render.resolution_x, scene.render.resolution_y = 640, 480
    walnut = material('Dark walnut lacquer', (0.102, 0.045, 0.022), 0.34)
    backing = material('Blue woven upholstery', (0.032, 0.092, 0.13), 0.73)
    brass = material('Warm burnished brass', (0.46, 0.245, 0.071), 0.24)
    brass.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.76
    cut_arc_rail(walnut)
    box('Upholstered display panel', (0.85, 0.10, 0.55), (0, 0.06, 0.22), backing)
    camera((0.26, -1.65, 0.66), (0, 0, 0.278), 0.85)
    area((-0.44, -0.67, 1.15), (0, 0, 0.30), 65, 0.74)
    area((0.72, -0.24, 0.50), (0, 0, 0.28), 16, 0.41)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.24
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=HEAD_DIAMETER / 2)
    master = bpy.context.object
    master.data.materials.append(brass)
    for point in master.data.vertices:
        point.co.y *= 0.43
    for face in master.data.polygons:
        face.use_smooth = True
    count_floor = 2 * RADIUS * math.asin((HEAD_DIAMETER + GAP) / (2 * RADIUS))
    intervals = math.floor((LENGTH - 2 * END_MARGIN) / count_floor)
    cases = {
        'crowded': [i * LENGTH / 23 for i in range(24)],
        'one_end_anchored': [i * 0.044 for i in range(math.floor(LENGTH / 0.044) + 1)],
        'fitted': [END_MARGIN + i * (LENGTH - 2 * END_MARGIN) / intervals
                   for i in range(intervals + 1)],
    }
    results = {}
    for name, distances in cases.items():
        objects = []
        for i, distance in enumerate(distances):
            obj = bpy.data.objects.new(f'Brass head {i + 1:02}', master.data)
            scene.collection.objects.link(obj)
            obj.location = xyz(distance)
            objects.append(obj)
        results[name] = measure(objects)
        master.hide_render = True
        scene.render.filepath = str(output / f'{name}.png')
        bpy.ops.render.render(write_still=True)
        if name != 'fitted':
            for obj in objects:
                bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.objects.remove(master, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output / 'arc_trim_clearance.blend'))
    bpy.ops.wm.open_mainfile(filepath=str(output / 'arc_trim_clearance.blend'))
    fitted = sorted((obj for obj in bpy.context.scene.objects if obj.name.startswith('Brass head ')), key=lambda o: o.name)
    assert len({obj.data for obj in fitted}) == 1
    assert measure(fitted) == results['fitted']
    payload = dict(version=bpy.app.version_string, engine='CYCLES', resolution=[640, 480], reopened=True,
                   circular_radius_m=RADIUS, length_m=LENGTH, head_diameter_m=HEAD_DIAMETER,
                   design_min_gap_m=GAP, design_center_end_margin_m=END_MARGIN, minimum_arc_step_m=count_floor,
                   cases=results)
    (output / 'observations.json').write_text(json.dumps(payload, indent=2), encoding='utf-8')


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
