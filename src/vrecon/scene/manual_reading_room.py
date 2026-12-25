"""Reassemble original study assets in an editable diagnostic room."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).parent))
from manual_feedback_01 import material, point
from manual_room_light import build
from manual_window_exterior import facade


ROOT = Path(__file__).resolve().parents[3]
PILOT = ROOT/'runs/knowledge_pilot'


def append_group(scene, filename, name, select, offset, rotation=0):
    collection = bpy.data.collections.new(name)
    scene.collection.children.link(collection)
    with bpy.data.libraries.load(str(PILOT/filename),link=False) as (source, target):
        target.objects = [key for key in source.objects if select(key)]
    parent = bpy.data.objects.new(name+'_Placement',None)
    collection.objects.link(parent)
    for obj in target.objects:
        assert obj is not None and obj.parent is None
        collection.objects.link(obj)
        obj.parent = parent
    parent.location = offset
    parent.rotation_euler.z = rotation
    bpy.context.view_layer.update()
    return collection


def exterior(scene):
    sky = scene.world.node_tree.nodes['Background']
    sky.inputs['Color'].default_value = (.40,.57,.80,1)
    sky.inputs['Strength'].default_value = .30
    stone = material('ExteriorWarmMasonry',(.44,.25,.13),.79)
    distant = material('ExteriorMutedMasonry',(.24,.28,.31),.82)
    inset = material('DarkInsetPanels',(.034,.063,.078),.34)
    trim = material('ExteriorTrim',(.60,.54,.42),.72)
    facade('NearFacade',(-2.10,1.8),4.8,4.4,3,3,stone,inset,trim)
    facade('FarFacade',(-5,-1.7),8.8,3.65,2,2,distant,inset,trim)


def main(output):
    output.mkdir(parents=True,exist_ok=True)
    scene, _, _, haze = build()
    haze.hide_render = True
    exterior(scene)
    camera = scene.camera
    camera.location.x = -.52
    camera.data.lens = 25
    point(camera,(-.22,1.15,1.02))
    records = []

    def capture(name):
        scene.render.filepath = str(output/f'{name}.png')
        bpy.ops.render.render(write_still=True)
        records.append(dict(case=name,image=scene.render.filepath,render_invocations=1,
                            version=bpy.app.version_string,engine=scene.render.engine,
                            device=scene.cycles.device,samples=scene.cycles.samples,resolution=[640,480]))

    capture('base')
    append_group(scene,'feedback_08/bookshelf.blend','BookshelfAssets',
        lambda n:n.startswith(('Book_','Back','Shelf','Side','CeramicAccent')),(-2.12,.42,0),math.pi/2)
    append_group(scene,'feedback_02/pattern_study.blend','RugAssets',
        lambda n:n=='Rug',(.38,-.72,-.002))
    append_group(scene,'feedback_01/leaf_plant.blend','PlantAssets',
        lambda n:n.startswith(('PotControl','Stem','Petiole_','PlantLeaf_')),(-1.48,-1.20,-.02))
    capture('assembled')
    camera_location, camera_rotation = camera.location.copy(), camera.rotation_euler.copy()
    camera.location = (1.38,-3.3,1.67)
    point(camera,(-.45,.84,1.10))
    capture('alternate')
    camera.location, camera.rotation_euler = camera_location, camera_rotation
    path = output/'reading_room.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path))
    bpy.context.view_layer.update()
    shelf = bpy.data.collections['BookshelfAssets']
    plant = bpy.data.collections['PlantAssets']
    rug = bpy.data.collections['RugAssets'].objects['Rug']
    books = [o for o in shelf.objects if o.name.startswith('Book_')]
    leaves = [o for o in plant.objects if o.name.startswith('PlantLeaf_')]
    image = next(node.image for node in rug.data.materials[0].node_tree.nodes if node.type=='TEX_IMAGE')
    assert len(books) == 80 and len({o.data.name for o in books}) == 5
    assert len(leaves) == len({o.data.name for o in leaves}) == 24
    assert image.packed_file and len(rug.data.uv_layers) > 0
    assert bpy.context.scene.camera.data.lens == 25
    assert all(not obj.library and not obj.data.library for obj in [*books,*leaves,rug])
    groups = {}
    for name in ['BookshelfAssets','RugAssets','PlantAssets']:
        objects = [o for o in bpy.data.collections[name].objects if o.type=='MESH']
        corners = [o.matrix_world@Vector(corner) for o in objects for corner in o.bound_box]
        groups[name] = dict(meshes=len(objects),bounds=[[min(v[i] for v in corners) for i in range(3)],
                                                        [max(v[i] for v in corners) for i in range(3)]])
    observations = dict(records=records,reopened=True,books=len(books),book_meshes=5,leaves=len(leaves),
        rug_packed=True,rug_uvs=list(rug.data.uv_layers.keys()),groups=groups,
        check_scope='Local appended object hierarchies. Bounds use source boxes. Room fixture uses an unglazed aperture.')
    (output/'observations.json').write_text(json.dumps(observations,indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
