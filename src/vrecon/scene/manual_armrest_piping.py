"""Fit an editable upholstery piping path to the rounded arm it follows."""

import json
import sys
from math import cos, pi, sin, sqrt
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vrecon.scene.manual_armrest_throw import aim
from vrecon.scene.manual_claw_surface_contact import tube_faces
from vrecon.scene.manual_curves import CurveScene, curve
from vrecon.scene.manual_layout import update


CORD_RADIUS = 0.0042


def arm_point(t, angle):
    shoulder = sqrt(max(1e-5, 1-((t-0.20)/0.20)**2)) if t < 0.20 else 1
    swell = 0.91+0.12*sin(pi*t)
    return Vector((0.149*shoulder*swell*cos(angle), -0.55+1.10*t,
                   0.562+0.073*shoulder*swell*sin(angle)+0.018*t))


def build_arm(layout, fabric):
    rings, sides = 65, 64
    vertices = [arm_point(0.0005+0.9995*j/(rings-1), -2*pi*k/sides)
                for j in range(rings) for k in range(sides)]
    arm = layout.mesh('Rounded Upholstered Arm', vertices, tube_faces(rings, sides), fabric)
    for face in arm.data.polygons:
        face.use_smooth = len(face.vertices) == 4
    return arm


def guide_path():
    # A U-shaped seam joins two longitudinal runs over the curved nose.
    inner, outer = 0.60, pi-0.60
    samples = [arm_point(0.94-0.775*j/54, inner) for j in range(55)]
    for j in range(1,48):
        u = j/48
        turn = u*u*(3-2*u)
        samples.append(arm_point(0.165-0.130*sin(pi*u), inner+(outer-inner)*turn))
    samples.extend(arm_point(0.165+0.775*j/54, outer) for j in range(55))
    return samples


def fit(surface, guides, offset):
    result = []
    for point in guides:
        nearest, normal, _, distance = surface.find_nearest(point)
        assert distance < 0.013
        result.append(nearest+normal*offset)
    return result


def pipe(layout, name, coords, material, cyclic=False):
    obj = curve(layout, name, coords, cyclic=cyclic)
    obj.data.fill_mode = 'FULL'
    obj.data.bevel_depth = CORD_RADIUS
    obj.data.bevel_resolution = 4
    obj.data.use_fill_caps = not cyclic
    obj.data.materials.append(material)
    return obj


def clearance(surface, points):
    samples = []
    for p in points:
        position, normal, _, _ = surface.find_nearest(p)
        samples.append((p-position).dot(normal))
    return min(samples), max(samples)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    results = {}
    with CurveScene() as layout:
        scene = layout.scene
        fabric = layout.material('Deep Green Upholstery', (0.075, 0.187, 0.112))
        bsdf = fabric.node_tree.nodes.get('Principled BSDF')
        bsdf.inputs['Roughness'].default_value = 0.65
        bsdf.inputs['Sheen Weight'].default_value = 0.12
        cord_material = layout.material('Cord', (0.255, 0.259, 0.145))
        arm = build_arm(layout, fabric)
        post = layout.box('Arm Stand', (0.143, 0.76, 0.45), layout.material('Walnut', (0.10, 0.048, 0.026)))
        post.location = (0, 0.04, 0.053)
        foot = layout.box('Support', (0.23, 0.92, 0.052), post.data.materials[0])
        foot.location.y = 0.035
        ground = layout.box('Floor', (40, 40, 0.045), layout.material('Floor', (0.17, 0.16, 0.145)))
        ground.location.z = -0.047
        lens = layout.data('cameras', 'ArmCamera')
        lens.type, lens.ortho_scale = 'ORTHO', 1.53
        camera = layout.obj('ArmCamera', lens)
        camera.location = (1.63, -2.02, 1.34)
        aim(camera, (0, 0, 0.30))
        scene.camera = camera
        light = layout.data('lights', 'Softbox', 'AREA')
        light.energy, light.size = 218, 1.02
        lamp = layout.obj('Softbox', light)
        lamp.location = (-0.42, -1.65, 2.26)
        aim(lamp, (0, 0, 0.53))
        scene.world = layout.data('worlds', 'ArmFill')
        scene.world.use_nodes = True
        scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = 0.29
        scene.render.engine = 'CYCLES'
        scene.cycles.device, scene.cycles.samples = 'CPU', 36
        scene.cycles.use_denoising = True
        scene.render.threads_mode, scene.render.threads = 'FIXED', 6
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 640, 480, 100
        scene.render.image_settings.file_format = 'PNG'
        scene.view_settings.view_transform = 'AgX'
        update(layout)
        surface = BVHTree.FromPolygons([arm.matrix_world @ v.co for v in arm.data.vertices],
                                       [tuple(f.vertices) for f in arm.data.polygons])
        path = guide_path()
        band = [arm_point(0.11, j*2*pi/96) for j in range(96)]
        for name, guides, offset, cyclic in [('cap_ring', band, 0.002, True),
                ('floating_seam', path, 0.016, False), ('fitted_seam', path, -0.0014, False)]:
            centers = fit(surface, guides, offset)
            cord = pipe(layout, name, centers, cord_material, cyclic)
            if name == 'fitted_seam':
                cord_name = cord.name
                saved_centers = [tuple(p.co) for p in cord.data.splines[0].points]
            depth = clearance(surface, centers)
            mids = [(a+b)*0.5 for a,b in zip(centers, centers[1:])]
            results[name] = dict(control_points=len(centers), cyclic=cyclic, cord_radius_m=CORD_RADIUS,
                centerline_signed_range_m=depth, segment_midpoint_signed_range_m=clearance(surface,mids),
                y_travel_m=max(p.y for p in centers)-min(p.y for p in centers))
            scene.render.filepath = str(output / f'{name}.png')
            with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
                bpy.ops.render.render(scene=scene.name, write_still=True)
            if name != 'fitted_seam':
                cord.hide_render = True
                cord.hide_set(True, view_layer=scene.view_layers[0])
        scene_name = scene.name
        bpy.ops.wm.save_as_mainfile(filepath=str(output / 'armrest_piping.blend'), copy=True)
    bpy.ops.wm.open_mainfile(filepath=str(output / 'armrest_piping.blend'))
    cord = bpy.data.scenes[scene_name].objects[cord_name]
    assert cord.type == 'CURVE' and not cord.data.splines[0].use_cyclic_u
    assert [tuple(p.co) for p in cord.data.splines[0].points] == saved_centers
    (output / 'observations.json').write_text(json.dumps(dict(version=bpy.app.version_string,
        engine='CYCLES', resolution=[640,480], reopened=True, cases=results),
        indent=2), encoding='utf-8')


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
