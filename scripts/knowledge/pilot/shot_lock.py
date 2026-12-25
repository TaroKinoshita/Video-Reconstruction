"""Capture a headless Blender benchmark shot and guard later renders."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy


CAMERA_FIELDS = ('type', 'lens', 'ortho_scale', 'sensor_fit', 'sensor_width', 'sensor_height',
                 'shift_x', 'shift_y', 'clip_start', 'clip_end', 'panorama_type')
LIGHT_FIELDS = ('type', 'energy', 'color', 'normalize', 'shape', 'size', 'size_y', 'spread',
                'shadow_soft_size', 'angle', 'spot_size', 'spot_blend', 'use_shadow')
FRAME_FIELDS = ('engine', 'resolution_x', 'resolution_y', 'resolution_percentage',
                'pixel_aspect_x', 'pixel_aspect_y', 'use_border', 'use_crop_to_border',
                'border_min_x', 'border_max_x', 'border_min_y', 'border_max_y', 'film_transparent')


def value(item):
    if isinstance(item, bpy.types.ID):
        return dict(name=item.name_full, file=getattr(item, 'filepath', ''))
    if isinstance(item, float):
        return round(item, 6)
    if isinstance(item, (str, bool, int)) or item is None:
        return item
    return [value(element) for element in item]


def fields(item, names):
    return {name: value(getattr(item, name)) for name in names if hasattr(item, name)}


def tree_state(tree, seen=frozenset()):
    if tree is None or tree in seen:
        return None
    nodes = {}
    for node in sorted(tree.nodes, key=lambda node: node.name):
        scalar = (prop.identifier for prop in node.bl_rna.properties
                  if prop.type in {'BOOLEAN', 'ENUM', 'INT', 'FLOAT', 'STRING'}
                  and not prop.is_readonly and prop.identifier not in {'name', 'label', 'width', 'height',
                                                                      'select', 'hide', 'show_options',
                                                                      'show_preview', 'show_texture'})
        nodes[node.name] = dict(type=node.bl_idname, properties=fields(node, scalar),
                                inputs={socket.identifier: value(socket.default_value) for socket in node.inputs
                                        if not socket.is_linked and hasattr(socket, 'default_value')},
                                outputs={socket.identifier: value(socket.default_value) for socket in node.outputs
                                         if hasattr(socket, 'default_value')})
        if hasattr(node, 'image'):
            nodes[node.name]['image'] = value(node.image)
        if hasattr(node, 'node_tree'):
            nodes[node.name]['group'] = tree_state(node.node_tree, seen | {tree})
    links = sorted([link.from_node.name, link.from_socket.identifier, link.to_node.name, link.to_socket.identifier]
                   for link in tree.links)
    return dict(nodes=nodes, links=links)


def light_collections(layer, parents=()):
    scene_path = (*parents, layer.name)
    collection = layer.collection
    entry = {}
    if any(obj.type == 'LIGHT' for obj in collection.objects):
        entry['/'.join(scene_path)] = dict(excluded=layer.exclude, hidden_render=collection.hide_render)
    for child in layer.children:
        found = light_collections(child, scene_path)
        if found:
            entry['/'.join(scene_path)] = dict(excluded=layer.exclude, hidden_render=collection.hide_render)
            entry.update(found)
    return entry


def capture(scene):
    if not scene.camera:
        raise ValueError('The scene needs an active camera.')
    depsgraph = bpy.context.evaluated_depsgraph_get()
    camera = scene.camera.evaluated_get(depsgraph)
    dof = fields(camera.data.dof, ('use_dof', 'focus_distance', 'aperture_fstop',
                                  'aperture_blades', 'aperture_rotation', 'aperture_ratio'))
    focus = camera.data.dof.focus_object
    if dof['use_dof'] and focus is not None:
        dof['focus_object'] = focus.name_full
        dof['focus_matrix'] = value(focus.evaluated_get(depsgraph).matrix_world)
    lights = {}
    for obj in sorted(scene.objects, key=lambda obj: obj.name_full):
        if obj.type == 'LIGHT':
            evaluated = obj.evaluated_get(depsgraph)
            lights[obj.name_full] = dict(matrix=value(evaluated.matrix_world), hidden_render=obj.hide_render,
                                         collections=sorted(collection.name_full for collection in obj.users_collection),
                                         data=fields(evaluated.data, LIGHT_FIELDS),
                                         use_nodes=getattr(evaluated.data, 'use_nodes', None),
                                         nodes=tree_state(evaluated.data.node_tree))
    world = scene.world.evaluated_get(depsgraph) if scene.world else None
    return dict(schema=1, camera=dict(name=scene.camera.name_full, matrix=value(camera.matrix_world),
                                     data=fields(camera.data, CAMERA_FIELDS), dof=dof),
                lights=lights, light_collections={layer.name: light_collections(layer.layer_collection)
                                                  for layer in scene.view_layers if layer.use},
                world=None if world is None else dict(color=value(world.color), nodes=tree_state(world.node_tree),
                                                      use_nodes=getattr(world, 'use_nodes', None)),
                render=fields(scene.render, FRAME_FIELDS),
                color_management=fields(scene.view_settings, ('view_transform', 'look', 'exposure', 'gamma')),
                display=fields(scene.display_settings, ('display_device',)))


def differences(expected, actual, path=''):
    if isinstance(expected, dict) and isinstance(actual, dict):
        for key in sorted(expected.keys() | actual.keys()):
            full = f'{path}.{key}' if path else key
            if key not in expected or key not in actual:
                yield dict(field=full, expected=expected.get(key), actual=actual.get(key))
            else:
                yield from differences(expected[key], actual[key], full)
    elif expected != actual:
        yield dict(field=path, expected=expected, actual=actual)


def write_new(path, data):
    with path.open('x', encoding='utf-8') as file:
        json.dump(data, file, indent=2)
        file.write('\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('capture', 'check', 'render'))
    parser.add_argument('baseline', type=Path)
    parser.add_argument('--image', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    scene = bpy.context.scene
    state = capture(scene)
    if args.action == 'capture':
        write_new(args.baseline, state)
        print(json.dumps(dict(status='captured', baseline=str(args.baseline))))
        return
    baseline = json.loads(args.baseline.read_text(encoding='utf-8'))
    changes = list(differences(baseline, state))
    report = dict(status='fail' if changes else 'pass', changes=changes)
    print(json.dumps(report))
    if changes:
        raise RuntimeError('Shot state differs from the benchmark baseline.')
    if args.action == 'render':
        if args.image is None or args.image.suffix.lower() != '.png':
            parser.error('render requires --image with a .png filename')
        image = args.image.resolve()
        receipt = image.with_suffix('.shot.json')
        if image.exists() or receipt.exists():
            raise FileExistsError('Use a new render filename for each attempt.')
        scene.render.image_settings.file_format = 'PNG'
        scene.render.filepath = str(image)
        bpy.ops.render.render(write_still=True)
        if not image.is_file():
            raise RuntimeError('Expected Blender to write the benchmark PNG.')
        with image.open('rb') as file:
            digest = hashlib.file_digest(file, 'sha256').hexdigest()
        write_new(receipt, dict(**report, state=state, sha256=digest))


if __name__ == '__main__':
    main()
