"""Original trim/direction/seam/interval diagnostics for Blender 5.2."""
import bpy
import bmesh
import math
import json
from mathutils import Vector
from vrecon.scene.manual_construction import ResearchScene
from vrecon.scene.manual_curves import CurveScene, curve, node_tree

CASES=['line_length_raw','exact_119','exact_120','exact_121','exact_boundary_below',
 'exact_boundary_above','exact_short','trim_factor','trim_length','trim_start_after_end',
 'trim_length_inactive_socket','reverse_line','reverse_then_trim','trim_then_reverse',
 'cyclic_raw','cyclic_trim','open_then_trim','trim_then_open','multi_lengths','multi_exact','multi_global_wrong']
RENDERS=['line_length_raw','exact_120','cyclic_trim','open_then_trim']


def store(tree,geometry,name,value,kind='FLOAT',domain='POINT'):
    n=tree.nodes.new('GeometryNodeStoreNamedAttribute');n.domain=domain;n.data_type=kind
    n.inputs['Name'].default_value=name
    tree.links.new(geometry,n.inputs['Geometry']);tree.links.new(value,n.inputs['Value'])
    return n.outputs['Geometry']


def named(tree,name,kind='FLOAT'):
    n=tree.nodes.new('GeometryNodeInputNamedAttribute');n.data_type=kind;n.inputs['Name'].default_value=name
    return n.outputs['Attribute']


def math_node(tree,operation,a,b=None):
    n=tree.nodes.new('ShaderNodeMath');n.operation=operation
    for i,value in enumerate([a] if b is None else [a,b]):
        if isinstance(value,(int,float)):n.inputs[i].default_value=value
        else:tree.links.new(value,n.inputs[i])
    return n.outputs[0]


def active(node,name):
    matches=[s for s in node.inputs if s.name==name and not s.is_unavailable]
    if len(matches)!=1:raise ValueError((node.bl_idname,name,len(matches)))
    return matches[0]


def trim(tree,geometry,mode,start,end,wrong_socket=False):
    node=tree.nodes.new('GeometryNodeTrimCurve');node.mode=mode
    tree.links.new(geometry,node.inputs['Curve'])
    for name,value in [('Start',start),('End',end)]:
        socket=next(s for s in node.inputs if s.name==name and s.is_unavailable) if wrong_socket else active(node,name)
        if isinstance(value,(int,float)):socket.default_value=value
        else:tree.links.new(value,socket)
    return node.outputs['Curve']


def reverse(tree,geometry):
    n=tree.nodes.new('GeometryNodeReverseCurve');tree.links.new(geometry,n.inputs['Curve']);return n.outputs['Curve']


def open_curve(tree,geometry):
    n=tree.nodes.new('GeometryNodeSetSplineCyclic');n.inputs['Cyclic'].default_value=False
    tree.links.new(geometry,n.inputs['Curve']);return n.outputs['Curve']


def build(r,case):
    if case not in CASES:raise ValueError(case)
    cyclic=case in ('cyclic_raw','cyclic_trim','open_then_trim','trim_then_open')
    length={'exact_119':1.19,'exact_121':1.21,'exact_boundary_below':1.399,'exact_boundary_above':1.401,'exact_short':.2}.get(case,1.2)
    coords=[(0,0,.1),(1,0,.1),(1,1,.1),(0,1,.1)] if cyclic else [(0,0,.1),(.1*length/1.2,0,.1),(length*5/6,0,.1),(length,0,.1)]
    obj=curve(r,'TrimPath',coords,cyclic=cyclic)
    if case.startswith('multi_'):
        spline=obj.data.splines.new('POLY');spline.points.add(1)
        for p,co in zip(spline.points,[(0,.5,.1),(.8,.5,.1)]):p.co=(*co,1);p.radius=1
    tree,inp,out=node_tree(obj);geometry=inp.outputs['Geometry']
    spline_length=tree.nodes.new('GeometryNodeSplineLength')
    total_length=tree.nodes.new('GeometryNodeCurveLength');tree.links.new(geometry,total_length.inputs['Curve'])
    geometry=store(tree,geometry,'source_length',spline_length.outputs['Length'],domain='CURVE')
    geometry=store(tree,geometry,'source_total',total_length.outputs['Length'],domain='CURVE')
    count_field=None
    if case.startswith('exact_') or case in ('multi_exact','multi_global_wrong'):
        length_field=total_length.outputs['Length'] if case=='multi_global_wrong' else named(tree,'source_length')
        intervals=math_node(tree,'FLOOR',math_node(tree,'DIVIDE',length_field,.35))
        geometry=store(tree,geometry,'intervals',intervals,'INT','CURVE')
        # Capture before trim: a live Spline Length field used afterwards could be re-evaluated.
        end=math_node(tree,'MULTIPLY',named(tree,'intervals','INT'),.35)
        geometry=trim(tree,geometry,'LENGTH',0,end)
        count_field=math_node(tree,'ADD',named(tree,'intervals','INT'),1)
    if case=='trim_factor':geometry=trim(tree,geometry,'FACTOR',.25,.75)
    if case=='trim_length':geometry=trim(tree,geometry,'LENGTH',.25,.75)
    if case=='trim_start_after_end':geometry=trim(tree,geometry,'FACTOR',.8,.2)
    if case=='trim_length_inactive_socket':geometry=trim(tree,geometry,'LENGTH',.25,.75,True)
    if case=='reverse_line':geometry=reverse(tree,geometry)
    if case=='reverse_then_trim':geometry=trim(tree,reverse(tree,geometry),'LENGTH',0,.35)
    if case=='trim_then_reverse':geometry=reverse(tree,trim(tree,geometry,'LENGTH',0,.35))
    if case=='cyclic_trim':geometry=trim(tree,geometry,'FACTOR',.25,.75)
    if case=='open_then_trim':geometry=trim(tree,open_curve(tree,geometry),'FACTOR',.25,.75)
    if case=='trim_then_open':geometry=open_curve(tree,trim(tree,geometry,'FACTOR',.25,.75))
    endpoints=tree.nodes.new('GeometryNodeCurveEndpointSelection')
    cycle=tree.nodes.new('GeometryNodeInputSplineCyclic')
    geometry=store(tree,geometry,'endpoint',endpoints.outputs['Selection'],'BOOLEAN')
    geometry=store(tree,geometry,'probe_cyclic',cycle.outputs['Cyclic'],'BOOLEAN')
    geometry=store(tree,geometry,'result_length',spline_length.outputs['Length'],domain='CURVE')
    sample=tree.nodes.new('GeometryNodeCurveToPoints')
    sample.mode='COUNT' if count_field is not None else 'LENGTH' if case=='line_length_raw' else 'EVALUATED'
    if count_field is not None:tree.links.new(count_field,sample.inputs['Count'])
    if case=='line_length_raw':sample.inputs['Length'].default_value=.35
    tree.links.new(geometry,sample.inputs['Curve'])
    clouds=store(tree,sample.outputs['Points'],'tangent',sample.outputs['Tangent'],'FLOAT_VECTOR')
    vertices=tree.nodes.new('GeometryNodePointsToVertices');tree.links.new(clouds,vertices.inputs['Points'])
    prototype=r.box('IntervalMarker',(.04,.12,.12));r.scene.collection.objects.unlink(prototype)
    info=tree.nodes.new('GeometryNodeObjectInfo');info.inputs['Object'].default_value=prototype;info.inputs['As Instance'].default_value=True
    inst=tree.nodes.new('GeometryNodeInstanceOnPoints');tree.links.new(clouds,inst.inputs['Points']);tree.links.new(info.outputs['Geometry'],inst.inputs['Instance'])
    join=tree.nodes.new('GeometryNodeJoinGeometry');tree.links.new(vertices.outputs['Mesh'],join.inputs['Geometry']);tree.links.new(inst.outputs['Instances'],join.inputs['Geometry'])
    tree.links.new(join.outputs['Geometry'],out.inputs['Geometry'])
    return obj,prototype,tree


def measure(r,obj,prototype,tree):
    with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
        dg=bpy.context.evaluated_depsgraph_get();dg.update();evaluated=obj.evaluated_get(dg);mesh=evaluated.to_mesh()
        try:
            rows=[]
            for i,v in enumerate(mesh.vertices):
                row={'position':list(v.co)}
                for name in ('source_length','source_total','intervals','endpoint','probe_cyclic','result_length','tangent'):
                    a=mesh.attributes.get(name)
                    if a:row['cyclic' if name=='probe_cyclic' else name]=list(a.data[i].vector) if a.data_type=='FLOAT_VECTOR' else a.data[i].value
                rows.append(row)
        finally:evaluated.to_mesh_clear()
        instance_count=sum(item.is_instance and item.parent and item.parent.original==obj and item.object.original==prototype for item in dg.object_instances)
    groups={}
    for row in rows:groups.setdefault(str(round(row['position'][1],4)),[]).append(row)
    # Intervals meaningful for these straight paths; square chords are not arc certificates.
    steps={k:[(Vector(b['position'])-Vector(a['position'])).length for a,b in zip(values,values[1:])] for k,values in groups.items()}
    return {'samples':rows,'sample_count':len(rows),'instance_count':instance_count,'steps_by_y':steps,
        'trim_inputs':[{'mode':n.mode,'values':[{'name':s.name,'identifier':s.identifier,'available':not s.is_unavailable,
            'value':s.default_value,'linked':s.is_linked} for s in n.inputs if s.name in ('Start','End')]} for n in tree.nodes if n.bl_idname=='GeometryNodeTrimCurve'],
        'links':[{'from_node':l.from_node.bl_idname,'from_socket':l.from_socket.identifier,
                  'to_node':l.to_node.bl_idname,'to_socket':l.to_socket.identifier} for l in tree.links]}


def profile_control(r,reversed_profile):
    obj=curve(r,'ProfilePath',[(0,0,0),(0,0,1.2)])
    tree,inp,out=node_tree(obj)
    circle=tree.nodes.new('GeometryNodeCurvePrimitiveCircle');circle.mode='RADIUS'
    circle.inputs['Resolution'].default_value=16;circle.inputs['Radius'].default_value=.08
    profile=reverse(tree,circle.outputs['Curve']) if reversed_profile else circle.outputs['Curve']
    convert=tree.nodes.new('GeometryNodeCurveToMesh');convert.inputs['Fill Caps'].default_value=True
    tree.links.new(inp.outputs['Geometry'],convert.inputs['Curve']);tree.links.new(profile,convert.inputs['Profile Curve'])
    tree.links.new(convert.outputs['Mesh'],out.inputs['Geometry'])
    with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
        dg=bpy.context.evaluated_depsgraph_get();dg.update();evaluated=obj.evaluated_get(dg);mesh=evaluated.to_mesh();bm=bmesh.new()
        try:
            bm.from_mesh(mesh);bm.normal_update()
            return {'signed_volume':bm.calc_volume(signed=True),'positions':sorted(tuple(v.co) for v in mesh.vertices),
                'boundary_edges':sum(e.is_boundary for e in bm.edges),'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges)}
        finally:bm.free();evaluated.to_mesh_clear()


def probe():
    result={'version':bpy.app.version_string,'cases':{},'profile_controls':{}}
    for case in CASES:
        with CurveScene() as r:
            obj,prototype,tree=build(r,case);result['cases'][case]=measure(r,obj,prototype,tree)
    for reverse_profile in (False,True):
        with CurveScene() as r:result['profile_controls'][str(reverse_profile)]=profile_control(r,reverse_profile)
    result['scope']='Selected positive-length open POLY splines and cyclic square; exact spacing means tested straight local-coordinate distances within float tolerance, not arbitrary analytic arc length or stable animation.'
    return result


def render_case(case,path):
    if case not in RENDERS:raise ValueError(case)
    with CurveScene() as r:
        obj,prototype,tree=build(r,case);record=measure(r,obj,prototype,tree)
        prototype.data.materials.append(r.material('Markers',(.12,.32,.07)))
        rows=record['samples'];guide=curve(r,'SampleGuide',[tuple(row['position']) for row in rows],cyclic=all(row['cyclic'] for row in rows))
        guide.data.bevel_depth=.012;guide.data.bevel_resolution=3;guide.data.use_fill_caps=True
        guide.data.materials.append(r.material('Guide',(.32,.14,.04)))
        s=r.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=32;s.cycles.seed=0
        s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=True;s.cycles.denoising_use_gpu=False;s.cycles.denoiser='OPENIMAGEDENOISE'
        s.render.threads_mode='FIXED';s.render.threads=4;s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=480,400,100
        s.render.image_settings.file_format,s.render.image_settings.color_mode,s.render.image_settings.color_depth='PNG','RGBA','8'
        s.view_settings.view_transform,s.view_settings.look='AgX','None';s.view_settings.exposure=0;s.view_settings.gamma=1
        s.view_settings.use_curve_mapping=s.view_settings.use_white_balance=False;s.display_settings.display_device='sRGB'
        floor=r.material('Floor',(.16,.18,.2));r.mesh('Floor',[(-4,-4,0),(4,-4,0),(4,4,0),(-4,4,0)],[(0,1,2,3)],floor)
        world=r.data('worlds','World');world.use_nodes=True;world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.2;s.world=world
        target=Vector((.6,.35,.15));light=r.data('lights','Area','AREA');light.energy,light.size=350,2
        lamp=r.obj('Area',light);lamp.location=(-2,-3,4);lamp.rotation_euler=(target-lamp.location).to_track_quat('-Z','Y').to_euler()
        cam=r.data('cameras','Camera');cam.type,cam.ortho_scale='ORTHO',2.2
        camera=r.obj('Camera',cam);camera.location=(1.6,-2.5,2.4);camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();s.camera=camera
        s.render.filepath=path
        with bpy.context.temp_override(scene=s,view_layer=s.view_layers[0]):bpy.ops.render.render(scene=s.name,write_still=True)
        return {'case':case,'view':'front','image':path,'version':bpy.app.version_string,'engine':'CYCLES',
            'device':'CPU','threads':4,'samples':32,'seed':0,'resolution':[480,400],'render_invocations':1,
            'parameters':record,'guide':'Separate native POLY curve connecting sampled positions, not hidden original geometry.',
            'prototype_dimensions':[.04,.12,.12],'production_preset':False}
