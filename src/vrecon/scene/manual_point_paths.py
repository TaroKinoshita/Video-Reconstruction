"""Point grouping/order/index-transfer diagnostics; Blender 5.2 temporary data."""
import bpy
import math
import json
from mathutils import Vector
from vrecon.scene.manual_construction import ResearchScene
from vrecon.scene.manual_curves import node_tree

CASES=['ungrouped','grouped_unsorted','grouped_weighted','descending','ties','permuted',
 'mesh_direct','singleton','sorted_ungrouped','sorted_grouped','sample_sorted',
 'sample_invalid_default','sample_invalid_clamp','set_position','closed_after']
RENDERS=['ungrouped','grouped_unsorted','grouped_weighted']
BASE=[(17,2),( -3,0),(17,0),(-3,2),(17,1),(-3,1)]


def store(tree,geometry,name,value,kind='FLOAT',domain='POINT'):
    n=tree.nodes.new('GeometryNodeStoreNamedAttribute');n.domain=domain;n.data_type=kind
    n.inputs['Name'].default_value=name;tree.links.new(geometry,n.inputs['Geometry'])
    if isinstance(value,(bool,float,int,tuple,list)):n.inputs['Value'].default_value=value
    else:tree.links.new(value,n.inputs['Value'])
    return n.outputs['Geometry']


def named(tree,name,kind):
    n=tree.nodes.new('GeometryNodeInputNamedAttribute');n.data_type=kind;n.inputs['Name'].default_value=name
    return n.outputs['Attribute']


def build(r,case):
    if case not in CASES:raise ValueError(case)
    rows=[BASE[i] for i in [5,4,1,0,2,3]] if case=='permuted' else list(BASE)
    if case=='singleton':rows.append((99,0))
    positions=[]
    for group,rank in rows:
        positions.append((.4*rank,(0 if group==17 else .8)+(.25 if rank==1 else 0),.1) if group!=99 else (1.2,1.2,.1))
    obj=r.mesh('PointPathSource',positions,[])
    fields={'path_id':('INT',[g for g,k in rows]),'path_order':('FLOAT',[float(k) for g,k in rows]),
        'sample_id':('INT',[(100 if g==17 else 200 if g==-3 else 900)+k for g,k in rows]),
        'input_radius':('FLOAT',[.02+.01*k for g,k in rows])}
    for name,(typ,values) in fields.items():
        a=obj.data.attributes.new(name=name,type=typ,domain='POINT')
        for item,value in zip(a.data,values):item.value=value
    tree,inp,out=node_tree(obj);geometry=inp.outputs['Geometry']
    if case!='mesh_direct':
        cloud=tree.nodes.new('GeometryNodeMeshToPoints');cloud.mode='VERTICES'
        tree.links.new(geometry,cloud.inputs['Mesh']);tree.links.new(named(tree,'input_radius','FLOAT'),cloud.inputs['Radius'])
        geometry=cloud.outputs['Points']
        geometry=store(tree,geometry,'cyclic',True,'BOOLEAN')
    original=geometry
    if case.startswith('sorted_') or case=='sample_sorted':
        sort=tree.nodes.new('GeometryNodeSortElements');sort.domain='POINT'
        tree.links.new(geometry,sort.inputs['Geometry'])
        tree.links.new(named(tree,'path_id','INT'),sort.inputs['Group ID'])
        tree.links.new(named(tree,'path_order','FLOAT'),sort.inputs['Sort Weight'])
        geometry=sort.outputs['Geometry']
    if case.startswith('sample_'):
        sample=tree.nodes.new('GeometryNodeSampleIndex');sample.data_type='INT';sample.domain='POINT'
        sample.clamp=case=='sample_invalid_clamp'
        tree.links.new(original,sample.inputs['Geometry']);tree.links.new(named(tree,'sample_id','INT'),sample.inputs['Value'])
        if case=='sample_sorted':tree.links.new(tree.nodes.new('GeometryNodeInputIndex').outputs['Index'],sample.inputs['Index'])
        else:sample.inputs['Index'].default_value=99
        geometry=store(tree,geometry,'sampled_by_index',sample.outputs['Value'],'INT')
    if case=='set_position':
        setpos=tree.nodes.new('GeometryNodeSetPosition');tree.links.new(geometry,setpos.inputs['Geometry'])
        constant=tree.nodes.new('ShaderNodeCombineXYZ');constant.inputs['Z'].default_value=.2
        tree.links.new(constant.outputs['Vector'],setpos.inputs['Position'])
        tree.links.new(tree.nodes.new('GeometryNodeInputPosition').outputs['Position'],setpos.inputs['Offset'])
        geometry=setpos.outputs['Geometry']
    convert=tree.nodes.new('GeometryNodePointsToCurves');tree.links.new(geometry,convert.inputs['Points'])
    if case not in ('ungrouped','sorted_ungrouped','mesh_direct'):
        tree.links.new(named(tree,'path_id','INT'),convert.inputs['Curve Group ID'])
    if case=='ties':
        constant=tree.nodes.new('ShaderNodeValue');constant.outputs[0].default_value=0
        tree.links.new(constant.outputs[0],convert.inputs['Weight'])
    elif case not in ('ungrouped','grouped_unsorted','sorted_ungrouped','sorted_grouped','mesh_direct'):
        weight=named(tree,'path_order','FLOAT')
        if case=='descending':
            negate=tree.nodes.new('ShaderNodeMath');negate.operation='MULTIPLY';negate.inputs[1].default_value=-1
            tree.links.new(weight,negate.inputs[0]);weight=negate.outputs[0]
        tree.links.new(weight,convert.inputs['Weight'])
    geometry=convert.outputs['Curves']
    if case=='closed_after':
        cyclic=tree.nodes.new('GeometryNodeSetSplineCyclic');cyclic.inputs['Cyclic'].default_value=True
        tree.links.new(geometry,cyclic.inputs['Curve']);geometry=cyclic.outputs['Curve']
    geometry=store(tree,geometry,'probe_cyclic',tree.nodes.new('GeometryNodeInputSplineCyclic').outputs['Cyclic'],'BOOLEAN')
    geometry=store(tree,geometry,'probe_radius',tree.nodes.new('GeometryNodeInputRadius').outputs['Radius'])
    geometry=store(tree,geometry,'probe_spline',tree.nodes.new('GeometryNodeInputIndex').outputs['Index'],'INT','CURVE')
    mesh=tree.nodes.new('GeometryNodeCurveToMesh');tree.links.new(geometry,mesh.inputs['Curve'])
    tree.links.new(mesh.outputs['Mesh'],out.inputs['Geometry'])
    return obj,tree,geometry,mesh


def measure(r,obj,tree):
    with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
        dg=bpy.context.evaluated_depsgraph_get();dg.update();evaluated=obj.evaluated_get(dg);mesh=evaluated.to_mesh()
        try:
            rows=[]
            for i,v in enumerate(mesh.vertices):
                row={'position':list(v.co)}
                for name in ('path_id','path_order','sample_id','input_radius','sampled_by_index','probe_cyclic','probe_radius','probe_spline'):
                    a=mesh.attributes.get(name)
                    if a:row[name]=a.data[i].value
                rows.append(row)
            edges=[list(e.vertices) for e in mesh.edges]
        finally:evaluated.to_mesh_clear()
    groups={}
    for row in rows:groups.setdefault(str(row['probe_spline']),[]).append(row)
    return {'vertex_count':len(rows),'edge_count':len(edges),'samples':rows,'edges':edges,
        'splines':{k:{'path_ids':sorted(set(row['path_id'] for row in values)),
            'sample_ids':[row['sample_id'] for row in values],'orders':[row['path_order'] for row in values],
            'cyclic':values[0]['probe_cyclic']} for k,values in groups.items()},
        'source_sample_ids':[x.value for x in obj.data.attributes['sample_id'].data],
        'index_mismatch_count':sum(row.get('sampled_by_index',row['sample_id'])!=row['sample_id'] for row in rows),
        'links':[{'from_node':l.from_node.bl_idname,'from_socket':l.from_socket.identifier,
                  'to_node':l.to_node.bl_idname,'to_socket':l.to_socket.identifier} for l in tree.links]}


def probe():
    result={'version':bpy.app.version_string,'cases':{}}
    for case in CASES:
        with ResearchScene() as r:
            obj,tree,geometry,mesh=build(r,case);result['cases'][case]=measure(r,obj,tree)
    result['scope']='Six original points/two IDs, one singleton variant; selected point-domain sort/transfer and local-position controls. No general stable-ID lookup, branch junction, leaf geometry, cyclic/animated ordering or separate-Object conversion system.'
    return result


def render_case(case,path):
    if case not in RENDERS:raise ValueError(case)
    with ResearchScene() as r:
        obj,tree,geometry,convert=build(r,case);record=measure(r,obj,tree)
        circle=tree.nodes.new('GeometryNodeCurvePrimitiveCircle');circle.mode='RADIUS'
        circle.inputs['Resolution'].default_value=16;circle.inputs['Radius'].default_value=.025
        tree.links.new(circle.outputs['Curve'],convert.inputs['Profile Curve']);convert.inputs['Fill Caps'].default_value=True
        with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
            dg=bpy.context.evaluated_depsgraph_get();dg.update();mesh=bpy.data.meshes.new_from_object(obj.evaluated_get(dg),depsgraph=dg)
        r.owned['meshes'].append(mesh);frozen=r.obj('FrozenPaths',mesh);obj.hide_render=True
        mesh.materials.append(r.material('Paths',(.12,.32,.07)))
        for face in mesh.polygons:face.use_smooth=len(face.vertices)==4
        s=r.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=32;s.cycles.seed=0
        s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=True;s.cycles.denoising_use_gpu=False;s.cycles.denoiser='OPENIMAGEDENOISE'
        s.render.threads_mode='FIXED';s.render.threads=4;s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=480,400,100
        s.render.image_settings.file_format,s.render.image_settings.color_mode,s.render.image_settings.color_depth='PNG','RGBA','8'
        s.view_settings.view_transform,s.view_settings.look='AgX','None';s.view_settings.exposure=0;s.view_settings.gamma=1
        s.view_settings.use_curve_mapping=s.view_settings.use_white_balance=False;s.display_settings.display_device='sRGB'
        floor=r.material('Floor',(.16,.18,.2));r.mesh('Floor',[(-4,-4,0),(4,-4,0),(4,4,0),(-4,4,0)],[(0,1,2,3)],floor)
        world=r.data('worlds','World');world.use_nodes=True;world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.2;s.world=world
        target=Vector((.4,.5,.1));light=r.data('lights','Area','AREA');light.energy,light.size=350,2
        lamp=r.obj('Area',light);lamp.location=(-2,-3,4);lamp.rotation_euler=(target-lamp.location).to_track_quat('-Z','Y').to_euler()
        cam=r.data('cameras','Camera');cam.type,cam.ortho_scale='ORTHO',1.8
        camera=r.obj('Camera',cam);camera.location=target+Vector((.2,-1.2,2.4));camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();s.camera=camera
        s.render.filepath=path
        with bpy.context.temp_override(scene=s,view_layer=s.view_layers[0]):bpy.ops.render.render(scene=s.name,write_still=True)
        return {'case':case,'view':'front','image':path,'version':bpy.app.version_string,'engine':'CYCLES',
            'device':'CPU','threads':4,'samples':32,'seed':0,'resolution':[480,400],'render_invocations':1,
            'parameters':record,'profile_radius':.025,'rendered_evaluated_static_snapshot':True,
            'production_preset':False,'scope':'Grouping/point-order display only; no plant, branch union or separate editable Objects claim.'}
