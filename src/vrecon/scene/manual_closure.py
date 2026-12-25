"""Finite cap/bridge/weld controls; no arbitrary mesh repair guarantee."""
import math
import bpy
import bmesh
from mathutils import Vector
from mathutils.geometry import intersect_ray_tri
from vrecon.scene.manual_construction import ResearchScene
from vrecon.scene.manual_editmesh import metrics

CASES = ['annulus_triangles','annulus_context','grid_chains','grid_connected_chains','grid_closed_loop',
         'bridge_open','bridge_capped','bridge_twist','bridge_uneven','bridge_merge_zero','bridge_merge_half',
         'weld_keep','weld_centroid','weld_average','distance_small','distance_seam']


def loop(bm, points):
    verts=[bm.verts.new(p) for p in points]
    edges=[bm.edges.new((verts[i],verts[(i+1)%len(verts)])) for i in range(len(verts))]
    return verts,edges


def ring(bm,n,z):
    return loop(bm,[(.75*math.cos(2*math.pi*i/n),.75*math.sin(2*math.pi*i/n),z) for i in range(n)])


def seam(bm):
    for xmin,xmax in [(-1,-.0002),(.0002,1)]:
        v=[bm.verts.new(p) for p in [(xmin,-.5,0),(xmax,-.5,0),(xmax,.5,0),(xmin,.5,0)]]
        bm.faces.new(v)


def build(case):
    bm=bmesh.new();info={}
    if case.startswith('annulus_'):
        _,outer=loop(bm,[(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)])
        _,inner=loop(bm,[(-.6,-.6,0),(.6,-.6,0),(.6,.6,0),(-.6,.6,0)])
        if case=='annulus_triangles':bmesh.ops.triangle_fill(bm,edges=outer+inner,normal=(0,0,1),use_beauty=True)
        else:bmesh.ops.contextual_create(bm,geom=outer+inner)
    elif case.startswith('grid_'):
        if case in ['grid_chains','grid_connected_chains']:
            edges=[];chains=[]
            for x in [-1,1]:
                v=[bm.verts.new((x,y,0)) for y in [-.75,-.25,.25,.75]]
                chains.append(v)
                edges.extend(bm.edges.new((v[i],v[i+1])) for i in range(3))
            if case=='grid_connected_chains':
                bm.edges.new((chains[0][0],chains[1][0]));bm.edges.new((chains[0][-1],chains[1][-1]))
        else:
            _,edges=loop(bm,[(-1,-.75,0),(0,-.75,0),(1,-.75,0),(1,0,0),(1,.75,0),(0,.75,0),(-1,.75,0),(-1,0,0)])
        try:bmesh.ops.grid_fill(bm,edges=edges,use_interp_simple=True)
        except RuntimeError as err:info['expected_input_error']=str(err)
    elif case.startswith('bridge_'):
        _,a=ring(bm,8,-.75);_,b=ring(bm,6 if case=='bridge_uneven' else 8,.75)
        options={'edges':a+b,'use_pairs':False,'use_cyclic':False,'use_merge':case.startswith('bridge_merge'),
            'merge_factor':.5 if case=='bridge_merge_half' else 0,'twist_offset':1 if case=='bridge_twist' else 0}
        bmesh.ops.bridge_loops(bm,**options)
        if case=='bridge_capped':bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if e.is_boundary],sides=8)
        info['bridge_options']={k:v for k,v in options.items() if k!='edges'}
    elif case.startswith('weld_'):
        layer=bm.verts.layers.float.new('probe_value');v=[bm.verts.new((x,0,0)) for x in [0,.08,.1]]
        for vert,value in zip(v,[1,8,30]):vert[layer]=value
        bmesh.ops.weld_verts(bm,targetmap={v[0]:v[1],v[2]:v[1]},use_centroid=case=='weld_centroid',average_vert_data=case=='weld_average')
        info['probe_values']=[vert[layer] for vert in bm.verts]
        info['explicit_survivor_original_x']=.08
    elif case.startswith('distance_'):
        seam(bm);dist=.0001 if case=='distance_small' else .001
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=dist,use_connected=False);info['distance']=dist
    bm.normal_update()
    if bm.faces:bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    return bm,info


def describe(bm,info):
    result=metrics(bm);result.update(info)
    result['surface_area']=sum(f.calc_area() for f in bm.faces)
    result['face_sizes']=sorted(len(f.verts) for f in bm.faces)
    triangles=bm.calc_loop_triangles()
    def hits(point):
        return sum(intersect_ray_tri(*(l.vert.co for l in tri),Vector((0,0,-1)),Vector((*point,2)),True) is not None for tri in triangles)
    result['vertical_ray_hits']={'center':hits((.031,.017)),'frame':hits((.8,.11))}
    return result


def probe():
    cases={}
    for case in CASES:
        bm,info=build(case)
        try:cases[case]=describe(bm,info)
        finally:bm.free()
    with ResearchScene() as r:
        for mode in ['ALL','CONNECTED']:
            mesh=r.data('meshes','WeldSource');bm=bmesh.new();seam(bm);bm.to_mesh(mesh);bm.free()
            obj=r.obj('WeldOwner',mesh);mod=obj.modifiers.new('DiagnosticWeld','WELD')
            mod.mode,mod.merge_threshold=mode,.001
            with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
                dg=bpy.context.evaluated_depsgraph_get();dg.update();evaluated=obj.evaluated_get(dg);copy=evaluated.to_mesh()
                bm=bmesh.new()
                try:
                    bm.from_mesh(copy);bm.normal_update();cases['modifier_'+mode.lower()]=describe(bm,{'mode':mode,'distance':.001,'source_vertices':len(mesh.vertices)})
                finally:bm.free();evaluated.to_mesh_clear()
    return {'version':bpy.app.version_string,'cases':cases,
        'scope':'18 finite local-coordinate mesh controls. UVs, custom normals, unequal arbitrary loops and global repair are not certified.'}


def render_case(case,path):
    assert case in ['annulus_triangles','annulus_context','bridge_capped']
    with ResearchScene() as r:
        s=r.scene;s.render.engine='CYCLES';s.cycles.device,s.cycles.samples='CPU',24;s.cycles.use_denoising=False
        s.render.threads_mode,s.render.threads='FIXED',4
        s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=480,400,100
        s.render.image_settings.file_format,s.render.image_settings.color_mode,s.render.image_settings.color_depth='PNG','RGBA','8'
        s.render.filepath=path;s.view_settings.view_transform,s.view_settings.look='AgX','None'
        s.view_settings.exposure,s.view_settings.gamma=0,1
        s.view_settings.use_curve_mapping=s.view_settings.use_white_balance=False
        world=r.data('worlds','ClosureWorld');world.use_nodes=True;world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.1;s.world=world
        mesh=r.data('meshes','Closure');bm,info=build(case)
        try:
            report=describe(bm,info)
            if case.startswith('annulus_'):
                # Present the exact flat diagnostic, raised above a contrasting floor.
                for v in bm.verts:v.co.z+=.08
            bm.to_mesh(mesh)
        finally:bm.free()
        mat=r.material('Closure',(.2,.35,.45));mesh.materials.append(mat);r.obj('Closure',mesh)
        floor=r.material('Floor',(.45,.23,.08));obj=r.box('Floor',(5,5,.05),floor);obj.location.z=-.85 if case=='bridge_capped' else -.08
        lightdata=r.data('lights','Area','AREA');lightdata.energy,lightdata.size=500,3
        light=r.obj('Area',lightdata);light.location=(-3,-4,6);light.rotation_euler=(-light.location).to_track_quat('-Z','Y').to_euler()
        camdata=r.data('cameras','Camera');camdata.type,camdata.ortho_scale='ORTHO',3.3
        cam=r.obj('Camera',camdata);cam.location=(3,-4,6)
        cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler();s.camera=cam
        with bpy.context.temp_override(scene=s,view_layer=s.view_layers[0]):bpy.ops.render.render(write_still=True)
        return {'case':case,'image':path,'render_invocations':1,'parameters':report,
            'limits':'Annular diagnostics are intentionally single surfaces, not thick solids. Bridge has two explicitly filled ends; no wall thickness/interior.'}
