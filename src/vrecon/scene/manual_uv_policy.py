"""Finite UV corner/interpolation/unwrap/warp controls and generated checker views."""
import math
import bpy
import bmesh
from mathutils import Vector
from vrecon.scene.manual_construction import ResearchScene
from vrecon.scene.manual_cloth import ImageScene
from vrecon.scene.manual_editmesh import metrics

CASES=['zero_uv','split_uv','marked_seam','subdivide','inset_interpolate','inset_no_interpolate',
       'triangle_ngon','map_square','map_metric','warp_offset','warp_identity','warp_controller']


def uv_values(mesh,name):
    return [list(v.vector) for v in mesh.uv_layers[name].uv]


def describe(mesh):
    bm=bmesh.new()
    try:bm.from_mesh(mesh);bm.normal_update();out=metrics(bm)
    finally:bm.free()
    out.pop('face_centers_and_normals');out.pop('vertices_coordinates')
    out['face_corner_counts']=[len(p.loop_indices) for p in mesh.polygons]
    out['uv_layers']={}
    for layer in mesh.uv_layers:
        values=uv_values(mesh,layer.name);by_vertex={}
        for loop,uv in zip(mesh.loops,values):by_vertex.setdefault(str(loop.vertex_index),set()).add(tuple(round(v,6) for v in uv))
        out['uv_layers'][layer.name]={'corners':len(values),'values':values,
            'bounds':[[min(p[k] for p in values) for k in range(2)],[max(p[k] for p in values) for k in range(2)]],
            'uv_versions_per_vertex':{k:len(v) for k,v in by_vertex.items()}}
    out['active_uv']=mesh.uv_layers.active.name if mesh.uv_layers.active else None
    out['active_render_uv']=mesh.uv_layers.active_render.name if mesh.uv_layers.active_render else None
    out['seam_edges']=sum(e.use_seam for e in mesh.edges)
    return out


def affine_error(mesh,name='SquareUV',offset=0):
    values=uv_values(mesh,name)
    return max(max(abs(uv[0]-((mesh.vertices[loop.vertex_index].co.x+1)/2+offset)),
                   abs(uv[1]-(mesh.vertices[loop.vertex_index].co.y+.5))) for loop,uv in zip(mesh.loops,values))


def panel(r,case):
    mesh=r.data('meshes','UVPanel');bm=bmesh.new();field=bm.verts.layers.float.new('ProbeLinear');layer=bm.loops.layers.uv.new('SquareUV')
    if case=='triangle_ngon':
        groups=[[(-2,0,0),(-1,0,0),(-1.5,1,0)],[(1+math.cos(i*2*math.pi/5),math.sin(i*2*math.pi/5),0) for i in range(5)]]
        for points in groups:bm.faces.new([bm.verts.new(p) for p in points])
    elif case in ['split_uv','marked_seam']:
        verts=[bm.verts.new((x,y,0)) for y in [-.5,.5] for x in [-1,0,1]]
        for ids in [(0,1,4,3),(1,2,5,4)]:bm.faces.new([verts[i] for i in ids])
    else:bm.faces.new([bm.verts.new(p) for p in [(-1,-.5,0),(1,-.5,0),(1,.5,0),(-1,.5,0)]])
    for vert in bm.verts:vert[field]=(vert.co.x+1)/2
    for face in bm.faces:
        for loop in face.loops:
            x,y,z=loop.vert.co;u=(x+1)/2
            if case in ['split_uv','marked_seam']:u=x+1 if face.calc_center_median().x<0 else x
            loop[layer].uv=(0,0) if case=='zero_uv' else (u,y+.5)
    info={}
    if case=='subdivide':bmesh.ops.subdivide_edges(bm,edges=list(bm.edges),cuts=1,smooth=0,use_grid_fill=True)
    if case.startswith('inset_'):
        bmesh.ops.inset_region(bm,faces=list(bm.faces),thickness=.1,depth=0,use_boundary=True,use_even_offset=True,
            use_interpolate=case=='inset_interpolate')
    bm.to_mesh(mesh);bm.free()
    if case=='marked_seam':
        before=uv_values(mesh,'SquareUV')
        for edge in mesh.edges:edge.use_seam=True
        info['uv_unchanged_after_seam_mark']=uv_values(mesh,'SquareUV')==before
    if case in ['zero_uv','map_square','map_metric']:
        metric=mesh.uv_layers.new(name='MetricUV',do_init=False)
        for loop,item in zip(mesh.loops,metric.uv):item.vector=(mesh.vertices[loop.vertex_index].co.x+1,mesh.vertices[loop.vertex_index].co.y+.5)
        mesh.uv_layers.active_index=mesh.uv_layers.active_render_index=0
        info['selected_shader_uv']='MetricUV' if case=='map_metric' else 'SquareUV'
    mesh.update();obj=r.obj('UVPanel',mesh)
    if case in ['subdivide','inset_interpolate','inset_no_interpolate']:
        info['max_affine_uv_error']=affine_error(mesh)
        info['max_affine_point_field_error']=max(abs(value.value-(vert.co.x+1)/2) for vert,value in zip(mesh.vertices,mesh.attributes['ProbeLinear'].data))
    return obj,info


def probe():
    cases={}
    with ResearchScene() as r:
        bare=r.data('meshes','BareUV');bare.from_pydata([(0,0,0),(1,0,0),(0,1,0)],[],[(0,1,2)])
        bare_info={'uv_layers_before_creation':len(bare.uv_layers)}
        init=bare.uv_layers.new(name='AutoInitUV');bare_info['default_initialized_uvs']=uv_values(bare,init.name)
        for case in CASES:
            obj,info=panel(r,case);source=describe(obj.data)
            if case.startswith('warp_'):
                mod=obj.modifiers.new('DiagnosticUVWarp','UV_WARP');mod.uv_layer='SquareUV';mod.axis_u,mod.axis_v='X','Y'
                mod.offset=(.25,0) if case=='warp_offset' else (0,0)
                mod.scale,mod.rotation,mod.center=(1,1),0,(.5,.5)
                if case!='warp_offset':
                    a,b=r.obj('WarpFrom',None),r.obj('WarpTo',None);mod.object_from,mod.object_to=a,b
                    b.location.x=1 if case=='warp_controller' else 0
                with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
                    dg=bpy.context.evaluated_depsgraph_get();dg.update();evaluated=obj.evaluated_get(dg);mesh=evaluated.to_mesh()
                    try:
                        out=describe(mesh);offset=.25 if case=='warp_offset' else -1 if case=='warp_controller' else 0
                        info['evaluated_uv_error_against_expected_offset']=affine_error(mesh,offset=offset)
                        info['tested_uv_offset_u']=offset
                        info['controller_translation_x']=1 if case=='warp_controller' else 0
                    finally:evaluated.to_mesh_clear()
                cases[case]={'source':source,'evaluated':out,'settings':info}
            else:cases[case]={'source':source,'settings':info}
    return {'version':bpy.app.version_string,'creation_control':bare_info,'cases':cases,
        'scope':'12 local UV controls. Shared corners, seam marks, interpolation and UVWarp only; no generic UV/attribute transfer or arbitrary distortion guarantee.'}


def unwrap_probe():
    with ResearchScene() as r:
        mesh=r.data('meshes','UnwrapCube');bm=bmesh.new();bmesh.ops.create_cube(bm,size=2);bm.to_mesh(mesh);bm.free()
        initial_layers=len(mesh.uv_layers)
        for edge in mesh.edges:edge.use_seam=True
        mesh.uv_layers.new(name='TargetUV',do_init=False);sentinel=mesh.uv_layers.new(name='PreserveUV',do_init=False)
        for value in sentinel.uv:value.vector=(.123,.456)
        mesh.uv_layers.active_index=0;mesh.uv_layers.active_render_index=1
        before=describe(mesh);obj=r.obj('UnwrapCube',mesh);layer=r.scene.view_layers[0]
        layer.objects.active=obj;obj.select_set(True,view_layer=layer)
        with bpy.context.temp_override(scene=r.scene,view_layer=layer,object=obj,active_object=obj,
                selected_objects=[obj],selected_editable_objects=[obj]):
            try:
                bpy.ops.object.mode_set(mode='EDIT')
                with bpy.context.temp_override(edit_object=obj):
                    bpy.ops.mesh.select_all(action='SELECT')
                    result=bpy.ops.uv.unwrap(method='CONFORMAL',fill_holes=False,correct_aspect=False,use_subsurf_data=False,
                        use_original_bounds=False,margin_method='FRACTION',margin=.02)
            finally:
                if obj.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
        after=describe(mesh)
        areas=[];values=uv_values(mesh,'TargetUV')
        for poly in mesh.polygons:
            pts=[values[i] for i in poly.loop_indices]
            areas.append(abs(sum(pts[i][0]*pts[(i+1)%len(pts)][1]-pts[(i+1)%len(pts)][0]*pts[i][1] for i in range(len(pts)))/2))
        return {'version':bpy.app.version_string,'operator_result':sorted(result),'initial_uv_layers':initial_layers,
            'before':before,'after':after,'face_uv_areas':areas,'preserved_other_map':before['uv_layers']['PreserveUV']==after['uv_layers']['PreserveUV'],
            'scope':'Actual Conformal unwrap, all 12 seams on one cube, all faces selected. No arbitrary island packing/overlap/SLIM or aspect correction validation.'}


def render_case(case,path):
    assert case in ['zero_uv','map_square','map_metric']
    with ImageScene() as r:
        s=r.scene;s.render.engine='CYCLES';s.cycles.device,s.cycles.samples='CPU',8;s.cycles.max_bounces=0;s.cycles.use_denoising=False
        s.render.threads_mode,s.render.threads='FIXED',4
        s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=480,300,100
        s.render.image_settings.file_format,s.render.image_settings.color_mode,s.render.image_settings.color_depth='PNG','RGBA','8'
        s.render.filepath=path;s.view_settings.view_transform,s.view_settings.look='AgX','None'
        s.view_settings.exposure,s.view_settings.gamma=0,1;s.view_settings.use_curve_mapping=s.view_settings.use_white_balance=False
        world=r.data('worlds','UVWorld');world.use_nodes=True;world.node_tree.nodes.get('Background').inputs['Strength'].default_value=0;s.world=world
        obj,info=panel(r,case);report=describe(obj.data)
        image=bpy.data.images.new('ManualResearch_UVChecker',width=128,height=128,alpha=False);r.images.append(image)
        image.colorspace_settings.name='Non-Color'
        pixels=[]
        for y in range(128):
            for x in range(128):pixels.extend((.03,.15,.4,1) if ((x//16+y//16)%2)==0 else (.8,.8,.8,1))
        image.pixels.foreach_set(pixels);image.update()
        material=r.data('materials','UVChecker');material.use_nodes=True;t=material.node_tree;t.nodes.clear()
        coord=t.nodes.new('ShaderNodeUVMap');coord.uv_map=info['selected_shader_uv']
        tex=t.nodes.new('ShaderNodeTexImage');tex.image=image;tex.interpolation='Closest';tex.extension='REPEAT'
        em=t.nodes.new('ShaderNodeEmission');out=t.nodes.new('ShaderNodeOutputMaterial')
        t.links.new(coord.outputs['UV'],tex.inputs['Vector']);t.links.new(tex.outputs['Color'],em.inputs['Color']);t.links.new(em.outputs[0],out.inputs['Surface'])
        obj.data.materials.append(material)
        camera=r.data('cameras','UVTopCamera');camera.type,camera.ortho_scale='ORTHO',2.4
        cam=r.obj('UVTopCamera',camera);cam.location=(0,0,3);s.camera=cam
        with bpy.context.temp_override(scene=s,view_layer=s.view_layers[0]):bpy.ops.render.render(write_still=True)
        return {'case':case,'image':path,'render_invocations':1,'parameters':report,'settings':info,
            'shader_binding':{'uv_map':coord.uv_map,'active_render_uv':obj.data.uv_layers.active_render.name,'image_size':[128,128],
                'image_source':'Original generated 8x8 checker; no external image, film projection or asset download.','image_colorspace':'Non-Color','extension':tex.extension,'interpolation':tex.interpolation},
            'limits':'2x1 open diagnostic surface; emission checker checks coordinate shape, not calibrated materials, closed geometry or arbitrary seam/UV distortion.'}
