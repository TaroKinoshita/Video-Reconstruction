"""Bounded real Cloth fixtures; distinct from the earlier analytic shader sheet."""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix
from vrecon.scene.manual_construction import ResearchScene
from vrecon.scene.manual_layout import LayoutScene, update

CASES=['cloth_start','cloth_collision','cloth_no_collision','cloth_pinned','cloth_unpinned','cloth_frozen']


def build(r,pins=False,collision=True,n=16,end=36,table=True):
    s=r.scene;s.frame_start=1;s.frame_end=end;s.render.fps=24
    s.unit_settings.system='METRIC';s.unit_settings.scale_length=1
    s.gravity=(0,0,-9.81)
    material=r.material('Fabric',(.12,.25,.5))
    material.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.65
    material.node_tree.nodes.get('Principled BSDF').inputs['Sheen Weight'].default_value=.25
    verts=[(-.9+1.8*i/n,-.9+1.8*j/n,1.2) for j in range(n+1) for i in range(n+1)]
    faces=[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(n) for i in range(n)]
    obj=r.mesh('Cloth',verts,faces,material)
    for face in obj.data.polygons:face.use_smooth=True
    modifier=obj.modifiers.new('Cloth','CLOTH');settings=modifier.settings
    settings.quality=8;settings.mass=.03;settings.air_damping=1;settings.bending_model='ANGULAR'
    settings.tension_stiffness=settings.compression_stiffness=15
    settings.shear_stiffness=5;settings.bending_stiffness=.3
    settings.tension_damping=settings.compression_damping=settings.shear_damping=5
    settings.bending_damping=.5;settings.pin_stiffness=1
    settings.use_dynamic_mesh=settings.use_sewing_springs=settings.use_pressure=False
    settings.effector_weights.gravity=1
    pin_indices=list(range(n*(n+1),(n+1)*(n+1)))
    if pins:
        group=obj.vertex_groups.new(name='Support');group.add(pin_indices,1,'REPLACE')
        settings.vertex_group_mass=group.name
    cc=modifier.collision_settings
    cc.use_collision=collision;cc.collision_quality=6;cc.distance_min=.01
    cc.use_self_collision=False;cc.self_distance_min=.01
    cache=modifier.point_cache;cache.frame_start=1;cache.frame_end=end;cache.frame_step=1
    cache.use_disk_cache=False;cache.name='ManualResearch_Drape'
    collider=None
    if table:
        wood=r.material('Table',(.23,.12,.05));collider=r.box('Table',(.9,.9,.7),wood)
        collider.modifiers.new('Collider','COLLISION')
        collider.collision.thickness_outer=.01;collider.collision.thickness_inner=.02
        collider.collision.cloth_friction=5;collider.collision.use_culling=True
    update(r)
    return obj,modifier,collider,pin_indices


def sample(r,obj):
    with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
        dg=bpy.context.evaluated_depsgraph_get();dg.update();evaluated=obj.evaluated_get(dg);mesh=evaluated.to_mesh()
        try:return [list(evaluated.matrix_world @ v.co) for v in mesh.vertices]
        finally:evaluated.to_mesh_clear()


def advance(r,obj,end,direct=False):
    samples={}
    frames=[1,end] if direct else range(1,end+1)
    for frame in frames:
        with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
            r.scene.frame_set(frame)
        value=sample(r,obj)
        if frame in [1,12,end]:samples[str(frame)]=value
    return samples


def cache_state(modifier):
    cache=modifier.point_cache
    return {name:getattr(cache,name) for name in ['frame_start','frame_end','frame_step','use_disk_cache','is_baked','is_outdated','is_frame_skip','info','name']}


def cache_operator(r,obj,modifier,name,**kwargs):
    layer=r.scene.view_layers[0];layer.objects.active=obj
    with bpy.context.temp_override(scene=r.scene,view_layer=layer,object=obj,active_object=obj,
            selected_objects=[obj],selected_editable_objects=[obj],point_cache=modifier.point_cache):
        return list(getattr(bpy.ops.ptcache,name)(**kwargs))


def freeze(r,obj):
    with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
        dg=bpy.context.evaluated_depsgraph_get();dg.update();evaluated=obj.evaluated_get(dg)
        mesh=bpy.data.meshes.new_from_object(evaluated,preserve_all_data_layers=True,depsgraph=dg)
    r.owned['meshes'].append(mesh)
    frozen=r.obj('FrozenCloth',mesh);frozen.matrix_world=obj.matrix_world.copy()
    return frozen


def probe_small():
    result={'version':bpy.app.version_string,'scope':'Small local static meshes; memory cache only; no disk save or production fabric calibration'}
    for name,pins,collision,table,direct in [('free',False,False,False,False),('pin',True,False,False,False),
            ('collision',False,True,True,False),('no_collision',False,False,True,False),('repeat',False,False,False,False),
            ('jump',False,False,False,True)]:
        with LayoutScene() as r:
            obj,mod,col,indices=build(r,pins,collision,n=12,end=24,table=table)
            samples=advance(r,obj,24,direct)
            end=samples['24'];initial=samples['1']
            result[name]={'cache':cache_state(mod),'initial':initial,'final':end,
                'pin_max_displacement':max((Vector(end[i])-Vector(initial[i])).length for i in indices),
                'mean_z':sum(v[2] for v in end)/len(end),'minimum_z':min(v[2] for v in end),
                'center_z':end[len(end)//2][2],'frames_visited':[1,24] if direct else list(range(1,25))}
    assert result['pin']['pin_max_displacement']<1e-4
    assert result['free']['pin_max_displacement']>.5
    assert result['collision']['center_z']>.69
    assert result['no_collision']['center_z']<.7
    assert result['collision']['center_z']-result['no_collision']['center_z']>.05
    assert result['jump']['cache']['is_frame_skip'] and not result['free']['cache']['is_frame_skip']
    result['repeat_max_vertex_error']=max((Vector(a)-Vector(b)).length for a,b in zip(result['free']['final'],result['repeat']['final']))
    assert result['repeat_max_vertex_error']<1e-5
    with LayoutScene() as r:
        obj,mod,col,indices=build(r,False,False,n=8,end=16,table=False)
        samples=advance(r,obj,16)
        before=cache_state(mod)
        operation=cache_operator(r,obj,mod,'bake_from_cache')
        baked=cache_state(mod)
        frozen=freeze(r,obj)
        original=sample(r,obj);snapshot=[list(frozen.matrix_world @ v.co) for v in frozen.data.vertices]
        frozen_error=max((Vector(a)-Vector(b)).length for a,b in zip(original,snapshot))
        free_operation=cache_operator(r,obj,mod,'free_bake')
        freed=cache_state(mod)
        r.scene.gravity=(0,0,0);mod.settings.mass=.031;obj.update_tag()
        recalculated=advance(r,obj,16)['16']
        reset_error=max((Vector(a)-Vector(b)).length for a,b in zip(samples['1'],recalculated))
        assert reset_error<1e-4
        result['memory_bake']={'before':before,'operation':operation,'baked':baked,'free_operation':free_operation,
            'freed':freed,'filepath':bpy.data.filepath,'frozen_vertex_error':frozen_error,
            'frozen_has_cloth_modifier':any(m.type=='CLOTH' for m in frozen.modifiers),
            'recalculation_after_free':{'gravity':[0,0,0],'new_mass_per_vertex':.031,
                'reset_and_sequential_frames':list(range(1,17)),'maximum_error_vs_initial_flat_mesh':reset_error,
                'scope':'Free baked flag, change gravity and mass, tag mesh owner, return to frame 1 then evaluate sequentially.'}}
        assert baked['is_baked'] and not freed['is_baked'] and frozen_error<1e-5
    result['assertions_passed']=True
    return result


def render_case(case,path):
    if case not in CASES:raise ValueError(case)
    with LayoutScene() as r:
        pins=case=='cloth_pinned';table=case not in ['cloth_pinned','cloth_unpinned']
        end=1 if case=='cloth_start' else 36
        obj,mod,collider,indices=build(r,pins,case!='cloth_no_collision',n=16,end=max(end,2),table=table)
        samples=advance(r,obj,end);simulated=samples[str(end)]
        if end>1:
            cache_operator(r,obj,mod,'bake_from_cache')
            assert mod.point_cache.is_baked
        frozen=None
        if case=='cloth_frozen':
            frozen=freeze(r,obj);obj.hide_render=True
            display=frozen
        else:display=obj
        smooth=display.modifiers.new('DisplaySubdivision','SUBSURF');smooth.levels=smooth.render_levels=1
        solid=display.modifiers.new('DisplayThickness','SOLIDIFY');solid.thickness=.004;solid.offset=0
        s=r.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=32;s.cycles.seed=0
        s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=True;s.cycles.denoising_use_gpu=False;s.cycles.denoiser='OPENIMAGEDENOISE'
        s.render.threads_mode='FIXED';s.render.threads=4;s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=480,400,100
        s.render.image_settings.file_format,s.render.image_settings.color_mode,s.render.image_settings.color_depth='PNG','RGBA','8'
        s.view_settings.view_transform,s.view_settings.look='AgX','None';s.view_settings.exposure=0;s.view_settings.gamma=1
        s.view_settings.use_curve_mapping=s.view_settings.use_white_balance=False;s.display_settings.display_device='sRGB'
        ground=r.material('Ground',(.2,.2,.2));r.mesh('Ground',[(-4,-4,-1.7),(4,-4,-1.7),(4,4,-1.7),(-4,4,-1.7)],[(0,1,2,3)],ground)
        if not table:
            rail=r.box('Support', (2,.04,.04),r.material('Rail',(.15,.15,.15)));rail.location=(0,.9,1.2)
        world=r.data('worlds','World');world.use_nodes=True;world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.15;s.world=world
        target=Vector((0,0,.4))
        light=r.data('lights','Area','AREA');light.energy,light.size=500,2
        lamp=r.obj('Area',light);lamp.location=(-2,-3,4);lamp.rotation_euler=(target-lamp.location).to_track_quat('-Z','Y').to_euler()
        cam=r.data('cameras','Camera');cam.type,cam.ortho_scale='ORTHO',3.3
        camera=r.obj('Camera',cam);camera.location=(3,-4,2.7);camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();s.camera=camera
        parameters={'frame':end,'fps':24,'grid_vertices':17*17,'grid_quads':16*16,'mass_per_vertex':.03,
            'quality':8,'collision_quality':6,'collision_enabled':mod.collision_settings.use_collision,
            'self_collision':mod.collision_settings.use_self_collision,'pin_group':mod.settings.vertex_group_mass,
            'pin_max_displacement':max((Vector(simulated[i])-Vector(samples['1'][i])).length for i in indices),
            'center_z':simulated[len(simulated)//2][2],'minimum_z':min(p[2] for p in simulated),
            'cache':cache_state(mod),'display_stack':[m.type for m in display.modifiers],
            'display_solidify_thickness':.004,'frozen':frozen is not None,'frame_visits':list(range(1,end+1))}
        s.render.filepath=path
        parameters['frame_before_render']=s.frame_current
        with bpy.context.temp_override(scene=s,view_layer=s.view_layers[0]):
            bpy.ops.render.render(scene=s.name,write_still=True)
        parameters['frame_after_render']=s.frame_current
        parameters['cache_after_render']=cache_state(mod)
        return {'case':case,'image':path,'version':bpy.app.version_string,'engine':'CYCLES','device':'CPU','samples':32,
            'threads':4,'seed':0,'resolution':[480,400],'view':'AgX','render_invocations':1,'parameters':parameters,'production_preset':False}
