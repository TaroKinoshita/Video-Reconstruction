"""Connected folded-strip Cloth controls and vertex-group semantics, Blender 5.2."""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix
from vrecon.scene.manual_construction import ResearchScene
from vrecon.scene.manual_layout import LayoutScene, update
from vrecon.scene.manual_drape import sample, advance, cache_state, cache_operator, freeze

CASES=['self_off','self_on','self_wide','self_low_quality','self_low_steps','self_low_iterations','self_excluded']


def build(r,case,end=36):
    if case not in CASES:raise ValueError(case)
    s=r.scene;s.frame_start=1;s.frame_end=end;s.render.fps=24
    s.unit_settings.system='METRIC';s.unit_settings.scale_length=1;s.gravity=(0,0,-9.81)
    # One connected rectangular strip: lower panel, semicircular fold, upper return.
    cross=[(-.7+1.4*i/14,.6) for i in range(15)]
    cross += [(.7+.12*math.cos(-math.pi/2+math.pi*i/8),.72+.12*math.sin(-math.pi/2+math.pi*i/8)) for i in range(1,9)]
    cross += [(.7-1.4*i/14,.84) for i in range(1,15)]
    columns=9
    verts=[(x,-.4+.8*j/(columns-1),z) for x,z in cross for j in range(columns)]
    faces=[(i*columns+j,(i+1)*columns+j,(i+1)*columns+j+1,i*columns+j+1)
        for i in range(len(cross)-1) for j in range(columns-1)]
    lower=r.material('Lower',(.07,.2,.4));upper=r.material('Upper',(.55,.22,.04))
    obj=r.mesh('FoldedStrip',verts,faces,lower);obj.data.materials.append(upper)
    for i,face in enumerate(obj.data.polygons):
        face.material_index=1 if i//(columns-1)>=22 else 0
        face.use_smooth=True
    pinned=list(range(15*columns));group=obj.vertex_groups.new(name='Support');group.add(pinned,1,'REPLACE')
    mod=obj.modifiers.new('Cloth','CLOTH');settings=mod.settings
    settings.quality=2 if case in ['self_low_quality','self_low_steps'] else 8
    settings.mass=.02;settings.air_damping=1;settings.bending_model='ANGULAR'
    settings.tension_stiffness=settings.compression_stiffness=15
    settings.shear_stiffness=5;settings.bending_stiffness=.05
    settings.tension_damping=settings.compression_damping=settings.shear_damping=5;settings.bending_damping=.5
    settings.vertex_group_mass=group.name;settings.pin_stiffness=1
    settings.use_dynamic_mesh=settings.use_sewing_springs=settings.use_pressure=False
    cc=mod.collision_settings;cc.use_collision=False
    cc.use_self_collision=case!='self_off';cc.self_distance_min=.06 if case=='self_wide' else .015
    cc.collision_quality=1 if case in ['self_low_quality','self_low_iterations'] else 8
    cc.self_friction=5;cc.self_impulse_clamp=0
    if case=='self_excluded':
        exclude=obj.vertex_groups.new(name='ExcludeSelf');exclude.add(list(range(len(verts))),1,'REPLACE')
        cc.vertex_group_self_collisions=exclude.name
    cache=mod.point_cache;cache.frame_start=1;cache.frame_end=end;cache.frame_step=1
    cache.use_disk_cache=False;cache.name='ManualResearch_Fold'
    update(r)
    return obj,mod,pinned,list(range(23*columns,len(verts)))


def metrics(points,initial,pinned,upper):
    # Signed vertical samples relative to the fully pinned horizontal lower panel.
    # This is not a full triangle intersection/closest-surface-distance algorithm.
    overlapping=[i for i in upper if -.6<=points[i][0]<=.6 and -.3<=points[i][1]<=.3]
    gaps=[points[i][2]-.6 for i in overlapping]
    upper_set=set(upper);crossings=[]
    for i in upper:
        neighbors=([i+1] if i%9<8 else [])+[i+9]
        for j in neighbors:
            if j not in upper_set:continue
            a,b=points[i],points[j]
            if (a[2]-.6)*(b[2]-.6)>=0:continue
            t=(.6-a[2])/(b[2]-a[2]);x=a[0]+t*(b[0]-a[0]);y=a[1]+t*(b[1]-a[1])
            if -.69<x<.69 and -.39<y<.39:crossings.append([x,y,.6])
    return {'pin_max_error':max((Vector(points[i])-Vector(initial[i])).length for i in pinned),
        'sampled_upper_vertices_in_interior_footprint':len(gaps),'signed_vertical_gaps':gaps,
        'minimum_signed_vertical_gap':min(gaps) if gaps else None,
        'mean_signed_vertical_gap':sum(gaps)/len(gaps) if gaps else None,
        'sampled_vertices_below_lower_plane':sum(x<-.001 for x in gaps),
        'upper_edges_crossing_pinned_panel_interior':len(crossings),'crossing_positions':crossings,
        'upper_minimum_z':min(points[i][2] for i in upper),
        'scope':'Conditional upper-vertex vertical gaps and upper-grid edge crossings of a known fixed rectangular plane, raw mesh only; not a universal self-intersection/closest-surface certificate.'}


def simulate(r,case):
    obj,mod,pinned,upper=build(r,case)
    frames=advance(r,obj,36)
    record={'case':case,'settings':{'quality':mod.settings.quality,'collision_quality':mod.collision_settings.collision_quality,
        'use_collision':mod.collision_settings.use_collision,'use_self_collision':mod.collision_settings.use_self_collision,
        'self_distance_min':mod.collision_settings.self_distance_min,'self_friction':mod.collision_settings.self_friction,
        'self_impulse_clamp':mod.collision_settings.self_impulse_clamp,
        'exclude_group':mod.collision_settings.vertex_group_self_collisions},
        'vertex_count':len(obj.data.vertices),'quad_count':len(obj.data.polygons),'fps':24,'frame':36,
        'frames_visited':list(range(1,37)),'metrics':{frame:metrics(p,frames['1'],pinned,upper) for frame,p in frames.items()},
        'final_positions':frames['36'],'cache':cache_state(mod)}
    return obj,mod,record


def group_probe():
    with LayoutScene() as r:
        obj=r.mesh('Weights',[(0,0,0),(1,0,0),(0,1,0)],[(0,1,2)])
        a=obj.vertex_groups.new(name='Pin');b=obj.vertex_groups.new(name='Exclude')
        a.add([0],1,'REPLACE');b.add([0],1,'REPLACE');b.add([1],0,'REPLACE')
        both=sum(x.weight for x in obj.data.vertices[0].groups)
        zero=b.weight(1);before=len(obj.data.vertices)
        b.remove([1])
        try:b.weight(1);absent=False
        except RuntimeError:absent=True
        a.lock_weight=True
        error=None
        try:a.add([0],.25,'REPLACE')
        except RuntimeError as exc:error=str(exc)
        after=a.weight(0)
        mod=obj.modifiers.new('Cloth','CLOTH');mod.settings.vertex_group_mass=a.name
        a.name='RenamedPin';reference_after=mod.settings.vertex_group_mass
        mod.settings.vertex_group_mass=a.name
        obj.vertex_groups.remove(b)
        return {'independent_group_weight_sum':both,'zero_weight_membership_value':zero,
            'removed_membership_absent':absent,'vertex_count_after_group_removal':len(obj.data.vertices),
            'vertex_count_before':before,'lock_weight_true':a.lock_weight,'direct_add_error':error,'weight_after_direct_add':after,
            'pin_reference_after_rename':reference_after,'actual_group_name':a.name,'pin_reference_after_explicit_assignment':mod.settings.vertex_group_mass}


def probe():
    result={'version':bpy.app.version_string,'scope':'One local connected folded strip and small data-API weight probe; no character/dynamic/physical calibration'}
    cases={}
    for case in CASES:
        with LayoutScene() as r:
            obj,mod,record=simulate(r,case);cases[case]=record
    with LayoutScene() as r:
        obj,mod,repeat=simulate(r,'self_on')
        repeat_error=max((Vector(a)-Vector(b)).length for a,b in zip(repeat['final_positions'],cases['self_on']['final_positions']))
    result['cases']=cases;result['repeat_max_vertex_error']=repeat_error;result['vertex_groups']=group_probe()
    for record in cases.values():assert record['metrics']['36']['pin_max_error']<1e-5
    assert repeat_error<1e-5
    result['exclude_vs_off_max_vertex_error']=max((Vector(a)-Vector(b)).length for a,b in
        zip(cases['self_excluded']['final_positions'],cases['self_off']['final_positions']))
    assert result['exclude_vs_off_max_vertex_error']<1e-5
    assert cases['self_off']['metrics']['36']['sampled_vertices_below_lower_plane']>0
    assert cases['self_on']['metrics']['36']['sampled_vertices_below_lower_plane']==0
    assert cases['self_wide']['metrics']['36']['mean_signed_vertical_gap']>cases['self_on']['metrics']['36']['mean_signed_vertical_gap']+.1
    result['assertions_passed']=True
    return result


def render_case(case,path,side=False,overview=False):
    with LayoutScene() as r:
        obj,mod,record=simulate(r,case)
        frozen=freeze(r,obj);obj.hide_render=True
        solid=frozen.modifiers.new('DisplayThickness','SOLIDIFY');solid.thickness=.003;solid.offset=0
        s=r.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=32;s.cycles.seed=0
        s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=True;s.cycles.denoising_use_gpu=False;s.cycles.denoiser='OPENIMAGEDENOISE'
        s.render.threads_mode='FIXED';s.render.threads=4;s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=480,400,100
        s.render.image_settings.file_format,s.render.image_settings.color_mode,s.render.image_settings.color_depth='PNG','RGBA','8'
        s.view_settings.view_transform,s.view_settings.look='AgX','None';s.view_settings.exposure=0;s.view_settings.gamma=1
        s.view_settings.use_curve_mapping=s.view_settings.use_white_balance=False;s.display_settings.display_device='sRGB'
        floor=r.material('Floor',(.2,.2,.2));r.mesh('Floor',[(-4,-4,-.7),(4,-4,-.7),(4,4,-.7),(-4,4,-.7)],[(0,1,2,3)],floor)
        world=r.data('worlds','World');world.use_nodes=True;world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.15;s.world=world
        target=Vector((.05,0,.8 if overview else .57));light=r.data('lights','Area','AREA');light.energy,light.size=400,2
        lamp=r.obj('Area',light);lamp.location=(-2,-3,4);lamp.rotation_euler=(target-lamp.location).to_track_quat('-Z','Y').to_euler()
        cam=r.data('cameras','Camera');cam.type,cam.ortho_scale='ORTHO',3.2 if overview else 2.2
        camera=r.obj('Camera',cam);camera.location=(.05,-4,.8) if side else (-2,-3,2.03 if overview else 1.8)
        camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();s.camera=camera
        s.render.filepath=path
        with bpy.context.temp_override(scene=s,view_layer=s.view_layers[0]):bpy.ops.render.render(scene=s.name,write_still=True)
        record.pop('final_positions')
        record['raw_geometry_reference']='evidence/selfcontact_probe_5_2_0.json#/cases/'+case+'/final_positions'
        return {'case':case,'view':'overview' if overview else ('side' if side else 'front'),'image':path,'version':bpy.app.version_string,
            'engine':'CYCLES','device':'CPU','threads':4,'samples':32,'seed':0,'resolution':[480,400],
            'render_invocations':1,'parameters':record,'rendered_evaluated_static_snapshot':True,
            'display_solidify_thickness':.003,'post_simulation_subdivision':False,'production_preset':False}
