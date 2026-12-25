"""Compare raising the World versus the existing interior fill in a fixed room."""

import json
import math
import sys
from pathlib import Path

import bpy


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT/'runs/knowledge_pilot/feedback_11/reading_room_light_balance.blend'


def main(output):
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    sky = scene.world.node_tree.nodes['Background'].inputs['Strength']
    fill = scene.objects['CameraFill'].data
    original_sky, original_fill = sky.default_value, fill.energy
    settings = dict(version=bpy.app.version_string, engine=scene.render.engine, device=scene.cycles.device,
                    samples=scene.cycles.samples, camera=scene.camera.name, exposure=scene.view_settings.exposure,
                    view_transform=scene.view_settings.view_transform, sun_angle_degrees=math.degrees(scene.objects['WindowSun'].data.angle),
                    lamp_energy=scene.objects['LampPool'].data.energy)
    cases = [('baseline', original_sky, original_fill), ('brighter_world', 1.5, original_fill),
             ('stronger_room_fill', original_sky, 105)]
    records = []
    for name, strength, power in cases:
        sky.default_value, fill.energy = strength, power
        scene.render.filepath = str(output/f'{name}.png')
        bpy.ops.render.render(write_still=True)
        records.append(dict(case=name,image=scene.render.filepath, world_strength=sky.default_value,
                            area_energy=fill.energy, render_invocations=1))

    blend = output/'reading_room_fill_sources.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    scene = bpy.context.scene
    reopened = dict(world_strength=scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value,
                    area_energy=scene.objects['CameraFill'].data.energy)
    assert math.isclose(reopened['world_strength'], original_sky, abs_tol=1e-6)
    assert reopened['area_energy'] == 105
    (output/'observations.json').write_text(
        json.dumps(dict(records=records, settings=settings, reopened=reopened),indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
