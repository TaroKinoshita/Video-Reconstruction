"""Compare woven materials on the saved Probe B throw without changing its pose."""

import hashlib
import json
import sys
from math import radians
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vrecon.scene.check_armrest_throw import check, evaluated_shape
from vrecon.scene.manual_woven_textile import textile_material


def pose_digest(obj):
    vertices, _, _ = evaluated_shape(obj, bpy.context.evaluated_depsgraph_get())
    return hashlib.sha256(json.dumps([tuple(v) for v in vertices]).encode()).hexdigest()


def assign_rest_uv(source, throw):
    rest = source.data
    frozen = throw.data
    if len(rest.vertices) != len(frozen.vertices) or (
        [tuple(p.vertices) for p in rest.polygons] != [tuple(p.vertices) for p in frozen.polygons]
    ):
        raise ValueError('Rest and frozen cloth polygon indices differ.')
    min_x = min(v.co.x for v in rest.vertices)
    min_y = min(v.co.y for v in rest.vertices)
    uv = frozen.uv_layers.new(name='Rest meters')
    for loop in frozen.loops:
        x, y, _ = rest.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = (x - min_x, y - min_y)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    throw = scene.objects['Throw']
    arm = scene.objects['Chair_ArmRoll_R']
    geometry = pose_digest(throw)
    inspected = check(throw, arm, radians(4))
    if inspected['status'] != 'pass':
        raise RuntimeError(f'Saved throw failed the original check: {inspected}')
    original = throw.data.materials[0].name
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 32
    scene.render.threads_mode, scene.render.threads = 'FIXED', 6
    path = output / 'original.png'
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    pitch = .0056
    assign_rest_uv(scene.objects['Throw_SimSource'], throw)
    material, colour, bump = textile_material(pitch)
    colour.inputs[0].default_value = 1
    throw.data.materials[0] = material
    for name, strength in [('pattern_only', 0), ('woven_throw', .34)]:
        bump.inputs['Strength'].default_value = strength
        scene.render.filepath = str(output / f'{name}.png')
        bpy.ops.render.render(write_still=True)
    assert pose_digest(throw) == geometry
    assert check(throw, arm, radians(4)) == inspected
    bpy.ops.wm.save_as_mainfile(filepath=str(output / 'woven_throw.blend'), copy=True)
    payload = dict(runtime=bpy.app.version_string, engine=scene.render.engine,
                   resolution=[scene.render.resolution_x, scene.render.resolution_y],
                   resolution_percentage=scene.render.resolution_percentage, samples=scene.cycles.samples,
                   original_material=original, new_material=material.name, yarn_pitch_m=pitch,
                   bump_distance_m=pitch * .13, bump_strength=.34, pose_sha256=geometry,
                   geometry_check=inspected, same_geometry_before_after=True,
                   images=['original.png', 'pattern_only.png', 'woven_throw.png'])
    (output / 'observations.json').write_text(json.dumps(payload, indent=2), encoding='utf-8')


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
