"""Run only in an isolated factory-startup Blender, never the interactive session."""
import bpy
import json
import sys
from pathlib import Path

CATALOG='c5199236-cda5-4eb6-a09e-5d4a0f4e090b'
CASES=('link','append_external','append_packed_image','packed_library','override')


def inspect():
    objects=[]
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH':continue
        objects.append({'name':obj.name,'library':obj.library.filepath if obj.library else None,
            'missing':obj.is_missing,'mesh_missing':obj.data.is_missing,'editable':obj.is_editable,
            'linked_packed':obj.is_linked_packed,
            'vertices':len(obj.data.vertices),'first_z':obj.data.vertices[0].co.z if len(obj.data.vertices) else None,
            'location':list(obj.location),'override':obj.override_library is not None,
            'reference_location':list(obj.override_library.reference.location) if obj.override_library else None})
    images=[]
    for im in bpy.data.images:
        if not im.name.startswith('PersistenceImage'):continue
        # Force file load in this fresh process before checking pixels.
        pixels=list(im.pixels[:4])
        images.append({'name':im.name,'filepath':im.filepath,'library':im.library.filepath if im.library else None,
            'size':list(im.size),'has_data':im.has_data,'pixels':pixels,
            'packed':im.packed_file is not None})
    return {'version':bpy.app.version_string,'filepath':bpy.data.filepath,'objects':objects,'images':images,
        'libraries':[{'filepath':l.filepath,'packed':l.packed_file is not None,'missing':l.is_missing} for l in bpy.data.libraries],
        'assets':[{'name':c.name,'catalog_id':c.asset_data.catalog_id,
                   'simple_name':c.asset_data.catalog_simple_name,'preferred':c.asset_data.preferred_import_method,
                   'use_preferred':c.asset_data.use_preferred_import_method}
                  for c in bpy.data.collections if c.asset_data],
        'external_path_audit':[str(p) for p in bpy.utils.blend_paths(absolute=True,packed=False)]}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0


def build(root):
    reset()
    c=bpy.data.collections.new('PersistenceRoot');bpy.context.scene.collection.children.link(c)
    mesh=bpy.data.meshes.new('PersistenceMesh')
    mesh.from_pydata([(0,0,0.1),(1,0,0),(0,1,0)],[],[(0,1,2)])
    obj=bpy.data.objects.new('PersistenceProp',mesh);c.objects.link(obj)
    image=bpy.data.images.new('PersistenceImage',width=4,height=4)
    image.pixels=[1.,0.,0.,1.]*16
    image.filepath_raw=str(root/'texture.png');image.file_format='PNG';image.save()
    # Use a FILE image, not the in-memory generated image, for persistence checks.
    bpy.data.images.remove(image)
    image=bpy.data.images.load(str(root/'texture.png'));image.name='PersistenceImage'
    mat=bpy.data.materials.new('PersistenceMaterial');mat.use_nodes=True
    tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=image
    mat.node_tree.links.new(tex.outputs['Color'],mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
    mesh.materials.append(mat)
    c.asset_mark();c.asset_data.catalog_id=CATALOG
    c.asset_data.description='Original one-metre triangle persistence fixture, not a production asset.'
    c.asset_data.use_preferred_import_method=True;c.asset_data.preferred_import_method='APPEND'
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'source.blend'),check_existing=False)
    builds={}
    for case in CASES:
        reset()
        # Establish client location before recording a relative source path.
        bpy.ops.wm.save_as_mainfile(filepath=str(root/(case+'.blend')),check_existing=False)
        linked=case in ('link','packed_library','override')
        with bpy.data.libraries.load(str(root/'source.blend'),link=linked,
                                    relative=True,pack=case=='packed_library') as (src,dst):
            dst.collections=['PersistenceRoot']
        collection=dst.collections[0]
        bpy.context.scene.collection.children.link(collection)
        if case=='override':
            collection=collection.override_hierarchy_create(bpy.context.scene,bpy.context.view_layer,
                                                             do_fully_editable=True)
            next(iter(collection.objects)).location.z=0.75
        if case=='append_packed_image':
            next(im for im in bpy.data.images if im.name.startswith('PersistenceImage')).pack()
        bpy.ops.wm.save_as_mainfile(filepath=str(root/(case+'.blend')),check_existing=False)
        builds[case]=inspect()
    return builds


def update_source():
    obj=bpy.data.objects['PersistenceProp'];obj.data.vertices[0].co.z=0.3;obj.location.x=0.2
    bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath,check_existing=False)
    return inspect()


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    mode,root_arg,output=args
    root=Path(root_arg).resolve()
    allowed=Path(__file__).resolve().parents[3]/'runs/manual_5_2/experiments/catalog_09'
    assert root==allowed.resolve(),(root,allowed)
    result=build(root) if mode=='build' else update_source() if mode=='update' else inspect()
    Path(output).resolve().relative_to(root)
    Path(output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
