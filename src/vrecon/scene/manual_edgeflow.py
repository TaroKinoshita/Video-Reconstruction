"""Finite subdivision controls and matched-density support-loop comparisons."""
import math
import bpy
import bmesh
from mathutils import Vector
from vrecon.scene.manual_construction import ResearchScene
from vrecon.scene.manual_editmesh import metrics

CASES=['quad_default','quad_onecut','quad_twocuts','quad_opposite','quad_adjacent','ngon_all',
       'unsub_once','unsub_twice','unsub_edited','ring_linear']
SHAPES=['coarse','uniform','support','simple']


def build(case):
    bm=bmesh.new();info={}
    if case=='ring_linear':
        bmesh.ops.create_cube(bm,size=2);edges=[e for e in bm.edges if abs(e.verts[0].co.z-e.verts[1].co.z)>1]
        bmesh.ops.subdivide_edgering(bm,edges=edges,interp_mode='LINEAR',smooth=0,cuts=2,
            profile_shape='SMOOTH',profile_shape_factor=0);info['cuts']=2
    else:
        points=[(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)]
        if case=='ngon_all':points=[(math.cos(i*math.pi/3),math.sin(i*math.pi/3),0) for i in range(6)]
        verts=[bm.verts.new(p) for p in points];face=bm.faces.new(verts);edges=list(face.edges)
        bm.normal_update()
        if case=='quad_default':bmesh.ops.subdivide_edges(bm,edges=edges)
        else:
            cuts=3 if case.startswith('unsub_') else 2 if case in ['quad_twocuts','quad_opposite'] else 1
            selected=edges
            if case=='quad_opposite':selected=[e for e in edges if abs(e.verts[0].co.x-e.verts[1].co.x)<1e-6]
            if case=='quad_adjacent':selected=[e for e in edges if any(v==verts[0] for v in e.verts)]
            bmesh.ops.subdivide_edges(bm,edges=selected,cuts=cuts,smooth=0,fractal=0,
                quad_corner_type='STRAIGHT_CUT',use_grid_fill=True)
            info['cuts']=cuts
            if case.startswith('unsub_'):
                info['before_unsubdivide']={'vertices':len(bm.verts),'faces':len(bm.faces)}
                if case=='unsub_edited':
                    edited=min(bm.verts,key=lambda v:(v.co-Vector((-.5,-.5,0))).length_squared)
                    edited.co.z=.3
                info['before_max_z']=max(v.co.z for v in bm.verts)
                iterations=1 if case=='unsub_once' else 2
                bmesh.ops.unsubdivide(bm,verts=list(bm.verts),iterations=iterations);info['iterations']=iterations
    bm.normal_update()
    return bm,info


def measure(bm):
    result=metrics(bm);positions=result.pop('vertices_coordinates');result.pop('face_centers_and_normals')
    result['face_sizes']=sorted(set(len(f.verts) for f in bm.faces))
    result['surface_area']=sum(f.calc_area() for f in bm.faces)
    result['max_z']=max(v[2] for v in positions)
    target=Vector((1,1,1));nearest=min(positions,key=lambda p:(Vector(p)-target).length_squared)
    result['nearest_to_corner']={'point':nearest,'distance':(Vector(nearest)-target).length}
    if len(positions)<=100:result['source_coordinates']=positions
    return result


def support_source(kind):
    bm=bmesh.new()
    if kind in ['coarse','simple']:bmesh.ops.create_cube(bm,size=2)
    else:
        values=[-1,-.9,.9,1] if kind=='support' else [-1,-1/3,1/3,1]
        verts={}
        def vertex(p):
            key=tuple(round(c,7) for c in p)
            if key not in verts:verts[key]=bm.verts.new(p)
            return verts[key]
        for axis in range(3):
            other=[a for a in range(3) if a!=axis]
            for fixed in [-1,1]:
                for i in range(3):
                    for j in range(3):
                        face=[]
                        for u,v in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]:
                            p=[0,0,0];p[axis]=fixed;p[other[0]]=values[u];p[other[1]]=values[v];face.append(vertex(p))
                        bm.faces.new(face)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.normal_update()
    return bm


def specimen(r,kind):
    mesh=r.data('meshes','Support_'+kind);bm=support_source(kind)
    try:source=measure(bm);bm.to_mesh(mesh)
    finally:bm.free()
    for polygon in mesh.polygons:polygon.use_smooth=True
    obj=r.obj('Support_'+kind,mesh);mod=obj.modifiers.new('DiagnosticSubdivision','SUBSURF')
    mod.subdivision_type='SIMPLE' if kind=='simple' else 'CATMULL_CLARK'
    mod.levels=mod.render_levels=2
    with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
        dg=bpy.context.evaluated_depsgraph_get();dg.update();evaluated=obj.evaluated_get(dg);copy=evaluated.to_mesh();bm=bmesh.new()
        try:bm.from_mesh(copy);bm.normal_update();out=measure(bm)
        finally:bm.free();evaluated.to_mesh_clear()
    return obj,{'case':kind,'source':source,'evaluated':out,'subdivision_type':mod.subdivision_type,'levels':2}


def probe():
    cases={}
    for case in CASES:
        bm,info=build(case)
        try:cases[case]=measure(bm);cases[case].update(info)
        finally:bm.free()
    with ResearchScene() as r:
        for kind in SHAPES:_,cases['shape_'+kind]=specimen(r,kind)
    return {'version':bpy.app.version_string,'cases':cases,
        'scope':'10 local BMesh controls + 4 evaluated source-layout controls. Support grids are constructed directly; no interactive loop routing or slide execution claim.'}


def render_case(kind,path):
    assert kind in ['coarse','uniform','support']
    with ResearchScene() as r:
        s=r.scene;s.render.engine='CYCLES';s.cycles.device,s.cycles.samples='CPU',24;s.cycles.use_denoising=False
        s.render.threads_mode,s.render.threads='FIXED',4
        s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=480,400,100
        s.render.image_settings.file_format,s.render.image_settings.color_mode,s.render.image_settings.color_depth='PNG','RGBA','8'
        s.render.filepath=path;s.view_settings.view_transform,s.view_settings.look='AgX','None'
        s.view_settings.exposure,s.view_settings.gamma=0,1;s.view_settings.use_curve_mapping=s.view_settings.use_white_balance=False
        world=r.data('worlds','SupportWorld');world.use_nodes=True;world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.1;s.world=world
        obj,report=specimen(r,kind);mat=r.material('Support',(.16,.3,.4));mat.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.28;obj.data.materials.append(mat)
        floor=r.material('Floor',(.1,.1,.1));base=r.box('Floor',(6,6,.05),floor);base.location.z=-1.05
        data=r.data('lights','Area','AREA');data.energy,data.size=500,3
        light=r.obj('Area',data);light.location=(4,-3,5);light.rotation_euler=(-light.location).to_track_quat('-Z','Y').to_euler()
        data=r.data('cameras','Camera');data.type,data.ortho_scale='ORTHO',3.4
        cam=r.obj('Camera',data);cam.location=(3,-4,3);cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler();s.camera=cam
        with bpy.context.temp_override(scene=s,view_layer=s.view_layers[0]):bpy.ops.render.render(write_still=True)
        return {'case':kind,'image':path,'render_invocations':1,'parameters':report,
            'limits':'Directly built closed support grid; fixed 2-level Catmull-Clark and smooth face shading. No universal corner radius, pinching/deformation or interactive Loop Cut validation.'}
