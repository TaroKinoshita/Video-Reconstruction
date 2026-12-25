"""Finite sharp/seam/custom-normal/crease and topology distinction controls."""
import math
import bpy
import bmesh
from mathutils import Vector
from vrecon.scene.manual_construction import ResearchScene
from vrecon.scene.manual_editmesh import metrics

ASSET_PATH='C:/Program Files/Blender Foundation/Blender 5.2/5.2/datafiles/assets/nodes/geometry_nodes_essentials.blend'
CASES=['flat','smooth','sharp','seam','custom','custom_faces','flipped','recalculated','edge_split',
       'angle_keep','angle_override','angle_low','crease_zero','crease_one','crease_disabled','vertex_crease']


def measure(mesh):
    mesh.update();bm=bmesh.new()
    try:bm.from_mesh(mesh);bm.normal_update();out=metrics(bm)
    finally:bm.free()
    out.pop('face_centers_and_normals');points=out.pop('vertices_coordinates')
    corner=[list(n.vector) for n in mesh.corner_normals]
    dots=[Vector(corner[i]).dot(mesh.polygons[p].normal) for p in range(len(mesh.polygons)) for i in mesh.polygons[p].loop_indices]
    out.update(normals_domain=mesh.normals_domain,has_custom_normals=mesh.has_custom_normals,
        smooth_faces=sum(p.use_smooth for p in mesh.polygons),sharp_edges=sum(e.use_edge_sharp for e in mesh.edges),
        seam_edges=sum(e.use_seam for e in mesh.edges),unique_corner_normals=len({tuple(round(v,5) for v in n) for n in corner}),
        normal_face_dot_range=[min(dots),max(dots)],normal_samples=corner[:12],
        attributes=[{'name':a.name,'domain':a.domain,'type':a.data_type} for a in mesh.attributes])
    if len(points)<=100:out['positions']=points
    target=Vector((1,1,1));out['nearest_corner_distance']=min((Vector(p)-target).length for p in points)
    return out


def angle_modifier(r,obj,angle,ignore):
    with bpy.data.libraries.load(ASSET_PATH,link=False,assets_only=True) as (source,target):
        assert 'Smooth by Angle' in source.node_groups
        target.node_groups=['Smooth by Angle']
    group=target.node_groups[0];assert group is not None
    mod=obj.modifiers.new('DiagnosticSmoothByAngle','NODES');mod.node_group=group
    interface=[{'name':s.name,'identifier':s.identifier,'socket_type':s.socket_type,'in_out':s.in_out}
        for s in group.interface.items_tree if s.item_type=='SOCKET']
    r.set_input(mod,'Angle',angle);r.set_input(mod,'Ignore Sharpness',ignore)
    return {'angle_radians':angle,'ignore_sharpness':ignore,'asset_interface':interface}


def specimen(r,case):
    mesh=r.data('meshes','NormalSource');bm=bmesh.new();bmesh.ops.create_cube(bm,size=2);bm.to_mesh(mesh);bm.free()
    for p in mesh.polygons:p.use_smooth=case!='flat'
    obj=r.obj('NormalOwner',mesh);info={}
    if case in ['sharp','edge_split','angle_keep','angle_override','angle_low']:
        for edge in mesh.edges:edge.use_edge_sharp=True
    if case=='seam':
        for edge in mesh.edges:edge.use_seam=True
    if case=='custom':mesh.normals_split_custom_set([(0,0,1)]*len(mesh.loops))
    if case=='custom_faces':mesh.normals_split_custom_set([tuple(p.normal) for p in mesh.polygons for i in p.loop_indices])
    if case in ['flipped','recalculated']:
        mesh.flip_normals()
        if case=='recalculated':
            bm=bmesh.new()
            try:bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh)
            finally:bm.free()
    if case=='edge_split':
        mod=obj.modifiers.new('DiagnosticEdgeSplit','EDGE_SPLIT');mod.use_edge_angle=False;mod.use_edge_sharp=True
    if case.startswith('angle_'):
        info=angle_modifier(r,obj,math.radians(30 if case=='angle_low' else 120),case!='angle_keep')
    if case.startswith('crease_') or case=='vertex_crease':
        attr=mesh.vertex_creases_ensure() if case=='vertex_crease' else mesh.edge_creases_ensure()
        value=0 if case=='crease_zero' else 1
        for item in attr.data:item.value=value
        mod=obj.modifiers.new('DiagnosticCreaseSubdivision','SUBSURF');mod.subdivision_type='CATMULL_CLARK'
        mod.levels=mod.render_levels=2;mod.use_creases=case!='crease_disabled'
        info={'attribute':attr.name,'domain':attr.domain,'value':value,'use_creases':mod.use_creases,'levels':2}
    source=measure(mesh)
    with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
        dg=bpy.context.evaluated_depsgraph_get();dg.update();evaluated=obj.evaluated_get(dg);copy=evaluated.to_mesh()
        try:out=measure(copy)
        finally:evaluated.to_mesh_clear()
    return obj,{'case':case,'settings':info,'source':source,'evaluated':out}


def probe():
    result={'version':bpy.app.version_string,'cases':{},'scope':'16 finite cube controls; Smooth by Angle uses installed Essentials asset. No modal normal editing/loop selection or general cavity/UV/deformation certification.'}
    before=set(g.name for g in bpy.data.node_groups)
    with ResearchScene() as r:
        for case in CASES:_,result['cases'][case]=specimen(r,case)
    result['new_node_groups_after_cleanup']=sorted(set(g.name for g in bpy.data.node_groups)-before)
    return result


def render_case(case,path):
    assert case in ['flat','smooth','sharp','custom_faces','crease_zero','crease_one']
    with ResearchScene() as r:
        s=r.scene;s.render.engine='CYCLES';s.cycles.device,s.cycles.samples='CPU',24;s.cycles.use_denoising=False
        s.render.threads_mode,s.render.threads='FIXED',4
        s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=480,400,100
        s.render.image_settings.file_format,s.render.image_settings.color_mode,s.render.image_settings.color_depth='PNG','RGBA','8'
        s.render.filepath=path;s.view_settings.view_transform,s.view_settings.look='AgX','None'
        s.view_settings.exposure,s.view_settings.gamma=0,1;s.view_settings.use_curve_mapping=s.view_settings.use_white_balance=False
        world=r.data('worlds','NormalWorld');world.use_nodes=True;world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.1;s.world=world
        obj,report=specimen(r,case);mat=r.material('NormalMaterial',(.16,.3,.4));mat.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.28;obj.data.materials.append(mat)
        floor=r.material('Floor',(.1,.1,.1));base=r.box('Floor',(6,6,.05),floor);base.location.z=-1.05
        data=r.data('lights','Area','AREA');data.energy,data.size=500,3
        light=r.obj('Area',data);light.location=(4,-3,5);light.rotation_euler=(-light.location).to_track_quat('-Z','Y').to_euler()
        data=r.data('cameras','Camera');data.type,data.ortho_scale='ORTHO',3.4
        cam=r.obj('Camera',data);cam.location=(3,-4,3);cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler();s.camera=cam
        with bpy.context.temp_override(scene=s,view_layer=s.view_layers[0]):bpy.ops.render.render(write_still=True)
        return {'case':case,'image':path,'render_invocations':1,'parameters':report,
            'limits':'Only simple cube shade/sharp and crease 0/1 appearances. No bevel, exact radius, ground-contact correction or all-view shading guarantee.'}
