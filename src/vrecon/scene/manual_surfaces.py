"""Original, temporary surface diagnostics for the offline Blender 5.2 study.

Run inside Blender. Diagnostic settings are not production presets.
The base ResearchScene is preserved independently for provenance.
"""
import math
import bpy
import bmesh
from mathutils import Vector
from vrecon.scene.manual_construction import ResearchScene, ASSET_PATH


class SurfaceScene(ResearchScene):
    def __init__(self):
        super().__init__()
        self.scene.name = 'ManualResearch_Surfaces'
        self.owned.update(curves=[], textures=[])

    def __exit__(self, kind, value, traceback):
        for obj in self.owned['objects']:
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.scenes.remove(self.scene)
        for category in ['meshes', 'curves', 'textures', 'materials', 'lights', 'cameras', 'worlds']:
            for block in self.owned[category]:
                if block.users == 0:
                    getattr(bpy.data, category).remove(block)
        names = set(g.name for g in bpy.data.node_groups) - self.before_groups
        for name in names:
            bpy.data.node_groups[name].use_fake_user = False
        for attempt in range(len(names) + 1):
            for name in list(names):
                if name in bpy.data.node_groups and bpy.data.node_groups[name].users == 0:
                    bpy.data.node_groups.remove(bpy.data.node_groups[name])
                    names.remove(name)
        assert not names, sorted(names)
        assert bpy.context.scene == self.original_scene and bpy.data.filepath == self.original_file

    def edges(self, name, points, edges):
        mesh = self.data('meshes', name)
        mesh.from_pydata(points, edges, [])
        mesh.update()
        return self.obj(name, mesh)

    def supported_box(self, material=None):
        axes = [[-.7, -.62, .62, .7], [-.45, -.37, .37, .45], [0, .08, .72, .8]]
        vertices, faces, lookup = [], [], {}
        def index(point):
            key = tuple(point)
            if key not in lookup:
                lookup[key] = len(vertices)
                vertices.append(key)
            return lookup[key]
        for axis in range(3):
            u, v = (axis + 1) % 3, (axis + 2) % 3
            for side in [0, 3]:
                for i in range(3):
                    for j in range(3):
                        face = []
                        for a, b in [(i,j), (i+1,j), (i+1,j+1), (i,j+1)]:
                            p = [0,0,0]
                            p[axis], p[u], p[v] = axes[axis][side], axes[u][a], axes[v][b]
                            face.append(index(p))
                        faces.append(face if side else list(reversed(face)))
        return self.mesh('SupportedBox', vertices, faces, material)

    def tube(self, obj):
        with bpy.data.libraries.load(ASSET_PATH, link=False, assets_only=True) as (source, target):
            target.node_groups = ['Curve to Tube']
        group = target.node_groups[0]
        if group is None:
            raise RuntimeError('Installed Curve to Tube asset missing')
        mod = obj.modifiers.new('OfficialTubeAsset', 'NODES')
        mod.node_group = group
        for name, value in {'Scale':.08, 'Profile Mode':'Round', 'Profile Resolution':16,
                            'Resample':True, 'Resample Mode':'Count', 'Resample Count':32,
                            'Caps':True, 'Caps Type':'Flat'}.items():
            self.set_input(mod, name, value)
        return mod

    def curve(self, curved=False):
        curve = self.data('curves', 'Path', 'CURVE')
        curve.dimensions, curve.resolution_u, curve.render_resolution_u = '3D', 12, 12
        curve.fill_mode, curve.bevel_mode = 'FULL', 'ROUND'
        spline = curve.splines.new('BEZIER' if curved else 'POLY')
        points = [(-1,0,.15),(-.35,.2,.9),(.4,-.1,.8),(1,.1,.15)] if curved else [(0,0,.2),(0,0,1.4)]
        if curved:
            spline.bezier_points.add(len(points)-1)
            for point, co in zip(spline.bezier_points, points):
                point.co, point.radius = co, 1
                point.handle_left_type = point.handle_right_type = 'AUTO'
        else:
            spline.points.add(len(points)-1)
            for point, co in zip(spline.points, points):
                point.co, point.radius = (*co,1), 1
        return self.obj('Path', curve)


def subdiv(obj, mode='CATMULL_CLARK', level=2):
    mod = obj.modifiers.new('DensityOrShape', 'SUBSURF')
    mod.subdivision_type, mod.levels, mod.render_levels = mode, level, level
    return mod


def displaced(r, order, material=None):
    obj = r.mesh('SampledSlab', [(-.85,-.65,0),(.85,-.65,0),(.85,.65,0),(-.85,.65,0)], [(0,1,2,3)], material)
    texture = r.data('textures', 'CloudField', 'CLOUDS')
    texture.noise_scale, texture.noise_depth = .4, 2
    if order == 'before':
        subdiv(obj, 'SIMPLE', 5)
    mod = obj.modifiers.new('SampleHeight', 'DISPLACE')
    mod.texture, mod.texture_coords, mod.direction = texture, 'LOCAL', 'Z'
    mod.strength, mod.mid_level = .3, .5
    if order == 'after':
        subdiv(obj, 'SIMPLE', 5)
    return obj


def lathe(r, steps):
    profile = [(0,0),(.35,0),(.42,.08),(.38,.3),(.23,.7),(.22,.95),(.30,1.1),
               (.25,1.1),(.17,.95),(.18,.7),(.33,.3),(.37,.08),(0,.08)]
    obj = r.edges('VesselProfile', [(radius,0,z) for radius,z in profile], [(i,i+1) for i in range(len(profile)-1)])
    mod = obj.modifiers.new('Revolve', 'SCREW')
    mod.axis, mod.angle, mod.screw_offset, mod.iterations = 'Z', 2*math.pi, 0, 1
    mod.steps = mod.render_steps = steps
    mod.use_merge_vertices, mod.merge_threshold = True, .0001
    mod.use_normal_calculate, mod.use_smooth_shade = True, True
    return obj, mod


def branch(r):
    obj = r.edges('BranchSkeleton', [(0,0,.1),(0,0,.5),(0,0,.9),(-.45,0,1.2),(.5,0,1.25),
                                    (-.6,.1,1.65),(.65,-.1,1.65),(0,0,1.55)],
                  [(0,1),(1,2),(2,3),(2,4),(3,5),(4,6),(2,7)])
    mod = obj.modifiers.new('Skin', 'SKIN')
    for i, radius in enumerate([.18,.14,.12,.08,.09,.045,.05,.04]):
        vertex = obj.data.skin_vertices[0].data[i]
        vertex.radius, vertex.use_root = (radius,radius), i == 0
    return obj, mod


def probe():
    result = {'version':bpy.app.version_string, 'scope':'Small controlled cases; evaluated viewport geometry, not render-engine displacement'}
    with SurfaceScene() as r:
        for case in ['simple','rounded','supported']:
            obj = r.supported_box() if case=='supported' else r.box(case,(1.4,.9,.8))
            subdiv(obj, 'SIMPLE' if case=='simple' else 'CATMULL_CLARK')
            result['subdiv_'+case],_ = r.snapshot(obj)
        obj = r.mesh('WhiteDefault',[(0,0,0),(1,0,0),(1,1,0),(0,1,0)],[(0,1,2,3)])
        mod = obj.modifiers.new('NoTexture', 'DISPLACE')
        mod.direction, mod.strength, mod.mid_level = 'Z', .4, .5
        result['displace_no_texture'],_ = r.snapshot(obj)
        mod.mid_level = 1
        result['displace_mid_one'],_ = r.snapshot(obj)
        mod.mid_level, mod.strength = .5, -.4
        result['displace_negative'],_ = r.snapshot(obj)
        mod.strength = .4
        group = obj.vertex_groups.new(name='Mask')
        group.add([0,1],1,'REPLACE')
        mod.vertex_group = group.name
        result['displace_mask_before_rename'],_ = r.snapshot(obj)
        group.name = 'RenamedMask'
        result['renamed_vertex_group'] = {'group':group.name,'modifier_reference':mod.vertex_group}
        result['displace_mask'],_ = r.snapshot(obj)
        mod.vertex_group = group.name
        result['displace_mask_repaired'],_ = r.snapshot(obj)
        for order in ['coarse','before','after']:
            result['displace_'+order],_ = r.snapshot(displaced(r,order))
        obj, mod = lathe(r, 48)
        result['screw_merged'],_ = r.snapshot(obj)
        mod.use_merge_vertices = False
        result['screw_unmerged'],_ = r.snapshot(obj)
        obj, mod = branch(r)
        result['skin_raw'],_ = r.snapshot(obj)
        radii = [list(v.radius) for v in obj.data.skin_vertices[0].data]
        obj.modifiers.remove(mod)
        result['skin_after_remove'] = {'layers':len(obj.data.skin_vertices),
                                      'radii_retained':bool(obj.data.skin_vertices) and radii==[list(v.radius) for v in obj.data.skin_vertices[0].data]}
        mod = obj.modifiers.new('SkinAgain','SKIN')
        result['skin_readd_radii_retained'] = radii==[list(v.radius) for v in obj.data.skin_vertices[0].data]
        for i, vertex in enumerate(obj.data.skin_vertices[0].data):
            vertex.radius, vertex.use_root = radii[i], i==0
        subdiv(obj)
        result['skin_subdiv'],_ = r.snapshot(obj)
        obj = r.edges('OffAxisChain',[(.5,0,0),(.5,0,1)],[(0,1)])
        mod = obj.modifiers.new('SkinSymmetry','SKIN')
        mod.use_x_symmetry = True
        for i,v in enumerate(obj.data.skin_vertices[0].data):
            v.radius, v.use_root = (.05,.05), i==0
        result['skin_symmetry_not_mirror'],_ = r.snapshot(obj)
        obj = r.curve()
        obj.data.bevel_depth, obj.data.bevel_resolution, obj.data.use_fill_caps = .08, 3, False
        result['curve_open'],_ = r.snapshot(obj)
        obj.data.use_fill_caps = True
        result['curve_capped'],_ = r.snapshot(obj)
        with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
            evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = evaluated.to_mesh()
            bm = bmesh.new()
            try:
                bm.from_mesh(mesh)
                bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.00001)
                result['curve_caps_after_diagnostic_weld'] = {
                    'vertices':len(bm.verts),'boundary_edges':sum(e.is_boundary for e in bm.edges),
                    'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges)}
            finally:
                bm.free()
                evaluated.to_mesh_clear()
        for point in obj.data.splines[0].points:
            point.radius = 2
        result['curve_radius_two'],_ = r.snapshot(obj)
        obj = r.curve()
        mod = r.tube(obj)
        result['tube_asset'],_ = r.snapshot(obj)
        r.set_input(mod,'Caps',False)
        result['tube_asset_uncapped'],_ = r.snapshot(obj)
        assert abs(result['displace_no_texture']['bounds'][0][2]-.2)<1e-5
        assert result['displace_mid_one']['bounds'][0][2]==0
        assert abs(result['displace_negative']['bounds'][0][2]+.2)<1e-5
        assert result['displace_before']['vertices']==result['displace_after']['vertices']==1089
        assert result['skin_symmetry_not_mirror']['bounds'][0][0]>0
        assert result['curve_open']['boundary_edges']>0 and result['curve_capped']['faces']>result['curve_open']['faces']
        assert result['curve_caps_after_diagnostic_weld']['nonmanifold_edges']==0
        assert result['tube_asset']['boundary_edges']==0 and result['tube_asset_uncapped']['boundary_edges']>0
        result['assertions_passed'] = True
    return result


CASES = ['subdiv_simple','subdiv_rounded','subdiv_supported','displace_coarse','displace_before','displace_after',
         'screw_8','screw_48','skin_raw','skin_subdiv','curve_low','curve_high','tube_asset']


def render_case(case, output_path):
    if case not in CASES:
        raise ValueError(case)
    with SurfaceScene() as r:
        scene, target = r.scene, (0,0,.5)
        mat = r.material('Surface',(.06,.23,.32))
        if case.startswith('subdiv'):
            obj = r.supported_box(mat) if case.endswith('supported') else r.box('Box',(1.4,.9,.8),mat)
            subdiv(obj,'SIMPLE' if case.endswith('simple') else 'CATMULL_CLARK')
        elif case.startswith('displace'):
            obj = displaced(r,case.split('_')[1],mat)
            solid = obj.modifiers.new('SlabThickness','SOLIDIFY')
            solid.thickness,solid.offset = .1,-1
            target = (0,0,.12)
        elif case.startswith('screw'):
            obj, mod = lathe(r,int(case.split('_')[1]))
            obj.data.materials.append(mat)
        elif case.startswith('skin'):
            obj, mod = branch(r)
            obj.data.materials.append(mat)
            if case.endswith('subdiv'):
                subdiv(obj)
            target = (0,0,.8)
        else:
            obj = r.curve(curved=True)
            obj.data.materials.append(mat)
            if case=='tube_asset':
                r.tube(obj)
            else:
                obj.data.bevel_depth, obj.data.bevel_resolution = .08, 0 if case=='curve_low' else 3
                obj.data.use_fill_caps = True
        before,_ = r.snapshot(obj)
        # Presentation only: rest each independently sampled specimen on the floor.
        obj.location.z -= before['bounds'][0][2]
        parameters = {'evaluated_subject_before_placement':before,'presentation_z_offset':obj.location.z,
                      'modifiers':[{'name':m.name,'type':m.type} for m in obj.modifiers]}
        parameters['evaluated_subject'],_ = r.snapshot(obj)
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
        camera_obj.location = (3,-5,3.5)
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
        bpy.ops.render.render(scene=scene.name,write_still=True)
        return {'case':case,'image':output_path,'version':bpy.app.version_string,'parameters':parameters,
                'engine':'CYCLES','device':'CPU','samples':32,'threads':4,'seed':0,'resolution':[480,400],
                'view_transform':'AgX','production_preset':False}
