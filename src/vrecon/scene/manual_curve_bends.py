"""Original arc/Bezier/fillet probes; temporary data only, Blender 5.2."""
import bpy
import bmesh
import math
import json
from mathutils import Vector
from vrecon.scene.manual_construction import ResearchScene
from vrecon.scene.manual_curves import CurveScene, curve, node_tree

CASES=['arc_quarter_low','arc_quarter_high','arc_radius_two','arc_center','arc_inverted','arc_points_low',
 'arc_points_reversed','arc_points_inverted','bezier_position','bezier_offset','bezier_offset_wrong',
 'quadratic_low','quadratic_high','fillet_poly_low','fillet_poly_high','fillet_bezier_low',
 'fillet_bezier_high','fillet_poly_source_bezier_mode','fillet_limit_off','fillet_limit_on','fillet_radius_fit']
RENDERS=['fillet_poly_low','fillet_poly_high','fillet_limit_off','fillet_limit_on','fillet_radius_fit']


def store(tree,geometry,name,value,kind='FLOAT',domain='CURVE'):
    n=tree.nodes.new('GeometryNodeStoreNamedAttribute');n.domain=domain;n.data_type=kind
    n.inputs['Name'].default_value=name
    tree.links.new(geometry,n.inputs['Geometry']);tree.links.new(value,n.inputs['Value'])
    return n.outputs['Geometry']


def build(r,case):
    if case not in CASES:raise ValueError(case)
    limited=case in ('fillet_limit_off','fillet_limit_on','fillet_radius_fit')
    coords=[(-.4,0,0),(0,0,0),(0,.4,0),(.4,.4,0)] if limited else [(-1,0,0),(0,0,0),(0,1,0)]
    obj=curve(r,'BendSource',coords,bezier=case.startswith('fillet_bezier'))
    if case.startswith('fillet_bezier'):
        for p in obj.data.splines[0].bezier_points:p.handle_left_type=p.handle_right_type='VECTOR'
    tree,inp,out=node_tree(obj)
    geometry=inp.outputs['Geometry'];primitive=None
    if case.startswith('arc_'):
        primitive=tree.nodes.new('GeometryNodeCurveArc')
        primitive.mode='POINTS' if case.startswith('arc_points') else 'RADIUS'
        primitive.inputs['Resolution'].default_value=4 if case.endswith('_low') else 16
        if primitive.mode=='RADIUS':
            primitive.inputs['Radius'].default_value=2 if case=='arc_radius_two' else 1
            primitive.inputs['Start Angle'].default_value=0
            primitive.inputs['Sweep Angle'].default_value=math.pi/2
        else:
            start,end=(1,0,0),(0,1,0)
            if case=='arc_points_reversed':start,end=end,start
            primitive.inputs['Start'].default_value=start;primitive.inputs['End'].default_value=end
            primitive.inputs['Middle'].default_value=(math.cos(.4),math.sin(.4),0)
        primitive.inputs['Connect Center'].default_value=case=='arc_center'
        primitive.inputs['Invert Arc'].default_value=case in ('arc_inverted','arc_points_inverted')
        geometry=primitive.outputs['Curve']
        if primitive.mode=='POINTS':
            for name,kind in [('Center','FLOAT_VECTOR'),('Normal','FLOAT_VECTOR'),('Radius','FLOAT')]:
                geometry=store(tree,geometry,'arc_'+name.lower(),primitive.outputs[name],kind)
    elif case.startswith('bezier_'):
        primitive=tree.nodes.new('GeometryNodeCurvePrimitiveBezierSegment')
        primitive.mode='POSITION' if case=='bezier_position' else 'OFFSET'
        primitive.inputs['Resolution'].default_value=16
        primitive.inputs['Start'].default_value=(0,0,0);primitive.inputs['End'].default_value=(1,0,1)
        primitive.inputs['Start Handle'].default_value=(0,1,0)
        primitive.inputs['End Handle'].default_value=(0,1,-1) if case=='bezier_offset' else (1,1,0)
        geometry=primitive.outputs['Curve']
    elif case.startswith('quadratic_'):
        primitive=tree.nodes.new('GeometryNodeCurveQuadraticBezier')
        primitive.inputs['Resolution'].default_value=5 if case.endswith('_low') else 17
        primitive.inputs['Start'].default_value=(0,0,0);primitive.inputs['Middle'].default_value=(.5,1,0)
        primitive.inputs['End'].default_value=(1,0,0)
        geometry=primitive.outputs['Curve']
    else:
        primitive=tree.nodes.new('GeometryNodeFilletCurve')
        primitive.inputs['Mode'].default_value='Bézier' if case.startswith('fillet_bezier') or case=='fillet_poly_source_bezier_mode' else 'Poly'
        primitive.inputs['Radius'].default_value=.18 if case=='fillet_radius_fit' else .3 if limited else .25
        primitive.inputs['Limit Radius'].default_value=case=='fillet_limit_on'
        if 'Count' in primitive.inputs:primitive.inputs['Count'].default_value=1 if case=='fillet_poly_low' else 8
        tree.links.new(geometry,primitive.inputs['Curve']);geometry=primitive.outputs['Curve']
        if case.startswith('fillet_bezier') or case=='fillet_poly_source_bezier_mode':
            resolution=tree.nodes.new('GeometryNodeSetSplineResolution')
            resolution.inputs['Resolution'].default_value=2 if case.endswith('_low') else 16
            tree.links.new(geometry,resolution.inputs['Curve']);geometry=resolution.outputs['Curve']
    length=tree.nodes.new('GeometryNodeSplineLength');cyclic=tree.nodes.new('GeometryNodeInputSplineCyclic')
    geometry=store(tree,geometry,'probe_control_count',length.outputs['Point Count'],'INT')
    geometry=store(tree,geometry,'probe_length',length.outputs['Length'])
    geometry=store(tree,geometry,'probe_cyclic',cyclic.outputs['Cyclic'],'BOOLEAN')
    convert=tree.nodes.new('GeometryNodeCurveToMesh');tree.links.new(geometry,convert.inputs['Curve'])
    tree.links.new(convert.outputs['Mesh'],out.inputs['Geometry'])
    return obj,tree,geometry,convert


def measure(r,obj,tree):
    with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
        dg=bpy.context.evaluated_depsgraph_get();dg.update();evaluated=obj.evaluated_get(dg);mesh=evaluated.to_mesh()
        try:
            rows=[]
            for i,v in enumerate(mesh.vertices):
                row={'position':list(v.co)}
                for name in ('probe_control_count','probe_length','probe_cyclic','arc_center','arc_normal','arc_radius'):
                    a=mesh.attributes.get(name)
                    if a:row[name]=list(a.data[i].vector) if a.data_type=='FLOAT_VECTOR' else a.data[i].value
                rows.append(row)
            edges=[list(e.vertices) for e in mesh.edges]
        finally:evaluated.to_mesh_clear()
    positions=[row['position'] for row in rows]
    bounds=[[min(p[i] for p in positions) for i in range(3)],[max(p[i] for p in positions) for i in range(3)]] if positions else None
    backward=sum(abs(a[0])<1e-6 and abs(b[0])<1e-6 and b[1]<a[1]-1e-6 for a,b in zip(positions,positions[1:]))
    primitive=next(n for n in tree.nodes if n.bl_idname in ('GeometryNodeCurveArc','GeometryNodeCurvePrimitiveBezierSegment','GeometryNodeCurveQuadraticBezier','GeometryNodeFilletCurve'))
    settings={'node':primitive.bl_idname,'mode':getattr(primitive,'mode',None),
        'inputs':[{'name':s.name,'identifier':s.identifier,'value':s.default_value if s.type in ('VALUE','INT','BOOLEAN','MENU') else list(s.default_value) if s.type=='VECTOR' else None,'unavailable':s.is_unavailable}
                  for s in primitive.inputs if s.type!='GEOMETRY']}
    return {'vertex_count':len(rows),'edge_count':len(edges),'bounds':bounds,'samples':rows,'edges':edges,
        'source_input_spline_type':obj.data.splines[0].type,
        'backward_vertical_segments':backward,'settings':settings,
        'links':[{'from_node':l.from_node.bl_idname,'from_socket':l.from_socket.identifier,
                  'to_node':l.to_node.bl_idname,'to_socket':l.to_socket.identifier} for l in tree.links]}


def probe():
    result={'version':bpy.app.version_string,'cases':{}}
    for case in CASES:
        with CurveScene() as r:
            obj,tree,geometry,convert=build(r,case);result['cases'][case]=measure(r,obj,tree)
    p=result['cases']['bezier_position']['samples'];q=result['cases']['bezier_offset']['samples']
    result['position_offset_max_difference']=max((Vector(a['position'])-Vector(b['position'])).length for a,b in zip(p,q))
    result['scope']='Selected nondegenerate local-space primitives, one right angle and two close corners; no arbitrary join, smoothness, self-intersection, hollow pipe or production manufacturing certificate.'
    return result


def render_case(case,path):
    if case not in RENDERS:raise ValueError(case)
    with CurveScene() as r:
        obj,tree,geometry,convert=build(r,case);record=measure(r,obj,tree)
        profile=tree.nodes.new('GeometryNodeCurvePrimitiveCircle');profile.mode='RADIUS'
        profile.inputs['Resolution'].default_value=16;profile.inputs['Radius'].default_value=.035
        tree.links.new(profile.outputs['Curve'],convert.inputs['Profile Curve']);convert.inputs['Fill Caps'].default_value=True
        with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
            dg=bpy.context.evaluated_depsgraph_get();dg.update();mesh=bpy.data.meshes.new_from_object(obj.evaluated_get(dg),depsgraph=dg)
        r.owned['meshes'].append(mesh);frozen=r.obj('FrozenSweep',mesh);frozen.location.z=.06
        obj.hide_render=True
        mesh.materials.append(r.material('Copper',(.3,.12,.045)))
        for face in mesh.polygons:face.use_smooth=len(face.vertices)==4
        s=r.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=32;s.cycles.seed=0
        s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=True;s.cycles.denoising_use_gpu=False;s.cycles.denoiser='OPENIMAGEDENOISE'
        s.render.threads_mode='FIXED';s.render.threads=4;s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=480,400,100
        s.render.image_settings.file_format,s.render.image_settings.color_mode,s.render.image_settings.color_depth='PNG','RGBA','8'
        s.view_settings.view_transform,s.view_settings.look='AgX','None';s.view_settings.exposure=0;s.view_settings.gamma=1
        s.view_settings.use_curve_mapping=s.view_settings.use_white_balance=False;s.display_settings.display_device='sRGB'
        floor=r.material('Floor',(.16,.18,.2));r.mesh('Floor',[(-4,-4,0),(4,-4,0),(4,4,0),(-4,4,0)],[(0,1,2,3)],floor)
        world=r.data('worlds','World');world.use_nodes=True;world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.2;s.world=world
        close=case in ('fillet_limit_off','fillet_limit_on','fillet_radius_fit');target=Vector((0,.2,.06) if close else (-.35,.35,.06))
        light=r.data('lights','Area','AREA');light.energy,light.size=350,2
        lamp=r.obj('Area',light);lamp.location=(-2,-3,4);lamp.rotation_euler=(target-lamp.location).to_track_quat('-Z','Y').to_euler()
        cam=r.data('cameras','Camera');cam.type,cam.ortho_scale='ORTHO',1.3 if close else 2.3
        camera=r.obj('Camera',cam);camera.location=target+Vector((.4,-1.7,2.4));camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();s.camera=camera
        s.render.filepath=path
        with bpy.context.temp_override(scene=s,view_layer=s.view_layers[0]):bpy.ops.render.render(scene=s.name,write_still=True)
        return {'case':case,'view':'front','image':path,'version':bpy.app.version_string,'engine':'CYCLES',
            'device':'CPU','threads':4,'samples':32,'seed':0,'resolution':[480,400],'render_invocations':1,
            'parameters':record,'profile_radius':.035,'profile_resolution':16,'presentation_translation_z':.06,
            'rendered_evaluated_static_snapshot':True,'production_preset':False,
            'scope':'Fillet centerline then solid-sided capped sweep; no pipe wall thickness, weld/join or self-intersection certification.'}
