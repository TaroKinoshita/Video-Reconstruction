"""Reopen the glazing fixture and enable the Cycles shadow-caustic roles."""
import json
import sys
from pathlib import Path

import bpy


def main(output):
    bpy.ops.wm.open_mainfile(filepath=str(output/'clear_glazing.blend'))
    scene = bpy.context.scene
    panes = [obj for obj in scene.objects if obj.name.startswith('Glazing_')]
    floor = bpy.data.objects['Floor']
    sun = bpy.data.lights['WindowSun']
    before = dict(sun=sun.cycles.is_caustics_light,floor=floor.cycles.is_caustics_receiver,
                  panes=[obj.cycles.is_caustics_caster for obj in panes])
    for obj in panes:
        obj.cycles.is_caustics_caster = True
        # Preserve the individual planar face normals at the edges of the slab.
        obj.modifiers.remove(obj.modifiers[0])
        normals = [None] * len(obj.data.loops)
        for polygon in obj.data.polygons:
            polygon.use_smooth = True
            for index in polygon.loop_indices:
                normals[index] = tuple(polygon.normal)
        obj.data.normals_split_custom_set(normals)
        obj.data.update()
    # Measure both variants with the same pane geometry and normals.
    records = []
    for name, enabled in [('flat_slab_roles_off',False),('flat_slab_roles_on',True)]:
        floor.cycles.is_caustics_receiver = enabled
        sun.cycles.is_caustics_light = enabled
        for obj in panes:
            obj.cycles.is_caustics_caster = enabled
        scene.render.filepath = str(output/f'{name}.png')
        bpy.ops.render.render(write_still=True)
        records.append(dict(case=name,image=scene.render.filepath,render_invocations=1,version=bpy.app.version_string,
            engine=scene.render.engine,device=scene.cycles.device,samples=scene.cycles.samples,
            shadow_caustic_roles=enabled,planar_custom_corner_normals=True,pane_bevel=False))
    (output/'caustic_observations.json').write_text(json.dumps(dict(records=records,reopened_roles_before=before),indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
