"""Check camera rays through authored slot centres and evaluated plate topology."""

import argparse
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vrecon.scene.check_armrest_throw import evaluated_shape
from vrecon.scene.check_tablecloth_drape import emit


def check(scene, plate, backing, centres):
    dg = bpy.context.evaluated_depsgraph_get()
    _, panel_tree, closed = evaluated_shape(plate, dg, make_tree=True)
    _, backing_tree, _ = evaluated_shape(backing, dg, make_tree=True)
    camera = scene.camera
    if not camera or camera.data.type not in {'PERSP', 'ORTHO'} or not panel_tree or not backing_tree or not centres:
        return dict(status='review', reasons=['Provide a perspective or orthographic camera, evaluated plate and backing meshes, and slot centres.'])
    results = []
    camera_matrix = camera.matrix_world.normalized()
    forward = (camera_matrix.to_quaternion() @ Vector((0, 0, -1))).normalized()
    for xyz in centres:
        centre = Vector(xyz)
        uv = world_to_camera_view(scene, camera, centre)
        if uv.z <= camera.data.clip_start or not (0 <= uv.x <= 1 and 0 <= uv.y <= 1):
            results.append(dict(centre=xyz, outcome='centre outside camera view'))
            continue
        if camera.data.type == 'ORTHO':
            direction = forward
            origin = centre - uv.z * forward
        else:
            origin = camera_matrix.translation
            direction = (centre - origin).normalized()
        depth_factor = direction.dot(forward)
        centre_distance = uv.z / depth_factor
        clip = camera.data.clip_end / depth_factor
        start = camera.data.clip_start / depth_factor
        origin += direction * start
        _, _, _, back_distance = backing_tree.ray_cast(origin, direction, clip - start)
        _, _, _, plate_distance = panel_tree.ray_cast(origin, direction, clip - start)
        if plate_distance is not None and (back_distance is None or plate_distance <= back_distance):
            outcome = 'plate blocks the ray'
        elif back_distance is None:
            outcome = 'ray does not reach backing'
        elif back_distance + start < centre_distance:
            outcome = 'backing is in front of slot centre'
        else:
            outcome = 'open to backing'
        results.append(dict(centre=xyz, outcome=outcome))
    reasons = [] if closed else ['Repair open, nonmanifold or inconsistently wound plate edges.']
    if any(row['outcome'] != 'open to backing' for row in results):
        reasons.append('Check listed slot centres, cutter depth, backing placement and camera visibility.')
    return dict(status='fail' if reasons else 'pass', reasons=reasons, plate_closed=closed, slots=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plate', required=True)
    parser.add_argument('--backing', required=True)
    parser.add_argument('--centre', type=float, nargs=3, action='append', required=True)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    scene = bpy.context.scene
    emit(check(scene, scene.objects[args.plate], scene.objects[args.backing], args.centre), args.output)


if __name__ == '__main__':
    main()
