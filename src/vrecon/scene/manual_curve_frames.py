"""Original curve sampling/frame probes; only temporary Blender data is modified."""
import bpy
import bmesh
import math
import json
from mathutils import Vector
from vrecon.scene.manual_construction import ResearchScene
from vrecon.scene.manual_curves import CurveScene, curve, node_tree

CASES=['line_evaluated','line_count','line_length','bezier_eval_low','bezier_eval_high',
       'bezier_count_low','bezier_count_high','bezier_resample_count','frames_minimum',
       'frames_zup','frames_tilt','frames_unaligned','frames_free','bezier_capture_control']
RENDERS=['frames_minimum','frames_zup','frames_tilt','frames_unaligned']


def store(tree,geometry,name,value,kind='FLOAT_VECTOR'):
    n=tree.nodes.new('GeometryNodeStoreNamedAttribute');n.domain='POINT';n.data_type=kind
    n.inputs['Name'].default_value=name
    tree.links.new(geometry,n.inputs['Geometry']);tree.links.new(value,n.inputs['Value'])
    return n.outputs['Geometry']


def build(r,case):
    if case not in CASES:raise ValueError(case)
    linear=case.startswith('line_')
    coordinates=[(0,0,.1),(.1,0,.1),(1,0,.1),(1.2,0,.1)] if linear else [
        (0,0,.1),(.05,.25,.5),(.8,.3,1.1),(1.2,-.25,1.4)]
    if case=='frames_free':coordinates=[(x,0,z) for x,y,z in coordinates]
    obj=curve(r,'FramePath',coordinates,bezier=not linear)
    tree,inp,out=node_tree(obj);geometry=inp.outputs['Geometry']
    resolution=tree.nodes.new('GeometryNodeSetSplineResolution')
    resolution.inputs['Resolution'].default_value=2 if case.endswith('_low') else 32
    tree.links.new(geometry,resolution.inputs['Curve']);geometry=resolution.outputs['Curve']
    normal=tree.nodes.new('GeometryNodeSetCurveNormal')
    normal.inputs['Mode'].default_value='Z Up' if case=='frames_zup' else 'Free' if case=='frames_free' else 'Minimum Twist'
    if case=='frames_free':normal.inputs['Normal'].default_value=(0,1,0)
    tree.links.new(geometry,normal.inputs['Curve']);geometry=normal.outputs['Curve']
    if case=='frames_tilt':
        tilt=tree.nodes.new('GeometryNodeSetCurveTilt');tilt.inputs['Tilt'].default_value=math.pi/2
        tree.links.new(geometry,tilt.inputs['Curve']);geometry=tilt.outputs['Curve']
    parameter=tree.nodes.new('GeometryNodeSplineParameter')
    geometry=store(tree,geometry,'control_factor',parameter.outputs['Factor'],'FLOAT')
    if case=='bezier_capture_control':
        tangent=tree.nodes.new('GeometryNodeInputTangent')
        geometry=store(tree,geometry,'captured_control_tangent',tangent.outputs['Tangent'])
    if case=='bezier_resample_count':
        resample=tree.nodes.new('GeometryNodeResampleCurve');resample.inputs['Mode'].default_value='Count'
        resample.inputs['Count'].default_value=13
        tree.links.new(geometry,resample.inputs['Curve']);geometry=resample.outputs['Curve']
    sample=tree.nodes.new('GeometryNodeCurveToPoints')
    sample.mode='EVALUATED' if case in ('line_evaluated','bezier_eval_low','bezier_eval_high','bezier_resample_count','bezier_capture_control') else 'LENGTH' if case=='line_length' else 'COUNT'
    if 'Count' in sample.inputs:sample.inputs['Count'].default_value=7 if linear else 13
    if 'Length' in sample.inputs:sample.inputs['Length'].default_value=.35
    tree.links.new(geometry,sample.inputs['Curve'])
    clouds=store(tree,sample.outputs['Points'],'sample_tangent',sample.outputs['Tangent'])
    clouds=store(tree,clouds,'sample_normal',sample.outputs['Normal'])
    vertices=tree.nodes.new('GeometryNodePointsToVertices');tree.links.new(clouds,vertices.inputs['Points'])
    prototype=r.box('FrameMarker',(.22,.035,.075))
    r.scene.collection.objects.unlink(prototype)
    info=tree.nodes.new('GeometryNodeObjectInfo');info.inputs['Object'].default_value=prototype
    info.inputs['As Instance'].default_value=True
    inst=tree.nodes.new('GeometryNodeInstanceOnPoints')
    tree.links.new(clouds,inst.inputs['Points']);tree.links.new(info.outputs['Geometry'],inst.inputs['Instance'])
    if case!='frames_unaligned':tree.links.new(sample.outputs['Rotation'],inst.inputs['Rotation'])
    join=tree.nodes.new('GeometryNodeJoinGeometry')
    tree.links.new(vertices.outputs['Mesh'],join.inputs['Geometry']);tree.links.new(inst.outputs['Instances'],join.inputs['Geometry'])
    tree.links.new(join.outputs['Geometry'],out.inputs['Geometry'])
    return obj,prototype,tree


def measure(r,obj,prototype,tree):
    with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
        dg=bpy.context.evaluated_depsgraph_get();dg.update();evaluated=obj.evaluated_get(dg);mesh=evaluated.to_mesh()
        try:
            data=[]
            for i,v in enumerate(mesh.vertices):
                attrs={}
                for name in ('sample_tangent','sample_normal','captured_control_tangent','control_factor'):
                    a=mesh.attributes.get(name)
                    if a:attrs[name]=list(a.data[i].vector) if a.data_type=='FLOAT_VECTOR' else a.data[i].value
                data.append({'position':list(v.co),**attrs})
        finally:evaluated.to_mesh_clear()
        instances=[]
        for item in dg.object_instances:
            if item.is_instance and item.parent and item.parent.original==obj and item.object.original==prototype:
                matrix=item.matrix_world
                instances.append({'position':list(matrix.translation),
                    'axes':[list(matrix.to_3x3().col[i].normalized()) for i in range(3)]})
    # Match instance and sample by location; ordering is not assumed to be stable.
    for row in data:
        item=min(instances,key=lambda a:(Vector(a['position'])-Vector(row['position'])).length)
        row['instance_match_error']=(Vector(item['position'])-Vector(row['position'])).length
        row['instance_axes']=item['axes']
    t=[Vector(row['sample_tangent']) for row in data];n=[Vector(row['sample_normal']) for row in data]
    distances=[(Vector(b['position'])-Vector(a['position'])).length for a,b in zip(data,data[1:])]
    metrics={'sample_count':len(data),'instance_count':len(instances),
        'chord_lengths':distances,'minimum_chord':min(distances),'maximum_chord':max(distances),
        'max_tangent_norm_error':max(abs(v.length-1) for v in t),
        'max_normal_norm_error':max(abs(v.length-1) for v in n),
        'max_abs_tangent_normal_dot':max(abs(a.dot(b)) for a,b in zip(t,n)),
        'minimum_z_axis_tangent_dot':min(Vector(row['instance_axes'][2]).dot(tv) for row,tv in zip(data,t)),
        'minimum_x_axis_normal_dot':min(Vector(row['instance_axes'][0]).dot(nv) for row,nv in zip(data,n))}
    settings={'resolution':next(n for n in tree.nodes if n.bl_idname=='GeometryNodeSetSplineResolution').inputs['Resolution'].default_value,
        'sample_mode':next(n for n in tree.nodes if n.bl_idname=='GeometryNodeCurveToPoints').mode,
        'sample_count_input':next(n for n in tree.nodes if n.bl_idname=='GeometryNodeCurveToPoints').inputs['Count'].default_value if 'Count' in next(n for n in tree.nodes if n.bl_idname=='GeometryNodeCurveToPoints').inputs else None,
        'sample_length_input':next(n for n in tree.nodes if n.bl_idname=='GeometryNodeCurveToPoints').inputs['Length'].default_value if 'Length' in next(n for n in tree.nodes if n.bl_idname=='GeometryNodeCurveToPoints').inputs else None,
        'normal_mode':next(n for n in tree.nodes if n.bl_idname=='GeometryNodeSetCurveNormal').inputs['Mode'].default_value,
        'rotation_connected':any(l.to_socket.name=='Rotation' and l.to_node.bl_idname=='GeometryNodeInstanceOnPoints' for l in tree.links),
        'tilt':next((n.inputs['Tilt'].default_value for n in tree.nodes if n.bl_idname=='GeometryNodeSetCurveTilt'),0)}
    return {'metrics':metrics,'settings':settings,'samples':data,
        'links':[{'from_node':l.from_node.bl_idname,'from_socket':l.from_socket.identifier,
                  'to_node':l.to_node.bl_idname,'to_socket':l.to_socket.identifier} for l in tree.links]}


def probe():
    result={'version':bpy.app.version_string,'cases':{}}
    for case in CASES:
        with CurveScene() as r:
            obj,prototype,tree=build(r,case);result['cases'][case]=measure(r,obj,prototype,tree)
    low,high=(result['cases'][k]['samples'] for k in ('bezier_count_low','bezier_count_high'))
    result['low_high_count_max_position_difference']=max((Vector(a['position'])-Vector(b['position'])).length for a,b in zip(low,high))
    resampled=result['cases']['bezier_resample_count']['samples']
    result['resampled_direct_count_max_position_difference']=max((Vector(a['position'])-Vector(b['position'])).length for a,b in zip(resampled,high))
    result['scope']='Selected open nondegenerate POLY/AUTO Bezier curves with positive lengths, fixed point counts and single prototype; no branch/cyclic/animation/Free-normal general certificate.'
    return result


def render_case(case,path):
    if case not in RENDERS:raise ValueError(case)
    with CurveScene() as r:
        obj,prototype,tree=build(r,case);record=measure(r,obj,prototype,tree)
        material=r.material('FrameMarker',(.12,.32,.07));prototype.data.materials.append(material)
        # A separate native curve depicts the shared path; it is not extra instances.
        guide=curve(r,'Guide',[tuple(p.co) for p in obj.data.splines[0].bezier_points],bezier=True)
        guide.data.resolution_u=32
        guide.data.bevel_depth=.012;guide.data.bevel_resolution=3;guide.data.use_fill_caps=True
        guide.data.materials.append(r.material('Guide',(.23,.12,.04)))
        s=r.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=32;s.cycles.seed=0
        s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=True;s.cycles.denoising_use_gpu=False;s.cycles.denoiser='OPENIMAGEDENOISE'
        s.render.threads_mode='FIXED';s.render.threads=4;s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=480,400,100
        s.render.image_settings.file_format,s.render.image_settings.color_mode,s.render.image_settings.color_depth='PNG','RGBA','8'
        s.view_settings.view_transform,s.view_settings.look='AgX','None';s.view_settings.exposure=0;s.view_settings.gamma=1
        s.view_settings.use_curve_mapping=s.view_settings.use_white_balance=False;s.display_settings.display_device='sRGB'
        floor=r.material('Floor',(.16,.18,.2));r.mesh('Floor',[(-4,-4,0),(4,-4,0),(4,4,0),(-4,4,0)],[(0,1,2,3)],floor)
        world=r.data('worlds','World');world.use_nodes=True;world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.2;s.world=world
        target=Vector((.6,0,.75));light=r.data('lights','Area','AREA');light.energy,light.size=400,2
        lamp=r.obj('Area',light);lamp.location=(-2,-3,4);lamp.rotation_euler=(target-lamp.location).to_track_quat('-Z','Y').to_euler()
        cam=r.data('cameras','Camera');cam.type,cam.ortho_scale='ORTHO',2.4
        camera=r.obj('Camera',cam);camera.location=(2.6,-4,2.4);camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();s.camera=camera
        s.render.filepath=path
        with bpy.context.temp_override(scene=s,view_layer=s.view_layers[0]):bpy.ops.render.render(scene=s.name,write_still=True)
        return {'case':case,'view':'front','image':path,'version':bpy.app.version_string,'engine':'CYCLES',
            'device':'CPU','threads':4,'samples':32,'seed':0,'resolution':[480,400],'render_invocations':1,
            'parameters':{'settings':record['settings'],'metrics':record['metrics']},
            'native_guide_separate':True,'prototype_dimensions':[.22,.035,.075],
            'production_preset':False,'scope':'Live GN instances and one native guide; no botanical leaf or orientation/spacing performance certificate.'}
