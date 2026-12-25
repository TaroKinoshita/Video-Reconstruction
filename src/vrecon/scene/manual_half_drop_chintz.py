"""Generate original floral print and compare lattice, half-drop, and varied repeats."""

import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vrecon.scene.manual_armrest_throw import aim
from vrecon.scene.manual_layout import LayoutScene, update


WIDTH, HEIGHT = 2.12, 1.66
PITCH = 0.34
PIVOT_SEED = 437
GRID = 32


def floral_motif(x, y):
    """Asymmetric sprig with an overlapping petal rosette, bud, and leaves."""
    color = np.empty((*x.shape, 3), dtype=np.float32)
    color[:] = (0.53, 0.455, 0.33)
    ink = np.zeros(x.shape, dtype=bool)

    def paint(mask, rgb):
        ink[mask] = True
        color[mask] = rgb

    def ellipse(cx, cy, rx, ry, angle, rgb):
        dx, dy = x-cx, y-cy
        along = np.cos(angle)*dx+np.sin(angle)*dy
        across = -np.sin(angle)*dx+np.cos(angle)*dy
        paint((along/rx)**2+(across/ry)**2 <= 1, rgb)

    def stem(a, b, radius, rgb):
        dx, dy = b[0]-a[0], b[1]-a[1]
        t = np.clip(((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy), 0, 1)
        paint((x-a[0]-t*dx)**2+(y-a[1]-t*dy)**2 < radius*radius, rgb)

    stem((-0.15, -0.29), (-0.05, 0.105), 0.012, (0.075, 0.15, 0.065))
    stem((-0.10, -0.13), (0.175, 0.17), 0.009, (0.095, 0.18, 0.077))
    ellipse(-0.175, -0.165, 0.104, 0.043, -0.58, (0.085, 0.17, 0.078))
    ellipse(0.018, -0.19, 0.114, 0.047, 0.38, (0.105, 0.21, 0.078))
    ellipse(0.143, -0.035, 0.093, 0.035, 0.64, (0.16, 0.235, 0.084))
    ellipse(0.190, 0.155, 0.055, 0.042, 0.70, (0.42, 0.105, 0.090))
    ellipse(0.212, 0.179, 0.026, 0.025, 0.20, (0.62, 0.22, 0.17))
    petals = [(0.8, 0.086), (2.05, 0.074), (3.15, 0.087), (4.38, 0.065), (5.43, 0.076)]
    for angle, radius in petals:
        ellipse(-0.07+radius*np.cos(angle), 0.093+radius*np.sin(angle), 0.074, 0.058,
                angle+0.25, (0.44, 0.091, 0.099))
        ellipse(-0.07+radius*np.cos(angle), 0.093+radius*np.sin(angle), 0.052, 0.036,
                angle+0.63, (0.65, 0.233, 0.215))
    ellipse(-0.071, 0.097, 0.055, 0.041, 0.46, (0.38, 0.071, 0.074))
    ellipse(-0.085, 0.107, 0.038, 0.018, 0.48, (0.74, 0.31, 0.245))
    return color, ink


def atlas(name, stagger, vary):
    nx, ny = 1136, 896
    xx, yy = np.meshgrid((np.arange(nx)+0.5)*WIDTH/nx/PITCH, (np.arange(ny)+0.5)*HEIGHT/ny/PITCH)
    col = np.floor(xx).astype(np.int32)
    shift = (col % 2)*stagger
    offset_y = yy-shift
    row = np.floor(offset_y).astype(np.int32)
    x, y = xx-col-0.5, offset_y-row-0.5
    rng = np.random.default_rng(PIVOT_SEED)
    angle_table = rng.uniform(-np.pi/10, np.pi/10, (16, 16))
    scale_table = rng.uniform(0.88, 1.10, (16, 16))
    if vary:
        angle, scale = angle_table[col, row+1], scale_table[col, row+1]
        x, y = (np.cos(angle)*x+np.sin(angle)*y)/scale, (-np.sin(angle)*x+np.cos(angle)*y)/scale
    rgb, painted = floral_motif(x, y)
    # Reserve room for every motif inside its own local cell; accidental clipping
    # at staggered boundaries would create false stripes.
    edge = (abs(xx-col-0.5)>0.475) | (abs(offset_y-row-0.5)>0.475)
    assert not np.any(painted & edge)
    rgba = np.ones((ny, nx, 4), dtype=np.float32)
    rgba[:, :, :3] = rgb
    image = bpy.data.images.new(name, width=nx, height=ny, alpha=True)
    image.pixels.foreach_set(rgba.ravel())
    image.update()
    image.pack()
    return image, dict(width_px=nx, height_px=ny, ink_fraction=float(np.mean(painted)),
        odd_column_vertical_shift_m=stagger*PITCH, angle_bound_deg=18 if vary else 0,
        scale_bound=[0.88,1.10] if vary else [1,1], sampled_cell_edge_ink=0)


def panel(layout, source):
    with bpy.data.libraries.load(str(source)) as (_, destination):
        destination.objects = ['EditableGatheredPanel']
    obj = destination.objects[0]
    layout.scene.collection.objects.link(obj)
    layout.owned['objects'].append(obj)
    layout.owned['meshes'].append(obj.data)
    assert len(obj.data.vertices) == (GRID+1)**2
    uv = obj.data.uv_layers.new(name='ClothRestUV')
    for loop in obj.data.loops:
        row, col = divmod(loop.vertex_index, GRID+1)
        uv.uv[loop.index].vector = (col/GRID, row/GRID)
    mat = layout.material('Original Chintz', (0.53, 0.455, 0.33))
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    graph = mat.node_tree
    tex = graph.nodes.new('ShaderNodeTexImage')
    tex.label = 'Packed print from uncompressed cloth coordinates'
    tex.extension = 'EXTEND'
    uv_node = graph.nodes.new('ShaderNodeUVMap')
    uv_node.uv_map = uv.name
    shader = graph.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = 0.75
    shader.inputs['Sheen Weight'].default_value = 0.18
    graph.links.new(uv_node.outputs['UV'], tex.inputs['Vector'])
    graph.links.new(tex.outputs['Color'], shader.inputs['Base Color'])
    return obj, tex


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    results = {}
    source = output.parent / 'feedback_35' / 'gathered_curtain.blend'
    with LayoutScene() as layout:
        scene = layout.scene
        obj, tex = panel(layout, source)
        wall = layout.box('BackWall', (4, 0.08, 3.0), layout.material('Warm Wall', (0.195, 0.165, 0.123)))
        wall.location.y = 0.31
        rail_material = layout.material('Rail', (0.12, 0.073, 0.034))
        rail = layout.box('Rail', (2.23, 0.045, 0.045), rail_material)
        rail.location.z = 1.92
        for i,col in enumerate(range(0, GRID+1, 4)):
            clip = layout.box(f'CurtainClip{i+1}', (0.021, 0.035, 0.060), rail_material)
            clip.location = obj.matrix_world @ obj.data.vertices[GRID*(GRID+1)+col].co
            clip.location.z -= 0.014
        lens = layout.data('cameras', 'PatternCamera')
        lens.type, lens.ortho_scale = 'ORTHO', 3.03
        camera = layout.obj('PatternCamera', lens)
        camera.location = (0.75, -4.1, 1.35)
        aim(camera, (0, 0, 1.03))
        scene.camera = camera
        light = layout.data('lights', 'Softbox', 'AREA')
        light.energy, light.size = 335, 2.1
        lamp = layout.obj('Softbox', light)
        lamp.location = (-1.36, -2.05, 2.58)
        aim(lamp, (0, 0, 1.05))
        scene.world = layout.data('worlds', 'ChintzFill')
        scene.world.use_nodes = True
        scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = 0.35
        scene.render.engine = 'CYCLES'
        scene.cycles.device, scene.cycles.samples = 'CPU', 36
        scene.cycles.use_denoising = True
        scene.render.threads_mode, scene.render.threads = 'FIXED', 6
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 640, 480, 100
        scene.render.image_settings.file_format = 'PNG'
        scene.view_settings.view_transform = 'AgX'
        update(layout)
        for name, shift, vary in [('aligned', 0, False), ('half_drop', 0.5, False), ('varied_half_drop', 0.5, True)]:
            image, result = atlas(name, shift, vary)
            tex.image = image
            results[name] = result
            scene.render.filepath = str(output / f'{name}.png')
            with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
                bpy.ops.render.render(scene=scene.name, write_still=True)
        scene_name, obj_name = scene.name, obj.name
        probe_indices = [4*i for i in range(0, image.size[0]*image.size[1], 409)]
        print_samples = [tuple(image.pixels[i:i+3]) for i in probe_indices]
        bpy.ops.wm.save_as_mainfile(filepath=str(output / 'half_drop_chintz.blend'), copy=True)
    bpy.ops.wm.open_mainfile(filepath=str(output / 'half_drop_chintz.blend'))
    obj = bpy.data.scenes[scene_name].objects[obj_name]
    assert obj.data.uv_layers.get('ClothRestUV') is not None
    tex = next(n for n in obj.data.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE')
    assert tex.image.name == 'varied_half_drop' and tex.image.packed_file
    reopened_samples = [tuple(tex.image.pixels[i:i+3]) for i in probe_indices]
    packed_error = max(abs(a-b) for expected, actual in zip(print_samples, reopened_samples)
                       for a,b in zip(expected, actual))
    assert packed_error < 0.006, packed_error
    report = dict(version=bpy.app.version_string, engine='CYCLES', resolution=[640,480], reopened=True,
        repeat_pitch_m=PITCH, source_dimensions_m=[WIDTH,HEIGHT], seed=PIVOT_SEED,
        packed_atlas_max_sample_error=packed_error, cases=results)
    (output / 'observations.json').write_text(json.dumps(report,indent=2),encoding='utf-8')


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--') + 1]).resolve())
