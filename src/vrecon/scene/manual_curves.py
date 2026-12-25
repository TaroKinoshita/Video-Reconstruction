"""Original curve section/taper/Geometry Nodes probes for Blender 5.2."""
import bpy
import bmesh
import math
import json
from mathutils import Vector
from vrecon.scene.manual_construction import ResearchScene

CASES=['legacy_open','legacy_capped','legacy_radius_half','legacy_bevel_low',
       'legacy_path_low','legacy_path_high','legacy_scaled','legacy_taper_override',
       'legacy_taper_multiply','legacy_taper_add','legacy_profile','legacy_profile_tilt',
       'legacy_profile_modifier','gn_default','gn_radius_half','gn_set_radius_half',
       'gn_radius_half_scale_two','gn_radius_field','gn_no_profile','gn_open_profile']
RENDER_CASES=['legacy_open','legacy_capped','legacy_taper_override',
              'legacy_taper_multiply','gn_radius_half','gn_radius_field']


class CurveScene(ResearchScene):
    def __init__(self):
        super().__init__();self.owned['curves']=[]

    def __exit__(self,kind,value,traceback):
        for obj in self.owned['objects']:bpy.data.objects.remove(obj,do_unlink=True)
        self.owned['objects']=[]
        for curve in self.owned['curves']:bpy.data.curves.remove(curve)
        super().__exit__(kind,value,traceback)


def curve(r,name,points,cyclic=False,bezier=False,dimensions='3D'):
    data=r.data('curves',name,'CURVE');data.dimensions=dimensions;data.resolution_u=12
    data.render_resolution_u=0
    spline=data.splines.new('BEZIER' if bezier else 'POLY')
    if bezier:
        spline.bezier_points.add(len(points)-1)
        for p,co in zip(spline.bezier_points,points):
            p.co=co;p.handle_left_type=p.handle_right_type='AUTO';p.radius=1
    else:
        spline.points.add(len(points)-1)
        for p,co in zip(spline.points,points):p.co=(*co,1);p.radius=1
    spline.use_cyclic_u=cyclic
    return r.obj(name,data)


def points(obj):
    spline=obj.data.splines[0]
    return spline.bezier_points if spline.type=='BEZIER' else spline.points


def node_tree(obj):
    tree=bpy.data.node_groups.new('ManualResearch_CurveNodes','GeometryNodeTree')
    tree.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    mod=obj.modifiers.new('CurveNodes','NODES');mod.node_group=tree
    return tree,tree.nodes.new('NodeGroupInput'),tree.nodes.new('NodeGroupOutput')


def build(r,case):
    if case not in CASES:raise ValueError(case)
    bend=case in ('legacy_path_low','legacy_path_high')
    obj=curve(r,'Path',[(0,0,0),(.1,0,.7),(.7,0,1.2)] if bend else [(0,0,0),(0,0,1.2)],bezier=bend)
    data=obj.data;data.bevel_mode='ROUND';data.bevel_depth=.08;data.bevel_resolution=3
    data.use_fill_caps=case!='legacy_open';data.fill_mode='FULL';data.twist_mode='MINIMUM'
    if case in ('legacy_radius_half','gn_radius_half','gn_radius_half_scale_two','gn_radius_field'):
        for p in points(obj):p.radius=.5
    if case=='legacy_bevel_low':data.bevel_resolution=0
    if case=='legacy_path_low':data.resolution_u=3
    if case=='legacy_scaled':obj.scale=(2,1,1)
    if case.startswith('legacy_taper'):
        for p in points(obj):p.radius=.5
        taper=curve(r,'Taper',[(-1,.25,0),(1,1,0)],bezier=True,dimensions='2D')
        data.taper_object=taper;data.taper_radius_mode=case.rsplit('_',1)[1].upper()
        taper.hide_render=True
    if case.startswith('legacy_profile'):
        profile=curve(r,'Profile',[(-.08,-.04,0),(.08,-.04,0),(.08,.04,0),(-.08,.04,0)],cyclic=True)
        data.bevel_mode='OBJECT';data.bevel_object=profile;profile.hide_render=True
        if case=='legacy_profile_tilt':
            for p in points(obj):p.tilt=math.pi/2
        if case=='legacy_profile_modifier':
            tree,inp,out=node_tree(profile)
            to_mesh=tree.nodes.new('GeometryNodeCurveToMesh')
            transform=tree.nodes.new('GeometryNodeTransform');transform.inputs['Translation'].default_value=(.2,0,0)
            tree.links.new(inp.outputs['Geometry'],to_mesh.inputs['Curve'])
            tree.links.new(to_mesh.outputs['Mesh'],transform.inputs['Geometry'])
            tree.links.new(transform.outputs['Geometry'],out.inputs['Geometry'])
    if case.startswith('gn_'):
        data.bevel_depth=0
        tree,inp,out=node_tree(obj);geometry=inp.outputs['Geometry']
        if case=='gn_set_radius_half':
            radius=tree.nodes.new('GeometryNodeSetCurveRadius');radius.inputs['Radius'].default_value=.5
            tree.links.new(geometry,radius.inputs['Curve']);geometry=radius.outputs['Curve']
        convert=tree.nodes.new('GeometryNodeCurveToMesh');convert.inputs['Fill Caps'].default_value=True
        tree.links.new(geometry,convert.inputs['Curve'])
        if case!='gn_no_profile':
            if case=='gn_open_profile':
                profile=curve(r,'OpenProfile',[(-.08,-.04,0),(.08,-.04,0),(.08,.04,0)])
                profile.hide_render=True
                info=tree.nodes.new('GeometryNodeObjectInfo');info.inputs['Object'].default_value=profile
                info.inputs['As Instance'].default_value=False
                tree.links.new(info.outputs['Geometry'],convert.inputs['Profile Curve'])
            else:
                circle=tree.nodes.new('GeometryNodeCurvePrimitiveCircle');circle.mode='RADIUS'
                circle.inputs['Resolution'].default_value=16;circle.inputs['Radius'].default_value=.08
                tree.links.new(circle.outputs['Curve'],convert.inputs['Profile Curve'])
        if case=='gn_radius_half_scale_two':convert.inputs['Scale'].default_value=2
        if case=='gn_radius_field':
            radius=tree.nodes.new('GeometryNodeInputRadius');tree.links.new(radius.outputs['Radius'],convert.inputs['Scale'])
        tree.links.new(convert.outputs['Mesh'],out.inputs['Geometry'])
    return obj


def measure(r,obj):
    data,positions=r.snapshot(obj)
    if positions:
        low,high=data['bounds'][0][2],data['bounds'][1][2]
        rings={}
        for label,z in [('start',low),('end',high)]:
            p=[v for v in positions if abs(v[2]-z)<1e-5]
            rings[label]={'vertex_count':len(p),'max_radial_distance':max(math.hypot(v[0],v[1]) for v in p),
                          'width_x':max(v[0] for v in p)-min(v[0] for v in p),
                          'width_y':max(v[1] for v in p)-min(v[1] for v in p)}
        data['endpoint_rings']=rings
    data['source_control_points']=len(points(obj))
    data['settings']={k:getattr(obj.data,k) for k in ('bevel_depth','bevel_resolution','resolution_u',
        'render_resolution_u','use_fill_caps','bevel_mode','taper_radius_mode','twist_mode')}
    data['point_radii']=[p.radius for p in points(obj)]
    data['object_scale']=list(obj.scale)
    data['node_graphs']=[{'nodes':[{'type':n.bl_idname,'name':n.name,
        'scalar_inputs':{s.name:s.default_value for s in n.inputs if s.type in ('VALUE','INT','BOOLEAN')}}
        for n in mod.node_group.nodes],
        'links':[{'from_node':l.from_node.name,'from_socket':l.from_socket.identifier,
                  'to_node':l.to_node.name,'to_socket':l.to_socket.identifier} for l in mod.node_group.links]}
        for mod in obj.modifiers if mod.type=='NODES' and mod.node_group]
    return data,positions


def probe():
    result={'version':bpy.app.version_string,'cases':{}}
    coordinates={}
    for case in CASES:
        with CurveScene() as r:
            obj=build(r,case);record,coords=measure(r,obj)
            if case=='legacy_profile_modifier':
                profile=obj.data.bevel_object
                record['profile_modifier_evaluated']=r.snapshot(profile)[0]
            result['cases'][case]=record;coordinates[case]=coords
    result['profile_modifier_path_exact_match']=coordinates['legacy_profile']==coordinates['legacy_profile_modifier']
    result['taper_controls']={}
    for kind in ('POLY','BEZIER'):
        for descending in (False,True):
            with CurveScene() as r:
                obj=curve(r,'TaperPath',[(0,0,0),(0,0,1.2)])
                obj.data.bevel_depth=.08;obj.data.bevel_resolution=3
                control=[(-1,.25,0),(1,1,0)]
                if descending:control=list(reversed(control))
                taper=curve(r,'TaperControl',control,bezier=kind=='BEZIER',dimensions='2D')
                obj.data.taper_object=taper;obj.data.taper_radius_mode='OVERRIDE'
                result['taper_controls'][kind+('_descending' if descending else '_ascending')]=measure(r,obj)[0]
    # Legacy caps can close appearance yet use unwelded coincident boundary rings.
    with CurveScene() as r:
        obj=build(r,'legacy_capped')
        with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
            dg=bpy.context.evaluated_depsgraph_get();dg.update();evaluated=obj.evaluated_get(dg);mesh=evaluated.to_mesh()
            bm=bmesh.new()
            try:
                bm.from_mesh(mesh);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-6)
                bm.normal_update()
                result['legacy_caps_welded_copy']={'vertices':len(bm.verts),'faces':len(bm.faces),
                    'boundary_edges':sum(e.is_boundary for e in bm.edges),
                    'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges)}
            finally:bm.free();evaluated.to_mesh_clear()
    result['scope']='Selected straight or three-point Bezier curves; endpoint rings only meaningful on straight z-axis fixtures; boundary/volume are not a general solid/intersection certificate.'
    return result


def render_case(case,path):
    if case not in RENDER_CASES:raise ValueError(case)
    with CurveScene() as r:
        obj=build(r,case);record,coords=measure(r,obj)
        # Render the evaluated mesh; preserve the original curve in the test scene.
        with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
            dg=bpy.context.evaluated_depsgraph_get();dg.update()
            mesh=bpy.data.meshes.new_from_object(obj.evaluated_get(dg),depsgraph=dg)
        r.owned['meshes'].append(mesh);frozen=r.obj('StaticMesh',mesh);frozen.matrix_world=obj.matrix_world.copy()
        obj.hide_render=True
        material=r.material('Copper',(.3,.12,.045));mesh.materials.clear();mesh.materials.append(material)
        for face in mesh.polygons:face.use_smooth=len(face.vertices)==4
        s=r.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=32;s.cycles.seed=0
        s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=True;s.cycles.denoising_use_gpu=False;s.cycles.denoiser='OPENIMAGEDENOISE'
        s.render.threads_mode='FIXED';s.render.threads=4;s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=480,400,100
        s.render.image_settings.file_format,s.render.image_settings.color_mode,s.render.image_settings.color_depth='PNG','RGBA','8'
        s.view_settings.view_transform,s.view_settings.look='AgX','None';s.view_settings.exposure=0;s.view_settings.gamma=1
        s.view_settings.use_curve_mapping=s.view_settings.use_white_balance=False;s.display_settings.display_device='sRGB'
        floor=r.material('Floor',(.16,.18,.2));r.mesh('Floor',[(-4,-4,-.01),(4,-4,-.01),(4,4,-.01),(-4,4,-.01)],[(0,1,2,3)],floor)
        world=r.data('worlds','World');world.use_nodes=True;world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.2;s.world=world
        target=Vector((0,0,.6));light=r.data('lights','Area','AREA');light.energy,light.size=300,1.5
        lamp=r.obj('Area',light);lamp.location=(-2,-3,3);lamp.rotation_euler=(target-lamp.location).to_track_quat('-Z','Y').to_euler()
        cam=r.data('cameras','Camera');cam.type,cam.ortho_scale='ORTHO',1.8
        camera=r.obj('Camera',cam);camera.location=(1.6,-2,2.1);camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();s.camera=camera
        s.render.filepath=path
        with bpy.context.temp_override(scene=s,view_layer=s.view_layers[0]):bpy.ops.render.render(scene=s.name,write_still=True)
        return {'case':case,'view':'front','image':path,'version':bpy.app.version_string,'engine':'CYCLES',
            'device':'CPU','threads':4,'samples':32,'seed':0,'resolution':[480,400],'render_invocations':1,
            'parameters':record,'rendered_evaluated_static_snapshot':True,'surface':'Solid-sided tube surface, not a hollow-wall pipe or fluid volume.',
            'production_preset':False}
