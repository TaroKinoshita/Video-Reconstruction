"""Synthetic field/identity/scattering diagnostics; Blender 5.2, local assets only."""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix
from vrecon.scene.manual_construction import ResearchScene
from vrecon.scene.manual_layout import LayoutScene, update, instance_records

CASES=['scatter_random','scatter_poisson','id_full','id_deleted','index_deleted','scatter_realized','scatter_objects']


def tree_for(obj):
    tree=bpy.data.node_groups.new('ManualResearch_Scatter','GeometryNodeTree')
    tree.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    mod=obj.modifiers.new('ResearchNodes','NODES');mod.node_group=tree
    inp=tree.nodes.new('NodeGroupInput');out=tree.nodes.new('NodeGroupOutput')
    return tree,inp.outputs['Geometry'],out.inputs['Geometry']


def store(tree,geometry,name,value,data_type='FLOAT'):
    node=tree.nodes.new('GeometryNodeStoreNamedAttribute');node.domain='POINT';node.data_type=data_type
    node.inputs['Name'].default_value=name
    tree.links.new(geometry,node.inputs['Geometry']);tree.links.new(value,node.inputs['Value'])
    return node.outputs['Geometry']


def values(r,obj):
    with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
        dg=bpy.context.evaluated_depsgraph_get();dg.update();evaluated=obj.evaluated_get(dg);mesh=evaluated.to_mesh()
        try:
            attribute=mesh.attributes.get('probe_scale');ids=mesh.attributes.get('id')
            return [{'position':list(v.co),'value':attribute.data[i].value if attribute else None,
                'id':ids.data[i].value if ids else None} for i,v in enumerate(mesh.vertices)]
        finally:evaluated.to_mesh_clear()


def point_field(r,stable=True,delete=False,seed=17,constant_id=False,capture_before=False):
    obj=r.mesh('Points',[(.5*i-1.25,0,0) for i in range(6)],[])
    tree,geometry,out=tree_for(obj)
    index=tree.nodes.new('GeometryNodeInputIndex')
    if stable:
        node=tree.nodes.new('GeometryNodeSetID')
        tree.links.new(geometry,node.inputs['Geometry']);tree.links.new(index.outputs['Index'],node.inputs['ID'])
        geometry=node.outputs['Geometry']
    random=tree.nodes.new('FunctionNodeRandomValue');random.data_type='FLOAT'
    random.inputs['Min'].default_value=.6;random.inputs['Max'].default_value=1.4;random.inputs['Seed'].default_value=seed
    if constant_id:
        integer=tree.nodes.new('FunctionNodeInputInt');integer.integer=42
        tree.links.new(integer.outputs['Integer'],random.inputs['ID'])
    if capture_before:geometry=store(tree,geometry,'probe_scale',random.outputs['Value'])
    if delete:
        compare=tree.nodes.new('FunctionNodeCompare');compare.data_type='INT';compare.operation='EQUAL'
        tree.links.new(index.outputs['Index'],compare.inputs['A']);compare.inputs['B'].default_value=0
        deletion=tree.nodes.new('GeometryNodeDeleteGeometry');deletion.domain='POINT';deletion.mode='ALL'
        tree.links.new(geometry,deletion.inputs['Geometry']);tree.links.new(compare.outputs['Result'],deletion.inputs['Selection'])
        geometry=deletion.outputs['Geometry']
    if not capture_before:geometry=store(tree,geometry,'probe_scale',random.outputs['Value'])
    tree.links.new(geometry,out)
    return obj,tree,geometry,random


def source(r):
    material=r.material('Ochre',(.42,.2,.05))
    obj=r.box('Source',(.14,.1,.3),material)
    r.scene.collection.objects.unlink(obj)
    return obj


def instantiate(tree,geometry,prototype):
    info=tree.nodes.new('GeometryNodeObjectInfo');info.transform_space='ORIGINAL'
    info.inputs['Object'].default_value=prototype;info.inputs['As Instance'].default_value=True
    node=tree.nodes.new('GeometryNodeInstanceOnPoints')
    tree.links.new(geometry,node.inputs['Points']);tree.links.new(info.outputs['Geometry'],node.inputs['Instance'])
    return node


def distribute(r,method='RANDOM',seed=7,density=18,spacing=.34,realize=False):
    obj=r.mesh('Emitter',[(-1.3,-1,0),(1.3,-1,0),(1.3,1,0),(-1.3,1,0)],[(0,1,2,3)])
    tree,geometry,out=tree_for(obj)
    node=tree.nodes.new('GeometryNodeDistributePointsOnFaces');node.distribute_method=method
    node.inputs['Seed'].default_value=seed
    if method=='RANDOM':node.inputs['Density'].default_value=density
    else:
        node.inputs['Density Max'].default_value=density;node.inputs['Density Factor'].default_value=1
        node.inputs['Distance Min'].default_value=spacing
    tree.links.new(geometry,node.inputs['Mesh'])
    prototype=source(r);inst=instantiate(tree,node.outputs['Points'],prototype)
    tree.links.new(node.outputs['Rotation'],inst.inputs['Rotation'])
    rotation=tree.nodes.new('GeometryNodeRotateInstances');rotation.inputs['Rotation'].default_value=(0,0,.4)
    rotation.inputs['Local Space'].default_value=True
    tree.links.new(inst.outputs['Instances'],rotation.inputs['Instances'])
    scale=tree.nodes.new('GeometryNodeScaleInstances');scale.inputs['Local Space'].default_value=True
    random=tree.nodes.new('FunctionNodeRandomValue');random.data_type='FLOAT'
    random.inputs['Min'].default_value=.7;random.inputs['Max'].default_value=1.25;random.inputs['Seed'].default_value=13
    tree.links.new(random.outputs['Value'],scale.inputs['Scale']);tree.links.new(rotation.outputs['Instances'],scale.inputs['Instances'])
    output=scale.outputs['Instances']
    if realize:
        real=tree.nodes.new('GeometryNodeRealizeInstances');real.inputs['Realize All'].default_value=True
        tree.links.new(output,real.inputs['Geometry']);output=real.outputs['Geometry']
    tree.links.new(output,out)
    return obj,tree,prototype


def editable_objects(r,obj,prototype):
    before=instance_records(r);old=set(bpy.data.objects)
    empty=r.snapshot(obj)[0]
    operation=r.operate(obj,'duplicates_make_real',use_base_parent=True,use_hierarchy=True)
    update(r);created=list(set(bpy.data.objects)-old)
    details={'generated_before':len(before),'owner_mesh_before':empty,'operator_result':operation,
        'created_count':len(created),'meshes_shared_with_source':all(x.data==prototype.data for x in created),
        'modifier_remains':len(obj.modifiers)>0,'remaining_generated_instances':len(instance_records(r))}
    assert len(created)==len(before) and all(x.data==prototype.data for x in created)
    # Preserve generator for later editing, but prevent both instances and copied Objects rendering.
    for modifier in obj.modifiers:
        modifier.show_viewport=modifier.show_render=False
    obj.hide_render=True
    for item in created:
        item.data=item.data.copy();r.owned['meshes'].append(item.data)
    update(r)
    unique=len({item.data for item in created})
    matrix_error=max(min(max(abs(item.matrix_world[i][j]-record['matrix_world'][i][j]) for i in range(4) for j in range(4))
        for record in before) for item in created)
    details['explicit_repair']={'generator_modifier_viewport_and_render_disabled':True,'generator_owner_hide_render':obj.hide_render,
        'remaining_generated_instances':len(instance_records(r)),'unique_prop_mesh_count':unique,
        'source_mesh_users':prototype.data.users,'world_matrix_max_error':matrix_error,
        'materials_still_deliberately_shared':True,'scope':'Local static Object Info references; owner retained as disabled construction root.'}
    assert len(instance_records(r))==0 and unique==len(created) and matrix_error<1e-5
    return created,details


def probe():
    result={'version':bpy.app.version_string,'scope':'Same-runtime static fixtures; no cross-version identity or distribution-performance guarantee'}
    with LayoutScene() as r:
        samples={}
        for key,kwargs in [('id_full',{}),('id_repeat',{}),('id_deleted',{'delete':True}),
                ('index_full',{'stable':False}),('index_deleted',{'stable':False,'delete':True}),
                ('captured_before_delete',{'stable':False,'delete':True,'capture_before':True}),
                ('seed_changed',{'seed':18}),('constant_id',{'constant_id':True})]:
            obj,tree,geometry,random=point_field(r,**kwargs);samples[key]=values(r,obj)
        assert samples['id_full']==samples['id_repeat']
        full={row['position'][0]:row['value'] for row in samples['id_full']}
        stable_error=max(abs(row['value']-full[row['position'][0]]) for row in samples['id_deleted'])
        index_changes=sum(abs(row['value']-full[row['position'][0]])>1e-6 for row in samples['index_deleted'])
        captured_error=max(abs(row['value']-full[row['position'][0]]) for row in samples['captured_before_delete'])
        assert stable_error==0 and index_changes==5 and captured_error==0
        assert len({row['value'] for row in samples['constant_id']})==1
        assert samples['seed_changed']!=samples['id_full']
        result['identity_fields']={'samples':samples,'stable_survivor_max_error':stable_error,
            'index_survivors_changed':index_changes,'captured_before_delete_max_error':captured_error,
            'same_seed_repeat_exact':True,'constant_id_same_value_all_points':True,
            'limits':'Original point order is fixed before Set ID; this does not establish semantic identity after arbitrary upstream topology edits.'}
    with LayoutScene() as r:
        distributions={}
        for key,method,seed,density in [('random','RANDOM',7,18),('random_repeat','RANDOM',7,18),
                ('random_seed8','RANDOM',8,18),('poisson','POISSON',7,18),('poisson_dense','POISSON',7,72)]:
            obj,tree,prototype=distribute(r,method,seed,density)
            records=instance_records(r)
            # Filter this owner: earlier fixtures remain in the temporary scene.
            with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
                dg=bpy.context.evaluated_depsgraph_get();dg.update()
                points=[list(i.matrix_world.translation) for i in dg.object_instances if i.is_instance and i.parent.original==obj]
            points.sort()
            minimum=min((Vector(a)-Vector(b)).length for i,a in enumerate(points) for b in points[i+1:])
            distributions[key]={'points':points,'count':len(points),'minimum_center_distance':minimum,
                'density':density,'distance_min':.34 if method=='POISSON' else None,'seed':seed}
        assert distributions['random']['points']==distributions['random_repeat']['points']
        assert distributions['random']['points']!=distributions['random_seed8']['points']
        assert distributions['poisson']['minimum_center_distance']>=.34-1e-5
        assert distributions['poisson_dense']['minimum_center_distance']>=.34-1e-5
        result['distribution']=distributions
    with LayoutScene() as r:
        obj,tree,prototype=distribute(r,'POISSON')
        created,details=editable_objects(r,obj,prototype)
        result['objects_from_instances']=details
    with LayoutScene() as r:
        obj,tree,prototype=distribute(r,'POISSON',realize=True)
        snap=r.snapshot(obj)[0]
        assert len(instance_records(r))==0
        result['node_realization']={'mesh':snap,'actual_scene_mesh_objects':sum(o.type=='MESH' for o in r.scene.objects),
            'separate_prop_objects_created':False,'geometry_node_group_kept':True}
        assert snap['vertices']>0 and result['node_realization']['actual_scene_mesh_objects']==1
    result['assertions_passed']=True
    return result


def render_case(case,path):
    if case not in CASES:raise ValueError(case)
    with LayoutScene() as r:
        s=r.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=32;s.cycles.seed=0
        s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=True;s.cycles.denoising_use_gpu=False;s.cycles.denoiser='OPENIMAGEDENOISE'
        s.render.threads_mode='FIXED';s.render.threads=4;s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=480,400,100
        s.render.image_settings.file_format,s.render.image_settings.color_mode,s.render.image_settings.color_depth='PNG','RGBA','8'
        s.view_settings.view_transform,s.view_settings.look='AgX','None';s.view_settings.exposure=0;s.view_settings.gamma=1
        s.view_settings.use_curve_mapping=s.view_settings.use_white_balance=False;s.display_settings.display_device='sRGB'
        if case.startswith('scatter'):
            obj,tree,prototype=distribute(r,'RANDOM' if case=='scatter_random' else 'POISSON',realize=case=='scatter_realized')
            converted=None
            if case=='scatter_objects':created,converted=editable_objects(r,obj,prototype)
            params={'distribution':'RANDOM' if case=='scatter_random' else 'POISSON','seed':7,'density':18,
                'distance_min':None if case=='scatter_random' else .34,'scale_range':[.7,1.25],'variation_seed':13,
                'realize_node':case=='scatter_realized','instance_count':len(instance_records(r)),'mesh_snapshot':r.snapshot(obj)[0],
                'editable_conversion':converted}
            target=(0,0,.15);camera_position=(3,-4,4);ortho=3.8
        else:
            obj,tree,geometry,random=point_field(r,stable=case!='index_deleted',delete=case!='id_full')
            prototype=source(r);inst=instantiate(tree,geometry,prototype)
            tree.links.new(random.outputs['Value'],inst.inputs['Scale'])
            out=next(n for n in tree.nodes if n.bl_idname=='NodeGroupOutput')
            tree.links.new(inst.outputs['Instances'],out.inputs['Geometry'])
            params={'stable_id_before_deletion':case!='index_deleted','delete_first':case!='id_full','seed':17,'scale_range':[.6,1.4]}
            target=(0,0,.2);camera_position=(2,-5,2.4);ortho=3.6
        floor=r.material('Floor',(.2,.2,.2));r.mesh('Floor',[(-4,-4,-.01),(4,-4,-.01),(4,4,-.01),(-4,4,-.01)],[(0,1,2,3)],floor)
        world=r.data('worlds','World');world.use_nodes=True;world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.15;s.world=world
        light=r.data('lights','Area','AREA');light.energy,light.size=500,2
        lamp=r.obj('Area',light);lamp.location=(-2,-3,4);lamp.rotation_euler=(Vector(target)-lamp.location).to_track_quat('-Z','Y').to_euler()
        cam=r.data('cameras','Camera');cam.type,cam.ortho_scale='ORTHO',ortho
        camera=r.obj('Camera',cam);camera.location=camera_position;camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler();s.camera=camera
        s.render.filepath=path;bpy.ops.render.render(scene=s.name,write_still=True)
        return {'case':case,'image':path,'version':bpy.app.version_string,'engine':'CYCLES','device':'CPU','samples':32,
            'threads':4,'seed':0,'resolution':[480,400],'view':'AgX','denoising':'CPU OIDN','render_invocations':1,
            'parameters':params,'production_preset':False}
