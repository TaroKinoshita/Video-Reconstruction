"""Editable bookshelf with linked book meshes and deterministic placement."""
import json
import random
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
from manual_feedback_01 import area, box, camera, material, mesh, point, render, setup


def book_prototype(name, dimensions, cover, paper):
    width, depth, height = dimensions
    verts, faces, slots = [], [], []

    def block(bounds, slot):
        x0,x1,y0,y1,z0,z1 = bounds
        n = len(verts)
        verts.extend([(x,y,z) for z in (z0,z1) for x,y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]])
        faces.extend(tuple(n+i for i in face) for face in
                     [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        slots.extend([slot]*6)

    # Local -Y is the spine facing the camera. The open page edges sit behind it.
    block((-width/2,width/2,-depth/2,-depth/2+.006,0,height),0)
    for side in (-1,1):
        x0,x1 = sorted((side*width/2,side*(width/2-.0025)))
        block((x0,x1,-depth/2+.006,depth/2,0,height),0)
    block((-width/2+.0025,width/2-.0025,-depth/2+.006,depth/2-.006,.004,height-.004),1)
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    data.materials.append(cover)
    data.materials.append(paper)
    for face,slot in zip(data.polygons,slots):
        face.material_index = slot
    data.update()
    return data


def put_book(scene, data, name, x, y, z, color):
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = (x,y,z)
    obj.color = (*color,1)
    return obj


def main(output):
    output.mkdir(parents=True,exist_ok=True)
    scene = setup('BookshelfStudy')
    wood = material('DarkOak',(.145,.076,.033),.51)
    paper = material('PaperEdges',(.65,.53,.34),.75)
    cover = material('BookCover',(.3,.3,.3),.54)
    tree = cover.node_tree
    info = tree.nodes.new('ShaderNodeObjectInfo')
    tree.links.new(info.outputs['Color'],tree.nodes['Principled BSDF'].inputs['Base Color'])
    box('Floor',(5,5,.08),(0,0,-.04),material('Floor',(.20,.17,.13)))
    box('Wall',(5,.1,3.8),(0,.7,1.9),material('Wall',(.31,.28,.23)))
    box('Back', (1.6,.035,1.88),(0,.194,.94),wood)
    for x in (-.776,.776):
        box('Side',(.048,.42,1.88),(x,0,.94),wood)
    shelves = [.12,.52,.92,1.32,1.72]
    for z in shelves:
        box('Shelf',(1.50,.42,.035),(0,0,z),wood)
    cam = camera((2.2,-4.4,2.4),(0,0,.94),2.6)
    area((-2,-3,3),(0,0,.9),650,2.5)
    for i in range(2):
        area((1.5,-1.7,1.7+i*.44),(0,0,.9),65,1.2)

    sizes = [(.027,.155,.20),(.036,.185,.236),(.046,.190,.268),
             (.062,.205,.285),(.082,.216,.305)]
    palette = [(.28,.067,.041),(.092,.15,.19),(.115,.19,.102),
               (.50,.34,.15),(.235,.158,.115),(.40,.37,.31)]
    prototypes = [book_prototype(f'Hardback_{i}',s,cover,paper) for i,s in enumerate(sizes)]
    baseline = []
    for row,z in enumerate(shelves[:-1]):
        for col in range(27):
            baseline.append(put_book(scene,prototypes[2],f'Uniform_{row}_{col}',
                -.64+.049*col,-.107,z+.0175,palette[1]))
    records = [render(scene,output,'uniform_books')]
    for obj in baseline:
        bpy.data.objects.remove(obj,do_unlink=True)

    rng = random.Random(72)
    placement = []
    groups = [
        [(-.71,-.34),(-.29,.17),(.38,.70)],
        [(-.69,-.27),(-.11,.22),(.27,.71)],
        [(-.71,-.39),(-.28,.26),(.42,.69)],
        [(-.71,-.19),(.045,.31),(.36,.72)],
    ]
    for row,z in enumerate(shelves[:-1]):
        for group,(left,right) in enumerate(groups[row]):
            cursor = left
            while True:
                choice = rng.randrange(len(sizes))
                width,depth,height = sizes[choice]
                if cursor+width > right:
                    break
                color = palette[rng.randrange(len(palette))]
                x = cursor+width/2
                name = f'Book_{len(placement):03d}'
                obj = put_book(scene,prototypes[choice],name,x,-.18+depth/2+rng.uniform(0,.026),z+.0175,color)
                placement.append(dict(name=obj.name, row=row, group=group, interval=[cursor,cursor+width],
                                      bottom=z+.0175, height=height, color=list(obj.color)))
                cursor += width + rng.uniform(.002,.006)
    ceramic = material('OchreCeramic',(.32,.155,.047),.38)
    for row,x,radius,height in [(0,.26,.074,.17),(2,.34,.06,.12),(3,-.08,.085,.195)]:
        bpy.ops.mesh.primitive_cone_add(vertices=32,radius1=radius*.82,radius2=radius,
                                       depth=height,location=(x,-.01,shelves[row]+.0175+height/2))
        vase = bpy.context.object
        vase.name = 'CeramicAccent'
        vase.data.materials.append(ceramic)
        bevel = vase.modifiers.new('RimHighlight','BEVEL')
        bevel.width = .009
        bevel.segments = 3
    records.append(render(scene, output, 'grouped_books'))
    cam.location = (1.6,-2.8,1.65)
    point(cam,(0,0,1.00))
    cam.data.ortho_scale = 1.65
    records.append(render(scene, output, 'grouped_close'))
    path = output/'bookshelf.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path))
    objects = [bpy.data.objects[row['name']] for row in placement]
    counts = dict(books=len(objects),mesh_datablocks=len({o.data.name for o in objects}),
                  object_colors=len({tuple(o.color) for o in objects}))
    first = objects[0]
    sibling = next(o for o in objects[1:] if o.data is first.data)
    first.data = first.data.copy()
    vertex = sibling.data.vertices[0].co.copy()
    first.data.vertices[0].co.x += .01
    assert sibling.data.vertices[0].co == vertex
    assert len(objects) == len({o.name for o in objects}) and counts['mesh_datablocks'] == 5
    data = dict(records=records,reopened_counts=counts,placement=placement,seed=72,
                isolated_edit=dict(book=first.name,sibling=sibling.name,copy_preserved_sibling=True))
    (output/'observations.json').write_text(json.dumps(data,indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
