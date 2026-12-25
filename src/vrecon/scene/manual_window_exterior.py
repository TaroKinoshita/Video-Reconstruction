"""Editable exterior layers and a fixed-camera daylight comparison."""
import json
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
from manual_feedback_01 import box, material
from manual_room_light import build


def facade(prefix, x_range, front, top, rows, columns, masonry, recess, frame):
    left, right = x_range
    width = right - left
    bpy.ops.object.empty_add(location=(0, 0, 0))
    parent = bpy.context.object
    parent.name = prefix

    def part(label, size, location, mat):
        obj = box(prefix + '_' + label, size, location, mat)
        obj.parent = parent
        return obj

    part('Masonry', (width, .5, top), ((left+right)/2, front+.25, top/2), masonry)
    centers = []
    for row in range(rows):
        z = (row+.55)*top/rows
        part(f'FloorBand{row}', (width,.16,.07), ((left+right)/2,front-.04,(row+.06)*top/rows), frame)
        for column in range(columns):
            x = left+(column+.5)*width/columns
            w, h = .60*width/columns, .59*top/rows
            part(f'DarkPane{row}_{column}', (w,.035,h), (x,front-.02,z), recess)
            for dx in (-w/2,w/2):
                part('Jamb', (.075,.16,h-.075), (x+dx,front-.058,z), frame)
            for dz in (-h/2,h/2):
                part('Lintel' if dz > 0 else 'Sill', (w+.075,.16,.075), (x,front-.058,z+dz), frame)
            part('Mullion', (.034,.10,h), (x,front-.05,z), frame)
            centers.append((x,front-.045,z))
    return parent, centers


def main(output):
    output.mkdir(parents=True, exist_ok=True)
    scene, sun, _, haze = build()
    haze.hide_render = True
    camera = scene.camera
    baseline_location = camera.location.copy()
    fill_sky = scene.world.node_tree.nodes['Background']
    fill_sky.inputs['Color'].default_value = (.40,.57,.80,1)
    fill_sky.inputs['Strength'].default_value = .30
    records = []

    def capture(name):
        scene.render.filepath = str(output/(name+'.png'))
        bpy.ops.render.render(write_still=True)
        records.append(dict(case=name,image=scene.render.filepath,resolution=[640,480],render_invocations=1,
                            version=bpy.app.version_string,engine=scene.render.engine,samples=scene.cycles.samples))

    capture('empty_exterior')
    stone = material('ExteriorWarmMasonry',(.44,.25,.13),.79)
    farther = material('ExteriorMutedMasonry',(.24,.28,.31),.82)
    window = material('DarkInsetPanels',(.034,.063,.078),.34)
    trim = material('ExteriorTrim',(.60,.54,.42),.72)
    near, near_centers = facade('NearFacade',(-2.10,1.8),4.8,4.4,3,3,stone,window,trim)
    far, far_centers = facade('FarFacade',(-5,-1.7),8.8,3.65,2,2,farther,window,trim)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    toward_sun = sun.rotation_euler.to_matrix() @ Vector((0,0,1))
    # Start just beyond the outward wall face and sample each aperture pane.
    clearance = []
    for x in (-1.68,-1.27,-.94,-.55):
        for z in (.94,1.29,1.68,2.02):
            hit, _, _, _, blocker, _ = scene.ray_cast(depsgraph, Vector((x,1.81,z)), toward_sun, distance=35)
            clearance.append(dict(x=x,z=z,blocker=blocker.name if hit else None))
    capture('layered_exterior')
    original_points = [Vector((-1.115,1.64,1.48)),Vector(near_centers[3]),Vector(far_centers[2])]

    def project():
        bpy.context.view_layer.update()
        return [list(world_to_camera_view(scene,camera,p)) for p in original_points]

    before = project()
    camera.location.x += .38
    after = project()
    capture('shifted_camera')
    camera.location = baseline_location
    path = output/'window_exterior.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path))
    assert bpy.data.objects['NearFacade'].children and bpy.data.objects['FarFacade'].children
    delta = [(b[0]-a[0])*640 for a,b in zip(before,after)]
    assert abs(delta[0]) > abs(delta[1]) > abs(delta[2])
    observations = dict(records=records,reopened=True,facade_front_y_m=[4.8,8.8],opening_front_y_m=1.64,
        lateral_camera_shift_m=.38,projection_labels=['room_mullion','near_pane','far_pane'],
        projected_points_before=before,projected_points_after=after,sample_points_world=[list(p) for p in original_points],
        horizontal_pixel_shifts=delta,aperture_ray_samples=clearance,
        facade_children={name:len(bpy.data.objects[name].children) for name in ['NearFacade','FarFacade']})
    (output/'observations.json').write_text(json.dumps(observations,indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
