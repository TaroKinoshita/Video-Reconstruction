"""Bounded Blender 5.2 library ownership probes; never save/open user's file."""
import bpy
import json


def library_probe(fixture_path):
    categories = ('objects', 'collections', 'meshes', 'materials', 'scenes', 'libraries')
    before = {k: set(getattr(bpy.data, k)) for k in categories}
    scene_before, file_before = bpy.context.scene, bpy.data.filepath
    result = {'version': bpy.app.version_string, 'fixture_path': fixture_path, 'cases': {}}

    def record(data):
        override = data.override_library
        return {'name': data.name, 'library': data.library.filepath if data.library else None,
                'is_editable': data.is_editable, 'users': data.users,
                'override_reference': override.reference.name if override else None,
                'override_system': override.is_system_override if override else None,
                'asset': data.asset_data is not None}

    def tree(collection):
        return {'collection': record(collection), 'objects': [
            {'object': record(o), 'mesh': record(o.data),
             'materials': [record(m) for m in o.data.materials],
             'location': list(o.location), 'parent': o.parent.name if o.parent else None}
            for o in sorted(collection.objects, key=lambda x: x.name)]}

    def clean_new():
        new = set().union(*(set(getattr(bpy.data, k)) - before[k] for k in categories))
        if new:
            bpy.data.batch_remove(ids=new)

    def load(link=False, **kwargs):
        with bpy.data.libraries.load(fixture_path, link=link, **kwargs) as (source, target):
            target.collections = ['ResearchLibraryRoot']
        return target.collections[0]

    try:
        c = bpy.data.collections.new('ResearchLibraryRoot')
        m = bpy.data.meshes.new('ResearchLibraryMesh')
        m.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
        mat = bpy.data.materials.new('ResearchLibraryMaterial')
        m.materials.append(mat)
        a = bpy.data.objects.new('ResearchLibraryA', m)
        b = bpy.data.objects.new('ResearchLibraryB', m)
        c.objects.link(a); c.objects.link(b)
        b.parent = a; b.location.x = 2
        c.asset_mark()
        c.asset_data.description = 'Original two-object ownership fixture; one-metre triangle.'
        c.asset_data.author = 'Video-Reconstruction research'
        c.asset_data.tags.new('editable-prop')
        result['asset_mark'] = {'record': record(c), 'description': c.asset_data.description,
                                'tags': [t.name for t in c.asset_data.tags],
                                'object_count': len(c.objects)}
        bpy.data.libraries.write(fixture_path, {c}, fake_user=True, compress=False)
        c.asset_clear()
        result['asset_clear'] = {'asset_removed': c.asset_data is None,
                                 'objects_retained': len(c.objects), 'mesh_vertices': len(m.vertices)}
        clean_new()

        with bpy.data.libraries.load(fixture_path, assets_only=True) as (source, target):
            result['asset_listing'] = {'collections': list(source.collections),
                                       'objects': list(source.objects), 'meshes': list(source.meshes)}

        c = load()
        a, b = sorted(c.objects, key=lambda x: x.name)
        initial = tree(c)
        a.data.vertices[0].co.z = 0.25
        result['cases']['append'] = {'tree': initial, 'shared_mesh': a.data == b.data,
            'shared_material': a.data.materials[0] == b.data.materials[0],
            'edit_seen_by_other_object': b.data.vertices[0].co.z}
        c2 = load()
        a2 = sorted(c2.objects, key=lambda x: x.name)[0]
        result['cases']['append_again'] = {'same_collection': c2 == c, 'same_mesh': a2.data == a.data,
                                         'new_mesh_z': a2.data.vertices[0].co.z}
        c3 = load(reuse_local_id=True)
        result['cases']['append_reuse'] = {'same_as_first': c3 == c, 'same_as_second': c3 == c2}
        a.data = a.data.copy()
        result['cases']['unique_mesh'] = {'shared_mesh': a.data == b.data,
            'shared_material': a.data.materials[0] == b.data.materials[0]}
        a.data.materials[0] = a.data.materials[0].copy()
        result['cases']['unique_material'] = {'shared_material': a.data.materials[0] == b.data.materials[0]}
        clean_new()

        c = load(reuse_local_id=True)
        c2 = load(reuse_local_id=True)
        ca = sorted(c.objects, key=lambda x: x.name)[0]
        cb = sorted(c2.objects, key=lambda x: x.name)[0]
        result['cases']['reuse_enabled_from_start'] = {'same_collection': c == c2,
            'same_object': ca == cb, 'same_mesh': ca.data == cb.data,
            'same_material': ca.data.materials[0] == cb.data.materials[0]}
        clean_new()

        s = bpy.data.scenes.new('ResearchLibraryScene')
        c = load(link=True)
        a = sorted(c.objects, key=lambda x: x.name)[0]
        result['cases']['link'] = tree(c)
        e = bpy.data.objects.new('ResearchLibraryInstance', None)
        e.instance_type = 'COLLECTION'; e.instance_collection = c
        s.collection.objects.link(e)
        e.location = (3, 4, 5)
        result['cases']['linked_collection_instance'] = {'owner': record(e), 'location': list(e.location),
                                                       'source_collection': record(c)}
        local = a.make_local()
        result['cases']['indirect_make_local_attempt'] = {'object': record(local), 'mesh': record(local.data),
                                               'material': record(local.data.materials[0])}
        source_mesh = a.data
        local = a.copy()
        s.collection.objects.link(local)
        result['cases']['object_only_local_copy'] = {'object': record(local), 'mesh': record(local.data),
            'material': record(local.data.materials[0])}
        local.data = local.data.copy()
        local.data.materials[0] = local.data.materials[0].copy()
        local.data.vertices[0].co.z = 0.5
        result['cases']['local_dependencies'] = {'object': record(local), 'mesh': record(local.data),
            'material': record(local.data.materials[0]), 'local_vertex_z': local.data.vertices[0].co.z,
            'linked_original_z': source_mesh.vertices[0].co.z}
        clean_new()

        s = bpy.data.scenes.new('ResearchLibraryScene')
        c = load(link=True)
        s.collection.children.link(c)
        override = c.override_hierarchy_create(s, s.view_layers[0], do_fully_editable=True)
        result['cases']['override'] = tree(override)
        oa = sorted(override.objects, key=lambda x: x.name)[0]
        oa.location.z = 0.75
        with bpy.context.temp_override(scene=s, view_layer=s.view_layers[0], object=oa,
                                       active_object=oa, selected_objects=[oa], selected_editable_objects=[oa]):
            s.view_layers[0].objects.active = oa
            oa.select_set(True, view_layer=s.view_layers[0])
            result['cases']['override_edit'] = {'location': list(oa.location),
                'edit_mode_operator_poll': bpy.ops.object.mode_set.poll(),
                'location_overridable': oa.is_property_overridable_library('location'),
                'source_location': list(oa.override_library.reference.location)}
            try:
                bpy.ops.object.mode_set(mode='EDIT')
                result['cases']['override_edit']['edit_mode_result'] = oa.mode
                if oa.mode != 'OBJECT':
                    bpy.ops.object.mode_set(mode='OBJECT')
            except Exception as error:
                result['cases']['override_edit']['edit_mode_error'] = str(error)
    finally:
        clean_new()
        result['final_state'] = {'scene': bpy.context.scene.name, 'filepath': bpy.data.filepath,
            'object_count': len(bpy.data.objects), 'working_space': bpy.data.colorspace.working_space,
            'new_datablocks': {k: len(set(getattr(bpy.data, k)) - before[k]) for k in categories},
            'original_ids_retained': all(set(getattr(bpy.data, k)) == before[k] for k in categories)}
        assert bpy.context.scene == scene_before and bpy.data.filepath == file_before
        assert result['final_state']['original_ids_retained']
    return result
