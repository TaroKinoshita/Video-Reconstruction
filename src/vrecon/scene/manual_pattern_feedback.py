"""Original procedural pattern atlas and matched Cycles render controls."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from manual_feedback_01 import area, box, camera, material, point, render, setup


def motif(x, y):
    """Eight pointed petals plus offset leaves, in centered tile coordinates."""
    angle = np.arctan2(y, x)
    radius = np.hypot(x, y)
    boundary = .19 + .125 * np.cos(4 * angle) ** 2
    flower = radius < boundary
    inner = radius < boundary * .75
    diagonal = (np.abs(x) + np.abs(y)) / 2
    leaves = ((diagonal - .345) / .095) ** 2 + ((np.abs(x) - np.abs(y)) / .085) ** 2 < 1
    palette = np.full((*np.shape(x), 3), (.055, .087, .108), dtype=np.float32)
    palette[flower] = (.57, .33, .13)
    palette[inner] = (.34, .095, .06)
    palette[leaves] = (.41, .32, .15)
    palette[radius < .075] = (.65, .49, .26)
    return palette


def atlas(name, extent, repeat, border=False):
    width, height = extent
    nx, ny = (round(480 * side) for side in extent)
    x, y = np.meshgrid((np.arange(nx) + .5) * width / nx, (np.arange(ny) + .5) * height / ny)
    pattern = motif((x / repeat) % 1 - .5, (y / repeat) % 1 - .5)
    if border:
        edge = np.minimum.reduce((x, width - x, y, height - y))
        along = np.where(np.minimum(x, width-x) < np.minimum(y, height-y), y, x)
        trim = .012 * np.cos(along * np.pi * 2 / .09)
        pattern[edge < .125] = (.085, .039, .035)
        pattern[np.abs(edge - .105 - trim) < .009] = (.55, .35, .16)
        pattern[(edge > .028) & (edge < .036)] = (.55, .35, .16)
    rgba = np.ones((ny, nx, 4), dtype=np.float32)
    rgba[:, :, :3] = pattern
    image = bpy.data.images.new(name, width=nx, height=ny, alpha=True)
    image.pixels.foreach_set(rgba.ravel())
    image.update()
    image.pack()
    return image


def patterned_panel(name, dimensions, location, repeat, *, wall=False, weave=False):
    mat = material(name, (.1, .1, .1), .78)
    obj = box(name, dimensions, location, mat)
    x, y, z = dimensions
    extent = (x, z if wall else y)
    uv = obj.data.uv_layers.new(name='MotifUV')
    for loop in obj.data.loops:
        co = obj.data.vertices[loop.vertex_index].co
        uv.uv[loop.index].vector = (co.x / x + .5, (co.z / z if wall else co.y / y) + .5)
    tree = mat.node_tree
    bsdf = tree.nodes['Principled BSDF']
    uv_node = tree.nodes.new('ShaderNodeUVMap')
    uv_node.uv_map = 'MotifUV'
    tex = tree.nodes.new('ShaderNodeTexImage')
    tex.image = atlas(name + ' original pattern', extent, repeat, border=not wall)
    tex.extension = 'EXTEND'
    tree.links.new(uv_node.outputs['UV'], tex.inputs['Vector'])
    tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    if weave:
        coord = tree.nodes.new('ShaderNodeTexCoord')
        # Axis-aligned crossed waves are a cloth relief approximation.
        waves = []
        for axis in ['X', 'Y']:
            wave = tree.nodes.new('ShaderNodeTexWave')
            wave.bands_direction = axis
            wave.inputs['Scale'].default_value = 95
            tree.links.new(coord.outputs['Object'], wave.inputs['Vector'])
            waves.append(wave)
        combine = tree.nodes.new('ShaderNodeMath')
        combine.operation = 'MULTIPLY'
        for index, wave in enumerate(waves):
            tree.links.new(wave.outputs['Factor'], combine.inputs[index])
        bump = tree.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = .18
        bump.inputs['Distance'].default_value = .00035
        tree.links.new(combine.outputs[0], bump.inputs['Height'])
        tree.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return obj, tex.image


def main(output):
    output.mkdir(parents=True, exist_ok=True)
    scene = setup('PatternStudy')
    floor = material('Floor', (.16,.13,.10))
    box('Floor', (4.6,4,.10), (0,.4,-.055), floor)
    wall, wall_image = patterned_panel('PrintedPaper', (4.2,.12,2.4), (0,1.8,1.2), .46, wall=True)
    rug, rug_image = patterned_panel('Rug', (2.1,1.4,.022), (0,0,.013), .34, weave=True)
    area((-2,-2.4,3.8),(0,.2,.6),750,3.2)
    cam = camera((2.55,-4.5,2.9),(0,.65,.82),4.4)
    records = [render(scene,output,'room_scale')]
    cam.location = (.55,-1.2,.7)
    point(cam, (0,-.43,.02))
    cam.data.ortho_scale = .68
    records.append(render(scene, output, 'detail_weave'))
    bsdf = rug.data.materials[0].node_tree.nodes['Principled BSDF']
    tree = rug.data.materials[0].node_tree
    normal_link = bsdf.inputs['Normal'].links[0]
    bump = normal_link.from_node
    tree.links.remove(normal_link)
    records.append(render(scene, output, 'detail_print_only'))
    tree.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    bpy.ops.wm.save_as_mainfile(filepath=str(output/'pattern_study.blend'))
    bpy.ops.wm.open_mainfile(filepath=str(output/'pattern_study.blend'))
    surfaces = {}
    for name, repeat in [('Rug', .34), ('PrintedPaper', .46)]:
        obj = bpy.data.objects[name]
        tree = obj.data.materials[0].node_tree
        texture = next(n for n in tree.nodes if n.type == 'TEX_IMAGE')
        uv = texture.inputs['Vector'].links[0].from_node.uv_map
        assert uv in obj.data.uv_layers and texture.image.packed_file
        surfaces[name] = dict(dimensions=list(obj.dimensions), pattern_pitch_m=repeat,
            atlas_pixels=list(texture.image.size), packed=True, uv=uv,
            bump_connected=tree.nodes['Principled BSDF'].inputs['Normal'].is_linked)
    (output/'observations.json').write_text(json.dumps(dict(records=records, surfaces=surfaces,
        saved_file_reopened=True, scope='Synthetic repeat, horizontal rug and vertical wallpaper diagnostic.'),indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
