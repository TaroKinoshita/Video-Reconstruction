"""Measure round trim footprint gaps in the plane of an authored circular row."""

import argparse
import sys
from itertools import combinations
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vrecon.scene.check_tablecloth_drape import emit


def check(heads, normal, diameter, minimum_gap=0):
    normal = Vector(normal)
    if len(heads) < 2 or not normal.length or diameter <= 0 or minimum_gap < 0:
        return dict(status='review', reasons=['Provide at least two centred head origins, a plane normal, a positive footprint diameter and a nonnegative minimum gap.'])
    normal.normalize()
    points = [(obj.name, obj.matrix_world.translation.copy()) for obj in heads]
    pairs = []
    for (a, first), (b, second) in combinations(points, 2):
        delta = second - first
        gap = (delta - normal * delta.dot(normal)).length - diameter
        pairs.append(dict(heads=[a, b], gap_world=gap))
    nearest = min(pairs, key=lambda row: row['gap_world'])
    failures = [row for row in pairs if row['gap_world'] < minimum_gap - diameter * 1e-6]
    return dict(status='fail' if failures else 'pass', closest=nearest, required_gap_world=minimum_gap,
                failures=failures, reasons=['Increase spacing or reduce the head diameter.'] if failures else [])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prefix', required=True)
    parser.add_argument('--normal', nargs=3, type=float, required=True)
    parser.add_argument('--diameter', required=True, type=float)
    parser.add_argument('--minimum-gap', type=float, default=0)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    heads = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH' and obj.name.startswith(args.prefix)]
    emit(check(heads, args.normal, args.diameter, args.minimum_gap), args.output)


if __name__ == '__main__':
    main()
