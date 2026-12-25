"""Measure local UV anisotropy in evaluated world geometry for square texels."""

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np


def check(obj, layer, aspect=1.0, limit=1.2):
    if obj is None or obj.type != 'MESH':
        return dict(status='review', reason='Select a mesh object.')
    if not math.isfinite(aspect) or aspect <= 0 or not math.isfinite(limit) or limit < 1:
        return dict(status='review', reason='Supply positive width/height and a stretch limit of at least one.')
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.data
    uv = mesh.uv_layers.get(layer)
    if uv is None:
        return dict(status='fail', reason='Missing named UV layer.', layer=layer)
    mesh.calc_loop_triangles()
    if not mesh.loop_triangles:
        return dict(status='review', reason='Mesh has no surface triangles.')
    positions = np.array([tuple(evaluated.matrix_world @ v.co) for v in mesh.vertices])
    coords = np.array([tuple(item.vector) for item in uv.uv]) * [aspect, 1]
    xyz = positions[[tuple(t.vertices) for t in mesh.loop_triangles]]
    st = coords[[tuple(t.loops) for t in mesh.loop_triangles]]
    edges = xyz[:, 1:] - xyz[:, :1]
    delta = st[:, 1:] - st[:, :1]
    if not np.isfinite(delta).all() or not np.isfinite(edges).all():
        return dict(status='fail', reason='Nonfinite UV or position.')
    # Map two texture-space edge vectors to their world-space counterparts.
    valid = np.linalg.matrix_rank(delta) == 2
    surface = np.linalg.matrix_rank(edges) == 2
    usable = valid & surface
    collapsed = int(np.sum(surface & ~valid))
    if not usable.any():
        return dict(status='fail' if collapsed else 'review', reason='No usable triangles.',
                    collapsed_uv_triangles=collapsed)
    jacobian = np.linalg.solve(delta[usable], edges[usable])
    scales = np.linalg.svd(jacobian, compute_uv=False)
    ratios = scales[:, 0] / scales[:, 1]
    violations = int(np.sum(ratios > limit + 1e-6))
    status = 'fail' if collapsed or violations else 'pass'
    if status == 'pass' and not surface.all():
        status = 'review'
    return dict(status=status, object=obj.name, layer=layer, image_aspect=aspect, limit=limit,
                usable_triangles=len(ratios), collapsed_uv_triangles=collapsed,
                degenerate_faces=int(np.sum(~surface)), above_limit=violations,
                peak_ratio=float(ratios.max()), median_ratio=float(np.median(ratios)),
                scope='Named UV coordinates only. Verify shader mapping and intentional distortion separately.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--object', required=True)
    parser.add_argument('--uv', required=True)
    parser.add_argument('--aspect', type=float, default=1)
    parser.add_argument('--limit', type=float, default=1.2)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    result = check(bpy.context.scene.objects.get(args.object), args.uv, args.aspect, args.limit)
    payload = json.dumps(result, indent=2, allow_nan=False)
    if args.output:
        args.output.write_text(payload + '\n', encoding='utf-8')
    print(payload)
