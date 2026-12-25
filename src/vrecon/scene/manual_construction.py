"""Original Mirror/Array/Boolean probes and render cases for Blender 5.2.0.

Run probe() or render_case(case, output_path, view='front') inside Blender.
Only temporary research data and the supplied render path are modified.
The Array node group comes from the installed official Essentials library.
"""
import math
import bpy
import bmesh
from mathutils import Vector


ASSET_PATH = 'C:/Program Files/Blender Foundation/Blender 5.2/5.2/datafiles/assets/nodes/geometry_nodes_essentials.blend'


class ResearchScene:
    def __init__(self):
        self.original_scene, self.original_file = bpy.context.scene, bpy.data.filepath
        self.before_groups = set(g.name for g in bpy.data.node_groups)
        self.scene = bpy.data.scenes.new('ManualResearch_Construction')
        self.owned = {k: [] for k in ['objects','meshes','materials','lights','cameras','worlds']}
        self.array_group = None

    def __enter__(self):
        return self

    def __exit__(self, kind, value, traceback):
        for obj in self.owned['objects']:
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.scenes.remove(self.scene)
        for category in ['meshes','materials','lights','cameras','worlds']:
            for block in self.owned[category]:
                if block.users == 0:
                    getattr(bpy.data,category).remove(block)
        names = set(g.name for g in bpy.data.node_groups)-self.before_groups
        for name in names:
            bpy.data.node_groups[name].use_fake_user = False
        for attempt in range(len(names)+1):
            for name in list(names):
                if name in bpy.data.node_groups and bpy.data.node_groups[name].users == 0:
                    bpy.data.node_groups.remove(bpy.data.node_groups[name])
                    names.remove(name)
        if names:
            raise RuntimeError('Research node groups still have users: '+str(sorted(names)))
        assert bpy.context.scene == self.original_scene and bpy.data.filepath == self.original_file

    def data(self, category, name, *args):
        block = getattr(bpy.data,category).new('ManualResearch_'+name,*args)
        self.owned[category].append(block)
        return block

    def obj(self, name, data):
        obj = self.data('objects',name,data)
        self.scene.collection.objects.link(obj)
        return obj

    def mesh(self, name, vertices, faces, material=None):
        mesh = self.data('meshes',name)
        mesh.from_pydata(vertices,[],faces)
        mesh.update()
        if material:
            mesh.materials.append(material)
        return self.obj(name,mesh)

    def box(self, name, dimensions=(.4,.2,.6), material=None, half=False, gap=0):
        x,y,z = dimensions
        lo,hi = (gap,x+gap) if half else (-x/2,x/2)
        vertices = [(lo,-y/2,0),(hi,-y/2,0),(hi,y/2,0),(lo,y/2,0),
                    (lo,-y/2,z),(hi,-y/2,z),(hi,y/2,z),(lo,y/2,z)]
        faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        return self.mesh(name,vertices,faces[:-1] if half else faces,material)

    def cylinder(self, name, material=None, count=32, radius=.32):
        vertices = [(radius*math.cos(2*math.pi*i/count), y, .95+radius*math.sin(2*math.pi*i/count))
                    for y in [-.6,.6] for i in range(count)]
        faces = [tuple(range(count)),tuple(range(2*count-1,count-1,-1))]
        faces += [(i,i+count,(i+1)%count+count,(i+1)%count) for i in range(count)]
        return self.mesh(name,vertices,faces,material)

    def material(self, name, color):
        mat = self.data('materials',name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get('Principled BSDF')
        bsdf.inputs['Base Color'].default_value = (*color,1)
        bsdf.inputs['Roughness'].default_value = .4
        return mat

    def asset_array(self, obj, settings):
        if self.array_group is None:
            with bpy.data.libraries.load(ASSET_PATH,link=False,assets_only=True) as (source,target):
                target.node_groups = ['Array']
            self.array_group = target.node_groups[0]
            if self.array_group is None:
                raise RuntimeError('Official Array asset unavailable')
        modifier = obj.modifiers.new('ArrayAsset','NODES')
        modifier.node_group = self.array_group
        for name,value in settings.items():
            self.set_input(modifier,name,value)
        return modifier

    def set_input(self, modifier, name, value):
        if isinstance(name,tuple):
            label,socket_type = name
        else:
            label,socket_type = name,None
        matches = [s for s in modifier.node_group.interface.items_tree
                   if s.item_type=='SOCKET' and s.in_out=='INPUT' and s.name==label
                   and (socket_type is None or s.socket_type==socket_type)]
        if len(matches) != 1:
            raise ValueError('Ambiguous/missing asset input: '+str(name))
        wrapper = getattr(modifier.properties.inputs,matches[0].identifier)
        wrapper.value = value
        obj = modifier.id_data
        obj.update_tag()
        return matches[0].identifier

    def snapshot(self, obj):
        with bpy.context.temp_override(scene=self.scene,view_layer=self.scene.view_layers[0]):
            depsgraph = bpy.context.evaluated_depsgraph_get()
            depsgraph.update()
            evaluated = obj.evaluated_get(depsgraph)
            mesh = evaluated.to_mesh()
            try:
                points = sorted(tuple(round(c,6) for c in evaluated.matrix_world @ v.co) for v in mesh.vertices)
                bm = bmesh.new()
                try:
                    bm.from_mesh(mesh)
                    bm.transform(evaluated.matrix_world)
                    data = {'vertices':len(mesh.vertices),'faces':len(mesh.polygons),
                            'boundary_edges':sum(e.is_boundary for e in bm.edges),
                            'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),
                            'absolute_signed_volume':abs(bm.calc_volume(signed=True)) if bm.faces else 0}
                finally:
                    bm.free()
                data['bounds'] = [[min(p[i] for p in points) for i in range(3)],
                                  [max(p[i] for p in points) for i in range(3)]] if points else None
                data['materials'] = [m.name if m else None for m in mesh.materials]
                data['material_face_counts'] = {str(i):sum(p.material_index==i for p in mesh.polygons)
                                                for i in sorted({p.material_index for p in mesh.polygons})}
            finally:
                evaluated.to_mesh_clear()
            instances = [tuple(round(c,6) for c in item.matrix_world.translation)
                         for item in depsgraph.object_instances if item.is_instance and item.parent
                         and item.parent.original==obj]
            data['instances'] = sorted(instances)
            data['instance_count'] = len(instances)
            return data,points


def add_mirror(obj):
    mirror = obj.modifiers.new('DiagnosticMirror','MIRROR')
    mirror.use_axis = (True,False,False)
    mirror.use_mirror_merge,mirror.use_clip,mirror.merge_threshold = True,True,.001
    return mirror


def add_bevel(obj, width=.01):
    bevel = obj.modifiers.new('DiagnosticBevel','BEVEL')
    bevel.width,bevel.segments,bevel.harden_normals = width,3,True
    return bevel


def probe():
    result = {'version':bpy.app.version_string,'scope':'Small original evaluated-geometry probes; not arbitrary-topology or performance guarantees'}
    with ResearchScene() as r:
        half = r.box('Half',(.8,.5,.9),half=True)
        mirror = add_mirror(half)
        result['mirror_welded'],_ = r.snapshot(half)
        mirror.use_mirror_merge = False
        result['mirror_clip_without_merge'],_ = r.snapshot(half)
        gap = r.box('Gap',(.8,.5,.9),half=True,gap=.06)
        add_mirror(gap)
        result['mirror_clip_with_remote_gap'],_ = r.snapshot(gap)
        reference = r.obj('MirrorReference',None)
        reference.location.x = 1.5
        solid = r.box('ReferenceSolid',(.8,.5,.9))
        for v in solid.data.vertices:
            v.co.x += .4
        add_mirror(solid).mirror_object = reference
        result['mirror_external_plane'],_ = r.snapshot(solid)
        multi = r.box('Multiaxis',(.2,.2,.2))
        for vertex in multi.data.vertices:
            vertex.co += Vector((.6,.6,.6))
        multi_mirror = add_mirror(multi)
        multi_mirror.use_mirror_merge = False
        multi_mirror.use_axis = (True,True,False)
        result['mirror_two_axes'],_ = r.snapshot(multi)
        multi_mirror.use_axis = (True,True,True)
        result['mirror_three_axes'],_ = r.snapshot(multi)

        legacy_obj = r.box('Legacy')
        legacy = legacy_obj.modifiers.new('LegacyArray','ARRAY')
        legacy.count,legacy.use_relative_offset,legacy.use_constant_offset = 4,True,True
        legacy.relative_offset_displace,legacy.constant_offset_displace = (1,0,0),(.1,0,0)
        result['legacy_relative_plus_constant'],_ = r.snapshot(legacy_obj)
        legacy_obj.scale.x = 2
        result['legacy_scaled'],_ = r.snapshot(legacy_obj)
        legacy_obj.scale.x = 1
        legacy.fit_type,legacy.fit_length = 'FIT_LENGTH',2.1
        result['legacy_fit_length'],_ = r.snapshot(legacy_obj)
        legacy_obj.scale.x = 2
        result['legacy_fit_length_scaled'],_ = r.snapshot(legacy_obj)
        cap_obj = r.box('Cap',(.2,.2,.3))
        legacy_obj.scale.x = 1
        legacy.fit_type,legacy.count = 'FIXED_COUNT',3
        legacy.use_relative_offset,legacy.constant_offset_displace = False,(1,0,0)
        legacy.start_cap,legacy.end_cap = cap_obj,cap_obj
        result['legacy_caps'],_ = r.snapshot(legacy_obj)

        asset_obj = r.box('AssetLine')
        asset = r.asset_array(asset_obj,{'Shape':'Line','Offset Method':'Offset','Count':4,
                                      'Translation':(.5,0,0),'Realize Instances':True,'Merge':False})
        result['asset_line_realized'],_ = r.snapshot(asset_obj)
        asset_obj.scale.x = 2
        result['asset_line_scaled'],_ = r.snapshot(asset_obj)
        asset_obj.scale.x = 1
        r.set_input(asset,'Realize Instances',False)
        result['asset_line_instances'],_ = r.snapshot(asset_obj)
        for name,value in {'Realize Instances':True,'Randomize':True,'Randomize Offset':(.07,.05,0),
                           'Randomize Rotation':(0,0,.2),'Exclude First':False,'Seed':7}.items():
            r.set_input(asset,name,value)
        r.set_input(asset,('Randomize Scale','NodeSocketFloat'),.05)
        result['asset_seed7'],first = r.snapshot(asset_obj)
        _,repeat = r.snapshot(asset_obj)
        r.set_input(asset,'Seed',8)
        result['asset_seed8'],different = r.snapshot(asset_obj)
        result['seed_checks'] = {'repeat_same_seed':first==repeat,'changed_seed_changes_geometry':first!=different}

        blue,orange = r.material('ProbeBlue',(.05,.2,.3)),r.material('ProbeCut',(.6,.15,.025))
        wall = r.box('Wall',(2.2,.32,1.7),blue)
        cutter = r.cylinder('Cutter',orange)
        boolean = wall.modifiers.new('Window','BOOLEAN')
        boolean.operation,boolean.object = 'DIFFERENCE',cutter
        result['boolean_closed_solvers'] = {}
        expected = 2.2*.32*1.7 - (32/2*.32**2*math.sin(2*math.pi/32))*.32
        for solver in ['FLOAT','EXACT','MANIFOLD']:
            boolean.solver = solver
            data,_ = r.snapshot(wall)
            result['boolean_closed_solvers'][solver] = data
            assert abs(data['absolute_signed_volume']-expected) < 1e-4,(solver,data['absolute_signed_volume'],expected)
            assert data['nonmanifold_edges'] == 0
        boolean.solver,boolean.material_mode = 'EXACT','INDEX'
        result['boolean_index_material'],_ = r.snapshot(wall)
        boolean.material_mode = 'TRANSFER'
        result['boolean_transfer_material'],_ = r.snapshot(wall)
        result['boolean_base_material_slots_after_transfer'] = len(wall.data.materials)
        plane = r.mesh('PlaneCutter',[(0,-1,-.5),(0,1,-.5),(0,1,2.5),(0,-1,2.5)],[(0,1,2,3)])
        plane_wall = r.box('PlaneWall',(2.2,.32,1.7),blue)
        plane_bool = plane_wall.modifiers.new('PlaneDifference','BOOLEAN')
        plane_bool.solver,plane_bool.operation,plane_bool.object = 'MANIFOLD','DIFFERENCE',plane
        result['manifold_plane_difference'],_ = r.snapshot(plane_wall)

        linked = r.obj('LinkedObject',half.data)
        linked.location.x = 4
        result['linked_mesh_objects'] = {'separate_objects':linked!=half,'shared_mesh':linked.data==half.data,
                                         'independent_locations':list(linked.location)!=list(half.location)}
        assert result['mirror_welded']['vertices']==12 and result['mirror_welded']['nonmanifold_edges']==0
        assert result['mirror_clip_without_merge']['vertices']==16
        assert result['mirror_clip_with_remote_gap']['boundary_edges']>0
        assert result['mirror_external_plane']['bounds'][0][0]==0 and result['mirror_external_plane']['bounds'][1][0]==3
        assert result['mirror_two_axes']['vertices']==32 and result['mirror_three_axes']['vertices']==64
        assert result['legacy_relative_plus_constant']['vertices']==32
        assert abs(result['legacy_relative_plus_constant']['bounds'][1][0]-1.7)<1e-5
        assert result['legacy_fit_length']['vertices']==result['legacy_fit_length_scaled']['vertices']
        assert result['asset_line_realized']['vertices']==32
        assert abs(result['asset_line_scaled']['bounds'][1][0]-3.4)<1e-5
        assert result['asset_line_instances']['vertices']==0 and result['asset_line_instances']['instance_count']==4
        assert all(result['seed_checks'].values())
        assert abs(result['manifold_plane_difference']['absolute_signed_volume']-2.2*.32*1.7/2)<1e-4
        result['assertions_passed'] = True
    return result


def render_case(case, output_path, view='front'):
    cases = ['mirror_welded','mirror_gap','array_line','array_circle','array_seeded',
             'boolean_index','boolean_transfer','boolean_cutter_visible']
    if case not in cases or view not in ['front','rear']:
        raise ValueError('Unknown diagnostic case/view')
    with ResearchScene() as r:
        scene = r.scene
        blue,orange = r.material('Surface',(.05,.2,.32)),r.material('Cut',(.65,.16,.025))
        parameters = {}
        if case.startswith('mirror'):
            subject = r.box('Half',(.8,.5,.9),blue,half=True,gap=.06 if case=='mirror_gap' else 0)
            add_mirror(subject)
            add_bevel(subject,.015)
            target = (0,0,.45)
        elif case.startswith('array'):
            subject = r.box('RepeatedPart',(.28,.18,.6),blue)
            add_bevel(subject)
            settings = {'Count':5,'Shape':'Line','Offset Method':'Offset','Translation':(.55,0,0),
                        'Realize Instances':False,'Randomize':False,'Merge':False}
            if case=='array_circle':
                settings.update({'Shape':'Circle','Count':8,'Radius':1.2,'Central Axis':'Z','Align Rotation':True})
            else:
                subject.location.x = -1.1
            if case=='array_seeded':
                settings.update({'Randomize':True,'Seed':7,'Randomize Offset':(.07,.05,0),
                                 'Randomize Rotation':(0,0,.2),'Exclude First':False,
                                 ('Randomize Scale','NodeSocketFloat'):.05})
            array = r.asset_array(subject,settings)
            parameters['array_settings'] = {str(k):v for k,v in settings.items()}
            target = (0,0,.3)
        else:
            subject = r.box('Wall',(2.2,.32,1.7),blue)
            cutter = r.cylinder('Cutter',orange)
            cutter.display_type = 'WIRE'
            cutter.hide_render = case!='boolean_cutter_visible'
            boolean = subject.modifiers.new('Window','BOOLEAN')
            boolean.solver,boolean.operation,boolean.object = 'EXACT','DIFFERENCE',cutter
            boolean.material_mode = 'INDEX' if case=='boolean_index' else 'TRANSFER'
            add_bevel(subject,.012)
            parameters.update(boolean_solver=boolean.solver,material_mode=boolean.material_mode,cutter_hide_render=cutter.hide_render,
                              cutter_display_type=cutter.display_type,cutter_segments=32)
            target = (0,0,.85)

        floor = r.material('Ground',(.18,.18,.18))
        r.mesh('Ground',[(-20,-20,0),(20,-20,0),(20,20,0),(-20,20,0)],[(0,1,2,3)],floor)
        world = r.data('worlds','World')
        world.use_nodes = True
        world.node_tree.nodes['Background'].inputs['Strength'].default_value = .1
        scene.world = world
        for name,position,power,size in [('Key',(-3,-4,5),650,3),('Fill',(3,1,4),350,2)]:
            light = r.data('lights',name,'AREA')
            light.energy,light.size,light.normalize = power,size,True
            lamp = r.obj(name,light)
            lamp.location = position
            lamp.rotation_euler = (Vector(target)-lamp.location).to_track_quat('-Z','Y').to_euler()
        camera = r.data('cameras','Camera')
        camera.lens,camera.sensor_width = 55,36
        camera_obj = r.obj('Camera',camera)
        camera_obj.location = (3,-5,3.5) if view=='front' else (-3,5,3.5)
        camera_obj.rotation_euler = (Vector(target)-camera_obj.location).to_track_quat('-Z','Y').to_euler()
        scene.camera = camera_obj
        scene.render.engine = 'CYCLES'
        scene.cycles.device,scene.cycles.samples,scene.cycles.seed = 'CPU',32,0
        scene.cycles.use_denoising = True
        scene.render.threads_mode,scene.render.threads = 'FIXED',4
        scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage = 480,400,100
        scene.render.image_settings.file_format,scene.render.filepath = 'PNG',output_path
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.exposure,scene.view_settings.gamma = 0,1
        parameters['evaluated_subject'],_ = r.snapshot(subject)
        bpy.ops.render.render(scene=scene.name,write_still=True)
        return {'case':case,'view':view,'image':output_path,'version':bpy.app.version_string,
                'engine':'CYCLES','device':'CPU','samples':32,'threads':4,'seed':0,
                'resolution':[480,400],'view_transform':'AgX','parameters':parameters,'production_preset':False}
