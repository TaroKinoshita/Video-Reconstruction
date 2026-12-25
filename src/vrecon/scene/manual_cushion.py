"""Closed local cushion-shell pressure/internal-spring diagnostics, Blender 5.2."""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix
from vrecon.scene.manual_construction import ResearchScene
from vrecon.scene.manual_layout import LayoutScene, update
from vrecon.scene.manual_drape import sample, advance, cache_state, freeze

CASES=['pressure_off','pressure_on','pressure_internal','pressure_short_springs','pressure_custom','pressure_no_restore','pressure_strong','pressure_auto_target_changed']


def shell(r):
    mesh=r.data('meshes','CushionShell');bm=bmesh.new()
    try:
        bmesh.ops.create_cube(bm,size=1)
        bmesh.ops.subdivide_edges(bm,edges=list(bm.edges),cuts=7,use_grid_fill=True)
        for v in bm.verts:v.co.x*=.8;v.co.y*=.6;v.co.z*=.12
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.normal_update()
        initial={'vertices':len(bm.verts),'faces':len(bm.faces),'all_quads':all(len(f.verts)==4 for f in bm.faces),
            'boundary_edges':sum(e.is_boundary for e in bm.edges),'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),
            'signed_volume':bm.calc_volume(signed=True)}
        bm.to_mesh(mesh)
    finally:bm.free()
    mesh.update();obj=r.obj('Cushion',mesh)
    material=r.material('Fabric',(.16,.27,.42));mesh.materials.append(material)
    shader=material.node_tree.nodes.get('Principled BSDF');shader.inputs['Roughness'].default_value=.65;shader.inputs['Sheen Weight'].default_value=.25
    for face in mesh.polygons:face.use_smooth=True
    return obj,initial


def build(r,case):
    if case not in CASES:raise ValueError(case)
    s=r.scene;s.frame_start=1;s.frame_end=24;s.render.fps=24
    s.unit_settings.system='METRIC';s.unit_settings.scale_length=1;s.gravity=(0,0,0)
    obj,initial=shell(r)
    pins=[v.index for v in obj.data.vertices if abs(v.co.z)<1e-6 and (abs(abs(v.co.x)-.4)<1e-6 or abs(abs(v.co.y)-.3)<1e-6)]
    group=obj.vertex_groups.new(name='SeamSupport');group.add(pins,1,'REPLACE')
    mod=obj.modifiers.new('Cloth','CLOTH');settings=mod.settings
    settings.quality=8;settings.mass=.01;settings.air_damping=1;settings.bending_model='ANGULAR'
    settings.tension_stiffness=settings.compression_stiffness=15;settings.shear_stiffness=5;settings.bending_stiffness=.3
    settings.tension_damping=settings.compression_damping=settings.shear_damping=5;settings.bending_damping=.5
    settings.vertex_group_mass=group.name;settings.pin_stiffness=1
    settings.use_dynamic_mesh=settings.use_sewing_springs=False
    settings.use_pressure=case!='pressure_off';settings.uniform_pressure_force=3 if case=='pressure_strong' else .5
    settings.pressure_factor=.05;settings.fluid_density=0
    settings.use_pressure_volume=case in ['pressure_custom','pressure_no_restore']
    settings.target_volume=initial['signed_volume'] if case=='pressure_custom' else (2*initial['signed_volume'] if case=='pressure_auto_target_changed' else 0)
    settings.vertex_group_pressure=''
    settings.use_internal_springs=case in ['pressure_internal','pressure_short_springs']
    settings.internal_spring_max_length=.04 if case=='pressure_short_springs' else .2
    settings.internal_spring_max_diversion=0;settings.internal_spring_normal_check=True
    settings.internal_tension_stiffness=settings.internal_compression_stiffness=100
    settings.internal_tension_stiffness_max=settings.internal_compression_stiffness_max=100
    mod.collision_settings.use_collision=mod.collision_settings.use_self_collision=False
    cache=mod.point_cache;cache.frame_start=1;cache.frame_end=24;cache.frame_step=1;cache.use_disk_cache=False;cache.name='ManualResearch_Cushion'
    update(r)
    return obj,mod,initial,pins


def metrics(obj,points,initial_points,pins):
    bm=bmesh.new()
    try:
        bm.from_mesh(obj.data);bm.verts.ensure_lookup_table()
        for i,v in enumerate(bm.verts):v.co=points[i]
        bm.normal_update()
        volume=bm.calc_volume(signed=True)
        topology={'boundary_edges':sum(e.is_boundary for e in bm.edges),'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges)}
    finally:bm.free()
    assert all(math.isfinite(x) for p in points for x in p)
    bounds=[[min(p[j] for p in points) for j in range(3)],[max(p[j] for p in points) for j in range(3)]]
    return {'signed_volume':volume,'bounds':bounds,'dimensions':[bounds[1][j]-bounds[0][j] for j in range(3)],
        'pin_max_error':max((Vector(points[i])-Vector(initial_points[i])).length for i in pins),
        'maximum_vertex_displacement':max((Vector(a)-Vector(b)).length for a,b in zip(points,initial_points)),
        **topology,'scope':'Signed volume and topology on the known closed shell; no independent triangle self-intersection or settled/physical material certificate.'}


def simulate(r,case):
    obj,mod,initial,pins=build(r,case);frames=advance(r,obj,24)
    parameters={key:getattr(mod.settings,key) for key in ['quality','mass','use_pressure','uniform_pressure_force','pressure_factor',
        'use_pressure_volume','target_volume','fluid_density','vertex_group_pressure','use_internal_springs','internal_spring_max_length',
        'internal_spring_max_diversion','internal_spring_normal_check','internal_tension_stiffness','internal_compression_stiffness',
        'internal_tension_stiffness_max','internal_compression_stiffness_max']}
    record={'case':case,'initial_topology':initial,'pin_vertices':len(pins),'settings':parameters,'fps':24,'frame':24,
        'gravity':[0,0,0],'object_and_self_collisions':False,'frames_visited':list(range(1,25)),
        'metrics':{frame:metrics(obj,p,frames['1'],pins) for frame,p in frames.items()},
        'cache':cache_state(mod),'final_positions':frames['24']}
    return obj,mod,record


def probe():
    result={'version':bpy.app.version_string,'scope':'Closed, seam-pinned, zero-gravity static shell; no actual filling/fluid/foam material or spring-count introspection'}
    cases={}
    for case in CASES:
        with LayoutScene() as r:
            obj,mod,record=simulate(r,case);cases[case]=record
    with LayoutScene() as r:
        obj,mod,repeat=simulate(r,'pressure_on')
        repeat_error=max((Vector(a)-Vector(b)).length for a,b in zip(repeat['final_positions'],cases['pressure_on']['final_positions']))
    result['cases']=cases;result['repeat_max_vertex_error']=repeat_error
    result['short_springs_vs_no_springs_max_vertex_error']=max((Vector(a)-Vector(b)).length for a,b in
        zip(cases['pressure_short_springs']['final_positions'],cases['pressure_on']['final_positions']))
    result['internal_vs_no_springs_max_vertex_difference']=max((Vector(a)-Vector(b)).length for a,b in
        zip(cases['pressure_internal']['final_positions'],cases['pressure_on']['final_positions']))
    result['custom_vs_auto_max_vertex_difference']=max((Vector(a)-Vector(b)).length for a,b in
        zip(cases['pressure_custom']['final_positions'],cases['pressure_on']['final_positions']))
    result['inactive_target_change_max_vertex_error']=max((Vector(a)-Vector(b)).length for a,b in
        zip(cases['pressure_auto_target_changed']['final_positions'],cases['pressure_on']['final_positions']))
    for record in cases.values():
        assert record['initial_topology']['boundary_edges']==0 and record['initial_topology']['nonmanifold_edges']==0
        assert record['initial_topology']['signed_volume']>0 and record['pin_vertices']>0
        assert record['metrics']['24']['pin_max_error']<1e-5
    assert repeat_error<1e-5
    assert result['short_springs_vs_no_springs_max_vertex_error']<1e-5
    assert result['internal_vs_no_springs_max_vertex_difference']>1e-3
    assert result['inactive_target_change_max_vertex_error']<1e-5
    assert cases['pressure_off']['metrics']['24']['maximum_vertex_displacement']<1e-5
    result['assertions_passed']=True
    return result


def render_case(case,path,side=False):
    with LayoutScene() as r:
        obj,mod,record=simulate(r,case);frozen=freeze(r,obj);obj.hide_render=True
        offset=.005-record['metrics']['24']['bounds'][0][2];frozen.location.z+=offset
        smooth=frozen.modifiers.new('DisplaySubdivision','SUBSURF');smooth.levels=smooth.render_levels=1
        s=r.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=32;s.cycles.seed=0
        s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=True;s.cycles.denoising_use_gpu=False;s.cycles.denoiser='OPENIMAGEDENOISE'
        s.render.threads_mode='FIXED';s.render.threads=4;s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=480,400,100
        s.render.image_settings.file_format,s.render.image_settings.color_mode,s.render.image_settings.color_depth='PNG','RGBA','8'
        s.view_settings.view_transform,s.view_settings.look='AgX','None';s.view_settings.exposure=0;s.view_settings.gamma=1
        s.view_settings.use_curve_mapping=s.view_settings.use_white_balance=False;s.display_settings.display_device='sRGB'
        floor=r.material('Floor',(.2,.2,.2));r.mesh('Floor',[(-4,-4,0),(4,-4,0),(4,4,0),(-4,4,0)],[(0,1,2,3)],floor)
        world=r.data('worlds','World');world.use_nodes=True;world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.15;s.world=world
        target=Vector((0,0,.2));light=r.data('lights','Area','AREA');light.energy,light.size=300,1.5
        lamp=r.obj('Area',light);lamp.location=(-2,-3,3);lamp.rotation_euler=(target-lamp.location).to_track_quat('-Z','Y').to_euler()
        cam=r.data('cameras','Camera');cam.type,cam.ortho_scale='ORTHO',1.8
        camera=r.obj('Camera',cam);camera.location=(0,-3,.5) if side else (1.6,-2,1.5)
        camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();s.camera=camera
        s.render.filepath=path
        with bpy.context.temp_override(scene=s,view_layer=s.view_layers[0]):bpy.ops.render.render(scene=s.name,write_still=True)
        record.pop('final_positions');record['raw_geometry_reference']='evidence/cushion_probe_5_2_0.json#/cases/'+case+'/final_positions'
        return {'case':case,'view':'side' if side else 'front','image':path,'version':bpy.app.version_string,'engine':'CYCLES','device':'CPU',
            'threads':4,'samples':32,'seed':0,'resolution':[480,400],'render_invocations':1,'parameters':record,
            'rendered_evaluated_static_snapshot':True,'presentation_z_translation':offset,'floor_contact_simulated':False,
            'display_subdivision_level':1,'display_solidify':False,'production_preset':False}
