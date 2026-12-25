"""Finite cuts/dissolve/triangulation and actual Separate operator controls."""
import math
import bpy
import bmesh
from mathutils import Vector
from mathutils.geometry import intersect_ray_tri
from vrecon.scene.manual_construction import ResearchScene
from vrecon.scene.manual_editmesh import metrics

CASES=['bisect_both','bisect_open','bisect_capped','bisect_reverse',
       'delete_edge','dissolve_flat','limited_none','limited_material','limited_crease','split_edges',
       'tri_fixed','tri_alternate']


def pair(bm,bent=False):
    verts=[bm.verts.new((x,y,.4 if bent and x==1 else 0)) for y in [-.5,.5] for x in [-1,0,1]]
    for i,ids in enumerate([(0,1,4,3),(1,2,5,4)]):
        face=bm.faces.new([verts[j] for j in ids]);face.material_index=i


def build(case):
    bm=bmesh.new();info={}
    if case.startswith('bisect_'):
        bmesh.ops.create_cube(bm,size=2)
        result=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=1e-6,
            plane_co=(0,0,0),plane_no=(-1,0,0) if case=='bisect_reverse' else (1,0,0),
            clear_outer=case!='bisect_both',clear_inner=False,use_snap_center=False)
        edges=[e for e in result['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
        info['cut_boundary_edges']=len(edges)
        if case=='bisect_capped':
            out=bmesh.ops.holes_fill(bm,edges=edges,sides=4)
            for f in out['faces']:f.material_index=1
            info['created_cap_faces']=len(out['faces'])
    elif case.startswith('tri_'):
        verts=[bm.verts.new(p) for p in [(-1,-1,0),(1,-1,0),(1,1,.6),(-1,1,0)]]
        bm.faces.new(verts)
        method='FIXED' if case=='tri_fixed' else 'ALTERNATE'
        bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method=method,ngon_method='BEAUTY');info['quad_method']=method
    else:
        pair(bm,case=='limited_crease');bm.normal_update()
        internal=[e for e in bm.edges if len(e.link_faces)==2]
        if case=='delete_edge':bmesh.ops.delete(bm,geom=internal,context='EDGES')
        elif case=='dissolve_flat':bmesh.ops.dissolve_edges(bm,edges=internal,use_verts=False,use_face_split=False)
        elif case.startswith('limited_'):
            delimit={'MATERIAL'} if case=='limited_material' else set()
            bmesh.ops.dissolve_limit(bm,angle_limit=math.radians(1),verts=list(bm.verts),edges=list(bm.edges),
                use_dissolve_boundaries=False,delimit=delimit);info['delimit']=sorted(delimit)
        elif case=='split_edges':bmesh.ops.split_edges(bm,edges=internal,use_verts=False)
    bm.normal_update()
    if bm.faces:bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    return bm,info


def describe(bm,info):
    result=metrics(bm);result.update(info)
    result['face_sizes']=sorted(len(f.verts) for f in bm.faces)
    result['material_face_counts']={str(i):sum(f.material_index==i for f in bm.faces) for i in sorted({f.material_index for f in bm.faces})}
    result['surface_area']=sum(f.calc_area() for f in bm.faces)
    if 'quad_method' in info:
        point=Vector((.05,.02,2));hits=[]
        for tri in bm.calc_loop_triangles():
            hit=intersect_ray_tri(*(loop.vert.co for loop in tri),Vector((0,0,-1)),point,True)
            if hit is not None:hits.append(float(hit.z))
        result['sample_height']=hits
        result['interior_edges']=[[list(v.co) for v in e.verts] for e in bm.edges if e.is_manifold]
    return result


def probe():
    cases={}
    for case in CASES:
        bm,info=build(case)
        try:cases[case]=describe(bm,info)
        finally:bm.free()
    with ResearchScene() as r:
        for minimum in [4,5]:
            mesh=r.data('meshes','TriangulateSource');bm=bmesh.new();pair(bm);bm.to_mesh(mesh);bm.free()
            obj=r.obj('Triangulate',mesh);mod=obj.modifiers.new('DiagnosticTriangulate','TRIANGULATE')
            mod.min_vertices,mod.quad_method,mod.ngon_method=minimum,'FIXED_ALTERNATE','CLIP'
            with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
                dg=bpy.context.evaluated_depsgraph_get();dg.update();evaluated=obj.evaluated_get(dg);copy=evaluated.to_mesh();bm=bmesh.new()
                try:
                    bm.from_mesh(copy);bm.normal_update();cases['modifier_min'+str(minimum)]=describe(bm,{'minimum':minimum,'source_faces':len(mesh.polygons),'source_face_sizes':[len(p.vertices) for p in mesh.polygons]})
                finally:bm.free();evaluated.to_mesh_clear()
    return {'version':bpy.app.version_string,'cases':cases,
        'scope':'14 BMesh/evaluated modifier controls; Separate tested separately. Knife/partial selection, general caps, UV transfer and arbitrary surface simplification unvalidated.'}


def separate_probe():
    results={}
    for method in ['LOOSE','MATERIAL']:
        with ResearchScene() as r:
            mesh=r.data('meshes','SeparateSource');bm=bmesh.new()
            for i,x in enumerate([-2,0,2]):
                out=bmesh.ops.create_cube(bm,size=1.4)
                bmesh.ops.translate(bm,verts=out['verts'],vec=(x,0,0))
                for face in {f for v in out['verts'] for f in v.link_faces}:face.material_index=i%2
            bm.to_mesh(mesh);bm.free()
            for color in [(.2,.3,.4),(.5,.2,.1)]:mesh.materials.append(r.material('SeparateMaterial',color))
            obj=r.obj('SeparateOwner',mesh);layer=r.scene.view_layers[0]
            layer.objects.active=obj;obj.select_set(True,view_layer=layer)
            try:
                with bpy.context.temp_override(scene=r.scene,view_layer=layer,object=obj,active_object=obj,
                        selected_objects=[obj],selected_editable_objects=[obj]):
                    try:
                        bpy.ops.object.mode_set(mode='EDIT')
                        with bpy.context.temp_override(edit_object=obj):
                            bpy.ops.mesh.select_all(action='DESELECT')
                            edit=bmesh.from_edit_mesh(mesh);next(iter(edit.faces)).select_set(True);bmesh.update_edit_mesh(mesh)
                            selected_count=sum(face.select for face in edit.faces)
                            result=bpy.ops.mesh.separate(type=method)
                    finally:
                        if obj.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
            finally:
                # Adopt only data created by Separate in this isolated owned scene.
                for item in list(r.scene.objects):
                    if item not in r.owned['objects']:r.owned['objects'].append(item)
                    if item.type=='MESH' and item.data not in r.owned['meshes']:r.owned['meshes'].append(item.data)
            objects=[]
            for item in r.scene.objects:
                if item.type!='MESH':continue
                bm=bmesh.new()
                try:bm.from_mesh(item.data);bm.normal_update();report=describe(bm,{})
                finally:bm.free()
                objects.append({'object':item.name,'mesh':item.data.name,'mesh_users':item.data.users,'geometry':report})
            objects.sort(key=lambda row:row['geometry']['bounds'][0][0])
            results[method]={'operator_result':sorted(result),'input_objects':1,'input_closed_parts':3,
                'selected_faces_before':selected_count,'object_count':len(objects),'unique_mesh_count':len({row['mesh'] for row in objects}),'objects':objects}
    return {'version':bpy.app.version_string,'cases':results,
        'scope':'Actual Separate operators in isolated scene on three closed cubes using material slots 0/1/0. One face selected; no rigs/parenting/shared mesh/library cases.'}


def render_case(case,path):
    assert case in ['bisect_open','bisect_capped']
    with ResearchScene() as r:
        s=r.scene;s.render.engine='CYCLES';s.cycles.device,s.cycles.samples='CPU',24;s.cycles.use_denoising=False
        s.render.threads_mode,s.render.threads='FIXED',4
        s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=480,400,100
        s.render.image_settings.file_format,s.render.image_settings.color_mode,s.render.image_settings.color_depth='PNG','RGBA','8'
        s.render.filepath=path;s.view_settings.view_transform,s.view_settings.look='AgX','None'
        s.view_settings.exposure,s.view_settings.gamma=0,1;s.view_settings.use_curve_mapping=s.view_settings.use_white_balance=False
        world=r.data('worlds','CutWorld');world.use_nodes=True;world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.1;s.world=world
        mesh=r.data('meshes','Cut');bm,info=build(case)
        try:report=describe(bm,info);bm.to_mesh(mesh)
        finally:bm.free()
        for color in [(.2,.35,.45),(.4,.22,.07)]:mesh.materials.append(r.material('CutMaterial',color))
        r.obj('Cut',mesh);floor=r.material('Floor',(.12,.12,.12));base=r.box('Floor',(6,6,.05),floor);base.location.z=-1.05
        lamp=r.data('lights','Area','AREA');lamp.energy,lamp.size=500,3
        light=r.obj('Area',lamp);light.location=(4,-3,5);light.rotation_euler=(-light.location).to_track_quat('-Z','Y').to_euler()
        data=r.data('cameras','Camera');data.type,data.ortho_scale='ORTHO',3.3
        cam=r.obj('Camera',data);cam.location=(4,-5,3);cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler();s.camera=cam
        with bpy.context.temp_override(scene=s,view_layer=s.view_layers[0]):bpy.ops.render.render(write_still=True)
        return {'case':case,'image':path,'render_invocations':1,'parameters':report,
            'limits':'Simple cube cut by local x=0 plane; cap material assigned explicitly, no claim of automatic UV/color transfer or arbitrary outline filling.'}
