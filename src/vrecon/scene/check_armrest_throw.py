"""Check evaluated chair-throw drape and penetration in Blender."""

import argparse
import json
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


UP = Vector((0, 0, 1))
RAY = Vector((0.031, 0.019, 1)).normalized()


def evaluated_shape(obj, depsgraph, *, make_tree=False):
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        points = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
        if not make_tree or not mesh.polygons:
            return points, None, False
        faces = [tuple(face.vertices) for face in mesh.polygons]
        bm = bmesh.new()
        try:
            bm.from_mesh(mesh)
            closed = bool(bm.faces) and all(edge.is_manifold and edge.is_contiguous for edge in bm.edges)
        finally:
            bm.free()
        return points, BVHTree.FromPolygons(points, faces), closed
    finally:
        evaluated.to_mesh_clear()


def bounds(points, axis):
    values = [point.dot(axis) for point in points]
    return min(values), max(values)


def penetrations(points, collider_points, tree, tolerance):
    axes = [Vector(axis) for axis in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    extents = [bounds(collider_points, axis) for axis in axes]
    inside = 0
    for point in points:
        if any(value <= lo or value >= hi for value, (lo, hi) in zip(point, extents)):
            continue
        if tree.find_nearest(point, tolerance)[0] is not None:
            continue
        origin = point
        crossings = 0
        while True:
            hit = tree.ray_cast(origin, RAY)[0]
            if hit is None:
                break
            crossings += 1
            origin = hit + RAY * max(tolerance * 0.01, hit.length * 1e-6)
        inside += crossings % 2
    return inside


def check(throw, arm, cross_angle, additional_colliders=(), *, min_drop_fraction=0.25,
          crest_gap_fraction=0.10, tolerance_m=0.0005):
    """Use world +Z as up with a horizontal cross-arm angle in radians."""
    from math import cos, sin

    cross = Vector((cos(cross_angle), sin(cross_angle), 0))
    longitudinal = UP.cross(cross)
    dg = bpy.context.evaluated_depsgraph_get()
    cloth, cloth_tree, _ = evaluated_shape(throw, dg, make_tree=True)
    support, arm_tree, arm_closed = evaluated_shape(arm, dg, make_tree=True)
    if not cloth_tree or not arm_tree:
        raise ValueError('Throw and arm must each have evaluated faces.')
    low, high = bounds(support, cross)
    start, end = bounds(support, longitudinal)
    _, top = bounds(support, UP)
    width = high - low
    if width <= 0 or end <= start or tolerance_m <= 0:
        raise ValueError('Use a positive tolerance and a nondegenerate arm.')
    middle = (low + high) / 2
    crest = []
    for factor in (0.25, 0.375, 0.5, 0.625, 0.75):
        origin = cross * middle + longitudinal * (start + factor * (end - start)) + UP * (top + width)
        arm_hit = arm_tree.ray_cast(origin, -UP)[0]
        cloth_hit = cloth_tree.ray_cast(origin, -UP)[0]
        if arm_hit is not None and cloth_hit is not None:
            crest.append(cloth_hit.z - arm_hit.z)
        else:
            crest.append(None)
    crest_contacts = sum(gap is not None and -tolerance_m <= gap <= width * crest_gap_fraction for gap in crest)
    support_span = end - start
    side_depths = []
    for side in (-1, 1):
        by_section = [0.0, 0.0, 0.0]
        for point in cloth:
            along = (point.dot(longitudinal) - start) / support_span
            within_arm_length = 0.2 <= along <= 0.8
            beyond_side = side * (point.dot(cross) - middle) >= width / 2
            if within_arm_length and beyond_side:
                section = min(2, int((along - 0.2) / 0.2))
                by_section[section] = max(by_section[section], top - point.z)
        side_depths.append(by_section)
    both_sides = all(sum(depth >= width * min_drop_fraction for depth in side) >= 2 for side in side_depths)

    automatic = [obj for obj in bpy.context.view_layer.objects if obj.type == 'MESH'
                 and any(mod.type == 'COLLISION' and (mod.show_viewport or mod.show_render) for mod in obj.modifiers)]
    colliders = {}
    for obj in dict.fromkeys((arm, *additional_colliders, *automatic)):
        if obj == throw:
            continue
        points, tree, closed = ((support, arm_tree, arm_closed) if obj == arm
                                else evaluated_shape(obj, dg, make_tree=True))
        colliders[obj.name] = (dict(status='checked', vertices_inside=penetrations(cloth, points, tree, tolerance_m))
                               if closed else dict(status='unverified_open_or_inconsistent_mesh'))
    failures = [name for name, result in colliders.items() if result.get('vertices_inside', 0)]
    unknown = [name for name, result in colliders.items() if result['status'] != 'checked']
    if failures or not both_sides or crest_contacts < 2:
        status = 'fail'
    else:
        status = 'review' if unknown else 'pass'
    return dict(status=status, throw=throw.name, arm=arm.name, evaluated_vertices=len(cloth),
                arm_width_m=width, crest_gaps_m=crest, crest_contacts=crest_contacts,
                both_sides=both_sides, side_depths_m=side_depths, colliders=colliders,
                penetration_failures=failures, unverified_colliders=unknown,
                thresholds=dict(min_drop_fraction=min_drop_fraction, crest_gap_fraction=crest_gap_fraction,
                                surface_tolerance_m=tolerance_m))


def main():
    from math import radians

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--throw', required=True)
    parser.add_argument('--arm', required=True)
    parser.add_argument('--cross-angle', required=True, type=float, help='Degrees from world +X across the arm.')
    parser.add_argument('--collider', action='append', default=[])
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    objects = bpy.context.view_layer.objects
    result = check(objects[args.throw], objects[args.arm], radians(args.cross_angle),
                   [objects[name] for name in args.collider])
    output = json.dumps(result, indent=2)
    if args.output:
        args.output.write_text(output + '\n', encoding='utf-8')
    print(output)


if __name__ == '__main__':
    main()
