"""Check evaluated tabletop cloth coverage, visible drops and vertex penetration."""

import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vrecon.scene.check_armrest_throw import evaluated_shape, penetrations


def emit(result, output):
    payload = json.dumps(result, indent=2)
    if output:
        output.write_text(payload + '\n', encoding='utf-8')
    print(payload)


def check(cloth, table, sides, min_drop_fraction=.12, tolerance=.0005, colliders=()):
    dg = bpy.context.evaluated_depsgraph_get()
    points, cloth_tree, _ = evaluated_shape(cloth, dg, make_tree=True)
    support, table_tree, closed = evaluated_shape(table, dg, make_tree=True)
    if not cloth_tree or not table_tree or not sides or min_drop_fraction <= 0 or tolerance <= 0:
        return dict(status='review', reasons=['Provide evaluated meshes, visible sides and positive tolerances.'])
    lo = [min(v[i] for v in support) for i in range(3)]
    hi = [max(v[i] for v in support) for i in range(3)]
    span = min(hi[i] - lo[i] for i in (0, 1))
    if span <= tolerance:
        return dict(status='review', reasons=['Table footprint is degenerate.'])
    top = hi[2]
    center = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, top + span))
    hit = cloth_tree.ray_cast(center, Vector((0, 0, -1)))[0]
    gap = hit.z - top if hit is not None else None
    reasons = []
    if gap is None or not -tolerance <= gap <= span * .10:
        reasons.append('Cloth misses the table centre or floats too far above the top.')
    drops = {}
    for side in sides:
        axis = 'xy'.index(side[0])
        other = 1 - axis
        edge = hi[axis] if side[1] == '+' else lo[axis]
        sign = 1 if side[1] == '+' else -1
        lengths = [0.0, 0.0, 0.0]
        for point in points:
            cross = (point[other] - lo[other]) / (hi[other] - lo[other])
            if .2 <= cross <= .8 and sign * (point[axis] - edge) >= -max(tolerance, .03 * span):
                segment = min(2, int((cross - .2) / .2))
                lengths[segment] = max(lengths[segment], top - point.z)
        drops[side] = lengths
        if sum(depth >= span * min_drop_fraction for depth in lengths) < 2:
            reasons.append(f'Insufficient drop across the {side} edge. Check stiffness and overhang.')
    counts = {}
    for obj in dict.fromkeys((table, *colliders)):
        shape, tree, valid = (support, table_tree, closed) if obj == table else evaluated_shape(obj, dg, make_tree=True)
        counts[obj.name] = penetrations(points, shape, tree, tolerance) if valid else None
    if any(count for count in counts.values()):
        reasons.append('Cloth vertices penetrate the listed closed colliders. Check the cache and collision setup.')
    unknown = [name for name, count in counts.items() if count is None]
    status = 'fail' if reasons else 'review' if unknown else 'pass'
    if unknown:
        reasons.append('Use closed, consistently wound colliders to test interiors.')
    return dict(status=status, reasons=reasons, centre_gap_world=gap, drops_world=drops,
                min_drop_world=span * min_drop_fraction, vertices_inside=counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cloth', required=True)
    parser.add_argument('--table', required=True)
    parser.add_argument('--side', choices=('x+', 'x-', 'y+', 'y-'), action='append', required=True)
    parser.add_argument('--collider', action='append', default=[])
    parser.add_argument('--min-drop-fraction', type=float, default=.12)
    parser.add_argument('--tolerance', type=float, default=.0005, help='Surface tolerance in world units.')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    objs = bpy.context.scene.objects
    emit(check(objs[args.cloth], objs[args.table], args.side, args.min_drop_fraction, args.tolerance,
               [objs[name] for name in args.collider]), args.output)


if __name__ == '__main__':
    main()
