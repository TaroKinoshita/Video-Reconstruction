"""Compare directional shadow softness and the practical lamp in the same room."""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / 'runs/knowledge_pilot/feedback_10/reading_room_curtains.blend'
CASES = [('narrow_lamp', False, True), ('wide_lamp', True, True),
         ('narrow_no_lamp', False, False), ('wide_no_lamp', True, False)]


def main(output):
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    sun = scene.objects['WindowSun']
    lamp = scene.objects['LampPool']
    original_angle = sun.data.angle
    original_energy = lamp.data.energy
    wide_angle = math.radians(9)
    assert sun.data.type == 'SUN' and lamp.data.type == 'POINT'
    assert original_energy > 0 and original_angle < wide_angle
    scene.cycles.samples = 32
    records = []
    for name, wide, lit in CASES:
        sun.data.angle = wide_angle if wide else original_angle
        lamp.data.energy = original_energy if lit else 0
        scene.render.filepath = str(output / f'{name}.png')
        bpy.ops.render.render(write_still=True)
        records.append(dict(case=name, image=scene.render.filepath, render_invocations=1,
                            sun_angle_degrees=math.degrees(sun.data.angle), lamp_energy=lamp.data.energy))

    sun.data.angle = wide_angle
    lamp.data.energy = original_energy
    scene.render.filepath = str(output / 'wide_lamp.png')
    blend = output / 'reading_room_light_balance.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    scene = bpy.context.scene
    sun = scene.objects['WindowSun']
    lamp = scene.objects['LampPool']
    assert math.isclose(sun.data.angle, wide_angle, abs_tol=1e-6)
    assert lamp.data.energy == original_energy
    settings = dict(version=bpy.app.version_string, engine=scene.render.engine, device=scene.cycles.device,
                    samples=scene.cycles.samples, camera=scene.camera.name, sun_energy=sun.data.energy,
                    sun_direction=list(sun.matrix_world.to_quaternion() @ Vector((0, 0, -1))),
                    view_transform=scene.view_settings.view_transform, exposure=scene.view_settings.exposure)
    reopened = dict(sun_angle_degrees=math.degrees(sun.data.angle), lamp_energy=lamp.data.energy)
    (output / 'observations.json').write_text(
        json.dumps(dict(records=records, settings=settings, reopened=reopened), indent=2), encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
