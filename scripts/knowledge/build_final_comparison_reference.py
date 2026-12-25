"""Render original grading references from the shared lighthouse blockout."""

import json
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_final_comparison_blockout import aim, box


def material(name, color, roughness=.5, metallic=0, transmission=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    for key, value in {'Base Color': (*color, 1), 'Roughness': roughness,
                       'Metallic': metallic, 'Transmission Weight': transmission}.items():
        shader.inputs[key].default_value = value
    return mat


def finish(obj, mat, radius=0):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    if radius:
        bevel = obj.modifiers.new('Rounded edges', 'BEVEL')
        bevel.width = radius
        bevel.segments = 3
    return obj


def paint_material():
    paint = material('Weathered dark teal enamel', (.032, .19, .16), .46, .22)
    nodes, links = paint.node_tree.nodes, paint.node_tree.links
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 10
    noise.inputs['Detail'].default_value = 4
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = .3
    ramp.color_ramp.elements[0].color = (.013, .085, .066, 1)
    ramp.color_ramp.elements[1].position = .73
    ramp.color_ramp.elements[1].color = (.08, .27, .20, 1)
    links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], nodes.get('Principled BSDF').inputs['Base Color'])
    return paint


def canvas(mat_a, mat_b, mat_c):
    bpy.data.objects.remove(bpy.data.objects['Canvas placeholder'], do_unlink=True)
    profile = [(1.48, 1.044), (1.24, 1.045), (1.16, 1.045), (1.09, 1.026),
               (1.05, .978), (1.045, .91), (1.043, .845), (1.04, .68)]
    width = 32
    verts = []
    for row, (y, z) in enumerate(profile):
        for i in range(width + 1):
            x = i / width * .74
            ripple = math.sin(x * 25) * row / (len(profile) - 1)
            verts.append((-.43 + x, y - .025 * ripple, z + .037 * ripple))
    stride = width + 1
    faces = [(row*stride+i, row*stride+i+1, (row+1)*stride+i+1, (row+1)*stride+i)
             for row in range(len(profile)-1) for i in range(width)]
    mesh = bpy.data.meshes.new('Checked canvas')
    mesh.from_pydata(verts, [], faces)
    obj = bpy.data.objects.new('Canvas tool roll', mesh)
    bpy.context.collection.objects.link(obj)
    for mat in (mat_a, mat_b, mat_c):
        mesh.materials.append(mat)
    for polygon in mesh.polygons:
        row, col = divmod(polygon.index, width)
        polygon.material_index = int(col % 8 < 2) + int(row % 3 == 1)
        polygon.use_smooth = True
    thick = obj.modifiers.new('Canvas thickness', 'SOLIDIFY')
    thick.thickness = .004


def label(text, xyz, size, mat):
    data = bpy.data.curves.new(text, type='FONT')
    data.body = text
    data.size = size
    obj = bpy.data.objects.new(text, data)
    bpy.context.collection.objects.link(obj)
    obj.location = xyz
    obj.rotation_euler.x = math.pi / 2
    finish(obj, mat)


def setup(scene):
    plaster = material('Warm painted plaster', (.51, .49, .43), .86)
    floor = material('Charcoal slate floor', (.13, .16, .17), .74)
    wood = material('Oiled walnut', (.22, .105, .055), .52)
    paint = paint_material()
    brass = material('Brushed bronze', (.50, .26, .10), .32, .76)
    dark = material('Charcoal ABS', (.024, .031, .031), .38)
    ivory = material('Dial paper', (.80, .72, .50), .68)
    glass = material('Clear glazing', (.92, .97, .98), .06, transmission=.94)
    ocean = material('Slate blue ocean', (.048, .17, .24), .33, .24)
    rock = material('Dark basalt', (.11, .13, .15), .92)
    floor_names = ('Floor', 'Exterior water level')
    for name in floor_names:
        finish(scene.objects[name], floor if name == 'Floor' else ocean)
    for obj in list(scene.objects):
        if 'wall' in obj.name:
            finish(obj, plaster)
        if obj.name.startswith('Rock depth marker'):
            bpy.data.objects.remove(obj, do_unlink=True)
    for location, scale in [
        ((-1.10, 5.3, .46), (1.28, .70, .83)),
        ((-2.85, 6.8, .37), (1.23, .62, 1.03)),
        ((-4.60, 9.5, .22), (2.40, 1.06, 1.09)),
    ]:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=location)
        obj = bpy.context.object
        obj.name = 'Exterior basalt'
        obj.scale = scale
        finish(obj, rock)
    finish(scene.objects['Cabinet placeholder'], paint, .035)
    finish(scene.objects['Drawer placeholder'], paint, .014)
    finish(scene.objects['Right bench placeholder'], wood, .04)
    finish(box('Cabinet work surface', (-.95, 1.62, 1.015), (2.49, .94, .05)), wood, .014)
    finish(box('Drawer handle', (-.95, 1.082, .87), (.31, .035, .036)), brass, .015)
    for x in (-1.65, .90, -.375):
        finish(box('Window vertical', (x, 2.76, 1.97), (.075, .14, 1.78)), wood, .008)
    for z in (1.12, 2.82):
        finish(box('Window horizontal', (-.375, 2.76, z), (2.65, .15, .076)), wood, .008)
    finish(box('Window glass', (-.375, 2.81, 1.97), (2.48, .008, 1.66)), glass)
    for name in ('Radio placeholder', 'Closed service panel placeholder'):
        obj = scene.objects[name]
        if name.startswith('Closed'):
            bpy.data.objects.remove(obj, do_unlink=True)
        else:
            # Shrink the case behind the face grille so the gaps stay open.
            obj.location.y = 1.79
            obj.scale.y = .55
            finish(obj, dark, .028)
    for i in range(6):
        finish(box('Louver', (-1.68, 1.523, 1.099 + i*.027), (.25, .085, .014)), paint, .003)
    finish(box('Radio meter card', (-1.37, 1.537, 1.28), (.22, .014, .12)), ivory, .006)
    finish(box('Meter window', (-1.37, 1.521, 1.28), (.23, .008, .125)), glass, .003)
    label('0   5   10', (-1.464, 1.528, 1.29), .027, dark)
    for x in (-1.43, -1.31):
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=.033, depth=.034,
                                          location=(x, 1.54, 1.15), rotation=(math.pi / 2, 0, 0))
        finish(bpy.context.object, dark, .004)
    finish(box('Service hatch', (-1.52, 1.95, 1.22), (.60, .027, .33)), paint, .008)
    for name in ('Work light base placeholder', 'Work light stem placeholder', 'Work light shade placeholder'):
        finish(scene.objects[name], brass if 'shade' not in name else paint, .025)
    canvas(material('Sand canvas', (.48, .35, .22), .91),
           material('Amber check', (.24, .12, .053), .87),
           material('Ink check', (.046, .075, .083), .87))
    scene.objects['Neutral starter area light'].data.energy = 120
    bpy.ops.object.light_add(type='AREA', location=(-1.8, 4.12, 3.32))
    skylight = bpy.context.object
    skylight.data.energy = 1050
    skylight.data.size = 4.5
    skylight.data.color = (.76, .86, 1)
    aim(skylight, (-.7, .2, .8))
    bpy.ops.object.light_add(type='AREA', location=(.96, 1.54, 1.25))
    practical = bpy.context.object
    practical.data.energy = 28
    practical.data.size = .26
    practical.data.color = (1, .61, .32)
    aim(practical, (.68, .99, .75))
    sky = scene.world.node_tree.nodes.get('Background')
    sky.inputs['Color'].default_value = (.58, .69, .81, 1)
    sky.inputs['Strength'].default_value = .46


def main(output):
    scene = bpy.context.scene
    setup(scene)
    camera = scene.camera
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 8
    original = list(camera.location)
    for name in ('reference_main', 'reference_oblique'):
        if name.endswith('oblique'):
            camera.location = (-2.52, -3.32, 2.15)
            aim(camera, (-.58, 1.48, 1.29))
        scene.render.filepath = str(output / f'{name}.png')
        bpy.ops.render.render(write_still=True)
    metadata = dict(runtime=bpy.app.version_string, resolution=[960, 540],
                    main_location=original, auxiliary_location=list(camera.location),
                    auxiliary_target=[-.58, 1.48, 1.29], lens_mm=camera.data.lens)
    (output / 'reference_views.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
