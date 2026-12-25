"""Original curve join/mesh bridge/handle diagnostics for Blender 5.2."""
import bpy
import bmesh
import math
import json
from mathutils import Vector
from vrecon.scene.manual_construction import ResearchScene
from vrecon.scene.manual_curves import CurveScene, curve, node_tree

CASES=['join_curves','join_curve_merge_direct','join_mesh_no_merge','join_mesh_all',
 'join_mesh_connected','join_gap_small','join_gap_large','join_one_side','join_branch',
 'mesh_join','mesh_join_muted','mesh_join_muted_swapped','handles_auto','handles_vector','handles_auto_offset',
 'handles_vector_offset','handles_free_offset','handles_flags','handles_simultaneous','handles_simultaneous_default','handles_translated']
RENDERS=['join_curves','join_mesh_all','handles_vector','handles_auto']


def store(tree,geometry,name,value,kind='FLOAT_VECTOR',domain='POINT'):
    n=tree.nodes.new('GeometryNodeStoreNamedAttribute');n.domain=domain;n.data_type=kind
    n.inputs['Name'].default_value=name
    tree.links.new(geometry,n.inputs['Geometry'])
    if isinstance(value,(bool,int,float,tuple,list)):n.inputs['Value'].default_value=value
    else:tree.links.new(value,n.inputs['Value'])
    return n.outputs['Geometry']


def named(tree,name,kind):
    n=tree.nodes.new('GeometryNodeInputNamedAttribute');n.data_type=kind;n.inputs['Name'].default_value=name
    return n.outputs['Attribute']


def info(tree,obj):
    n=tree.nodes.new('GeometryNodeObjectInfo');n.transform_space='ORIGINAL'
    n.inputs['Object'].default_value=obj;n.inputs['As Instance'].default_value=False
    return n.outputs['Geometry']


def mesh_curve(tree,geometry):
    n=tree.nodes.new('GeometryNodeCurveToMesh');tree.links.new(geometry,n.inputs['Curve']);return n.outputs['Mesh']


def curve_mesh(tree,geometry):
    n=tree.nodes.new('GeometryNodeMeshToCurve');n.mode='EDGES'
    tree.links.new(geometry,n.inputs['Mesh']);return n.outputs['Curve']


def set_type(tree,geometry,typ,selection=None,side={'LEFT','RIGHT'}):
    n=tree.nodes.new('GeometryNodeCurveSetHandles');n.mode=side;n.handle_type=typ
    tree.links.new(geometry,n.inputs['Curve'])
    if selection:tree.links.new(selection,n.inputs['Selection'])
    return n.outputs['Curve']


def handle_snapshot(tree,geometry):
    handles=tree.nodes.new('GeometryNodeInputCurveHandlePositions')
    relative=tree.nodes.new('GeometryNodeInputCurveHandlePositions');relative.inputs['Relative'].default_value=True
    for label,node in [('abs',handles),('rel',relative)]:
        for side in ('Left','Right'):geometry=store(tree,geometry,'probe_'+label+'_'+side.lower(),node.outputs[side])
    for typ in ('FREE','AUTO','VECTOR','ALIGN'):
        for label,mode in [('left',{'LEFT'}),('right',{'RIGHT'}),('either',{'LEFT','RIGHT'})]:
            n=tree.nodes.new('GeometryNodeCurveHandleTypeSelection');n.mode=mode;n.handle_type=typ
            geometry=store(tree,geometry,'probe_type_'+label+'_'+typ,n.outputs['Selection'],'BOOLEAN')
    return geometry


def capture_curve_metadata(tree,geometry):
    index=tree.nodes.new('GeometryNodeInputIndex');length=tree.nodes.new('GeometryNodeSplineLength')
    geometry=store(tree,geometry,'probe_spline_index',index.outputs['Index'],'INT','CURVE')
    geometry=store(tree,geometry,'probe_control_count',length.outputs['Point Count'],'INT','CURVE')
    return geometry


def build(r,case):
    if case not in CASES:raise ValueError(case)
    aux=None
    if case.startswith('mesh_join'):
        red=r.material('Red',(.3,.04,.02));blue=r.material('Blue',(.02,.08,.3))
        obj=r.mesh('MeshA',[(-1,0,0),(0,0,0),(0,1,0),(-1,1,0)],[(0,1,2,3)],red)
        other=r.mesh('MeshB',[(.2,0,0),(1.2,0,0),(1.2,1,0),(.2,1,0)],[(0,1,2,3)],blue)
        r.scene.collection.objects.unlink(other)
        tree,inp,out=node_tree(obj)
        a=store(tree,inp.outputs['Geometry'],'probe_weight',True,'BOOLEAN')
        b=store(tree,info(tree,other),'probe_weight',(.2,.4,.6))
        join=tree.nodes.new('GeometryNodeJoinGeometry');join.mute=case in ('mesh_join_muted','mesh_join_muted_swapped')
        first=tree.links.new(a,join.inputs['Geometry']);second=tree.links.new(b,join.inputs['Geometry'])
        if case=='mesh_join_muted_swapped':first.swap_multi_input_sort_id(second)
        tree.links.new(join.outputs['Geometry'],out.inputs['Geometry'])
        return obj,tree,join.outputs['Geometry'],out,None
    if case.startswith('join_'):
        obj=curve(r,'PathA',[(-1,0,.1),(0,0,.1)])
        gap=.0005 if case=='join_gap_small' else .01 if case=='join_gap_large' else 0
        other=curve(r,'PathB',[(gap,0,.1),(1,.5,.1)])
        r.scene.collection.objects.unlink(other)
        tree,inp,out=node_tree(obj)
        a=store(tree,inp.outputs['Geometry'],'probe_mask',True,'BOOLEAN')
        b=store(tree,info(tree,other),'probe_mask',False,'BOOLEAN')
        a=store(tree,a,'probe_weight',True,'BOOLEAN');b=store(tree,b,'probe_weight',(.2,.4,.6))
        join=tree.nodes.new('GeometryNodeJoinGeometry');tree.links.new(a,join.inputs['Geometry']);tree.links.new(b,join.inputs['Geometry'])
        if case=='join_branch':
            third=curve(r,'PathC',[(0,0,.1),(0,-1,.1)]);r.scene.collection.objects.unlink(third)
            tree.links.new(info(tree,third),join.inputs['Geometry'])
        geometry=join.outputs['Geometry']
        if case not in ('join_curves','join_curve_merge_direct'):geometry=mesh_curve(tree,geometry)
        if case not in ('join_curves','join_mesh_no_merge'):
            merge=tree.nodes.new('GeometryNodeMergeByDistance')
            merge.inputs['Mode'].default_value='Connected' if case=='join_mesh_connected' else 'All'
            merge.inputs['Distance'].default_value=.001
            if case=='join_one_side':tree.links.new(named(tree,'probe_mask','BOOLEAN'),merge.inputs['Selection'])
            tree.links.new(geometry,merge.inputs['Geometry']);geometry=merge.outputs['Geometry']
        if case not in ('join_curves','join_curve_merge_direct'):
            aux=geometry;geometry=curve_mesh(tree,geometry)
        geometry=capture_curve_metadata(tree,geometry)
    else:
        obj=curve(r,'HandlePath',[(-1,0,.1),(0,.7,.1),(1,0,.1)],bezier=True)
        if case=='handles_translated':obj.location=(3,-2,.5)
        tree,inp,out=node_tree(obj);geometry=inp.outputs['Geometry']
        index=tree.nodes.new('GeometryNodeInputIndex');select=tree.nodes.new('ShaderNodeMath');select.operation='COMPARE'
        tree.links.new(index.outputs['Index'],select.inputs[0]);select.inputs[1].default_value=1;select.inputs[2].default_value=.01
        selection=select.outputs[0]
        if case.startswith('handles_vector'):geometry=set_type(tree,geometry,'VECTOR')
        if case=='handles_free_offset':geometry=set_type(tree,geometry,'FREE')
        if case=='handles_flags':
            geometry=set_type(tree,geometry,'FREE',selection,{'LEFT'})
            geometry=set_type(tree,geometry,'VECTOR',selection,{'RIGHT'})
        if case.endswith('_offset') or case in ('handles_simultaneous','handles_simultaneous_default','handles_translated'):
            pos=tree.nodes.new('GeometryNodeInputCurveHandlePositions')
            n=tree.nodes.new('GeometryNodeSetCurveHandlePositions');n.mode='LEFT'
            tree.links.new(geometry,n.inputs['Curve']);tree.links.new(selection,n.inputs['Selection'])
            if case in ('handles_simultaneous','handles_simultaneous_default'):
                pos.inputs['Relative'].default_value=True
                if case=='handles_simultaneous':
                    anchor=tree.nodes.new('ShaderNodeCombineXYZ')
                    for socket,value in zip(('X','Y','Z'),(.2,.9,.1)):anchor.inputs[socket].default_value=value
                    tree.links.new(anchor.outputs['Vector'],n.inputs['Position'])
                else:n.inputs['Position'].default_value=(.2,.9,.1)
                tree.links.new(pos.outputs['Left'],n.inputs['Offset'])
            else:
                tree.links.new(pos.outputs['Left'],n.inputs['Position']);n.inputs['Offset'].default_value=(0,.3,0)
            geometry=n.outputs['Curve']
        geometry=handle_snapshot(tree,geometry)
        poly=tree.nodes.new('GeometryNodeCurveSplineType');poly.spline_type='POLY'
        tree.links.new(geometry,poly.inputs['Curve']);aux=mesh_curve(tree,poly.outputs['Curve'])
        geometry=capture_curve_metadata(tree,geometry)
    final_mesh=mesh_curve(tree,geometry);tree.links.new(final_mesh,out.inputs['Geometry'])
    return obj,tree,geometry,out,aux


def read_mesh(r,obj):
    with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
        dg=bpy.context.evaluated_depsgraph_get();dg.update();evaluated=obj.evaluated_get(dg);mesh=evaluated.to_mesh()
        try:
            positions=[list(v.co) for v in mesh.vertices];edges=[list(e.vertices) for e in mesh.edges]
            attributes={}
            for a in mesh.attributes:
                if a.name.startswith('probe_'):
                    attributes[a.name]={'type':a.data_type,'domain':a.domain,'values':[list(v.vector) if a.data_type=='FLOAT_VECTOR' else v.value for v in a.data]}
            materials=[m.name if m else None for m in mesh.materials]
            face_materials=[p.material_index for p in mesh.polygons]
        finally:evaluated.to_mesh_clear()
        world=[list(obj.matrix_world @ Vector(p)) for p in positions]
    adjacency={i:set() for i in range(len(positions))}
    for a,b in edges:adjacency[a].add(b);adjacency[b].add(a)
    unseen=set(adjacency);components=0
    while unseen:
        stack=[unseen.pop()];components+=1
        while stack:
            for neighbor in adjacency[stack.pop()]:
                if neighbor in unseen:unseen.remove(neighbor);stack.append(neighbor)
    return {'vertex_count':len(positions),'edge_count':len(edges),'components':components,
        'degrees':[len(adjacency[i]) for i in range(len(positions))],
        'positions':positions,'world_positions':world,'edges':edges,'attributes':attributes,
        'materials':materials,'face_material_indices':face_materials}


def measure(r,obj,tree,out,aux):
    main=read_mesh(r,obj);additional=None
    if aux:
        link=next(l for l in tree.links if l.to_node==out and l.to_socket.name=='Geometry')
        original=link.from_socket;tree.links.remove(link);tree.links.new(aux,out.inputs['Geometry'])
        try:additional=read_mesh(r,obj)
        finally:
            for l in list(tree.links):
                if l.to_node==out:tree.links.remove(l)
            tree.links.new(original,out.inputs['Geometry'])
    return {'main':main,'auxiliary':additional,'auxiliary_scope':'Exact captured handle controls after POLY type conversion' if obj.type=='CURVE' and obj.data.splines and obj.data.splines[0].type=='BEZIER' else 'Mesh immediately before Mesh to Curve' if aux else None,
        'multi_input_links':[{'from_node':l.from_node.name,'from_socket':l.from_socket.identifier,
            'to_node':l.to_node.name,'sort_id':l.multi_input_sort_id} for l in tree.links if l.to_socket.is_multi_input]}


def probe():
    result={'version':bpy.app.version_string,'cases':{}}
    for case in CASES:
        with CurveScene() as r:
            obj,tree,geometry,out,aux=build(r,case)
            result['cases'][case]=measure(r,obj,tree,out,aux)
    result['scope']='Selected coincident/gapped line segments, one degree-three branch, two mesh faces and one three-control Bezier; no general spline welding/attribute conflict policy, smooth junction, transform stack or animation certificate.'
    return result


def render_case(case,path):
    if case not in RENDERS:raise ValueError(case)
    with CurveScene() as r:
        obj,tree,geometry,out,aux=build(r,case);record=measure(r,obj,tree,out,aux)
        profile=tree.nodes.new('GeometryNodeCurvePrimitiveCircle');profile.mode='RADIUS'
        profile.inputs['Resolution'].default_value=16;profile.inputs['Radius'].default_value=.04
        convert=tree.nodes.new('GeometryNodeCurveToMesh');convert.inputs['Fill Caps'].default_value=True
        tree.links.new(geometry,convert.inputs['Curve']);tree.links.new(profile.outputs['Curve'],convert.inputs['Profile Curve'])
        for l in list(tree.links):
            if l.to_node==out:tree.links.remove(l)
        tree.links.new(convert.outputs['Mesh'],out.inputs['Geometry'])
        with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
            dg=bpy.context.evaluated_depsgraph_get();dg.update();mesh=bpy.data.meshes.new_from_object(obj.evaluated_get(dg),depsgraph=dg)
        r.owned['meshes'].append(mesh);frozen=r.obj('FrozenSweep',mesh);frozen.matrix_world=obj.matrix_world.copy()
        obj.hide_render=True;mesh.materials.clear();mesh.materials.append(r.material('Copper',(.3,.12,.045)))
        for face in mesh.polygons:face.use_smooth=len(face.vertices)==4
        s=r.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=32;s.cycles.seed=0
        s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=True;s.cycles.denoising_use_gpu=False;s.cycles.denoiser='OPENIMAGEDENOISE'
        s.render.threads_mode='FIXED';s.render.threads=4;s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=480,400,100
        s.render.image_settings.file_format,s.render.image_settings.color_mode,s.render.image_settings.color_depth='PNG','RGBA','8'
        s.view_settings.view_transform,s.view_settings.look='AgX','None';s.view_settings.exposure=0;s.view_settings.gamma=1
        s.view_settings.use_curve_mapping=s.view_settings.use_white_balance=False;s.display_settings.display_device='sRGB'
        floor=r.material('Floor',(.16,.18,.2));r.mesh('Floor',[(-4,-4,0),(4,-4,0),(4,4,0),(-4,4,0)],[(0,1,2,3)],floor)
        world=r.data('worlds','World');world.use_nodes=True;world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.2;s.world=world
        target=Vector((0,.3,.1));light=r.data('lights','Area','AREA');light.energy,light.size=350,2
        lamp=r.obj('Area',light);lamp.location=(-2,-3,4);lamp.rotation_euler=(target-lamp.location).to_track_quat('-Z','Y').to_euler()
        cam=r.data('cameras','Camera');cam.type,cam.ortho_scale='ORTHO',2.8
        camera=r.obj('Camera',cam);camera.location=target+Vector((.4,-1.7,2.4));camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();s.camera=camera
        s.render.filepath=path
        with bpy.context.temp_override(scene=s,view_layer=s.view_layers[0]):bpy.ops.render.render(scene=s.name,write_still=True)
        return {'case':case,'view':'front','image':path,'version':bpy.app.version_string,'engine':'CYCLES',
            'device':'CPU','threads':4,'samples':32,'seed':0,'resolution':[480,400],'render_invocations':1,
            'parameters':record,'profile_radius':.04,'profile_resolution':16,'rendered_evaluated_static_snapshot':True,
            'production_preset':False,'scope':'Separate capped splines vs one connected path, or Vector vs Auto handles; no hollow pipe/junction/surface validity certificate.'}
