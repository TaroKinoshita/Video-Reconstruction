"""Original controlled material comparisons for Blender 5.2 manual research.

No film images, imported props or production material presets are used.
"""
import math
import bpy
import bmesh
from mathutils import Vector
from vrecon.scene.manual_construction import ResearchScene


CASES = ['coord_generated', 'coord_object', 'tile_regular', 'stone_irregular',
         'metal_smooth', 'metal_rough', 'dielectric_gray', 'coat_roughbase',
         'object_colors', 'object_random']


def graph_record(material):
    # Preserve socket identifiers and indices: display labels are not unique.
    tree = material.node_tree
    return {'nodes':[{'name':n.name,'type':n.bl_idname} for n in tree.nodes],
            'links':[{'from_node':l.from_node.name,'from_socket':l.from_socket.identifier,
                      'from_index':list(l.from_node.outputs).index(l.from_socket),
                      'to_node':l.to_node.name,'to_socket':l.to_socket.identifier,
                      'to_index':list(l.to_node.inputs).index(l.to_socket)} for l in tree.links]}


def cell_material(r, coordinates='Object', randomness=1, bump=True):
    mat = r.material('Cells',(.3,.3,.3))
    tree = mat.node_tree
    bsdf = tree.nodes.get('Principled BSDF')
    coord = tree.nodes.new('ShaderNodeTexCoord')
    offset = tree.nodes.new('ShaderNodeVectorMath')
    offset.operation = 'ADD'
    offset.inputs[1].default_value = (.137,.293,.419)
    tree.links.new(coord.outputs[coordinates],offset.inputs[0])
    vor = tree.nodes.new('ShaderNodeTexVoronoi')
    vor.voronoi_dimensions,vor.feature,vor.distance = '2D','DISTANCE_TO_EDGE','EUCLIDEAN'
    vor.inputs['Scale'].default_value = 4
    vor.inputs['Detail'].default_value = 0
    vor.inputs['Randomness'].default_value = randomness
    tree.links.new(offset.outputs['Vector'],vor.inputs['Vector'])
    ramp = tree.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'LINEAR'
    a,b = ramp.color_ramp.elements
    a.position,a.color = .035,(.025,.022,.018,1)
    b.position,b.color = .07,(.42,.3,.18,1)
    tree.links.new(vor.outputs['Distance'],ramp.inputs['Factor'])
    tree.links.new(ramp.outputs['Color'],bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = .58
    if bump:
        height = tree.nodes.new('ShaderNodeMapRange')
        height.inputs['From Min'].default_value = .035
        height.inputs['From Max'].default_value = .07
        height.clamp = True
        tree.links.new(vor.outputs['Distance'],height.inputs['Value'])
        relief = tree.nodes.new('ShaderNodeBump')
        relief.inputs['Strength'].default_value = .45
        relief.inputs['Distance'].default_value = .02
        tree.links.new(height.outputs['Result'],relief.inputs['Height'])
        tree.links.new(relief.outputs['Normal'],bsdf.inputs['Normal'])
    return mat


def sphere(r, material):
    mesh = r.data('meshes','Sphere')
    bm = bmesh.new()
    try:
        bmesh.ops.create_uvsphere(bm,u_segments=64,v_segments=32,radius=.65)
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.materials.append(material)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    obj = r.obj('Sphere',mesh)
    obj.location.z = .65
    return obj


def probe():
    result = {'version':bpy.app.version_string,'scope':'RNA/socket and representation checks; shader values require renderer evaluation'}
    with ResearchScene() as r:
        mat = cell_material(r)
        tree = mat.node_tree
        vor = next(n for n in tree.nodes if n.bl_idname=='ShaderNodeTexVoronoi')
        result['voronoi_modes'] = {}
        for feature in ['F1','F2','SMOOTH_F1','DISTANCE_TO_EDGE','N_SPHERE_RADIUS']:
            vor.feature = feature
            result['voronoi_modes'][feature] = {
                'enabled_inputs':[s.name for s in vor.inputs if s.enabled],
                'enabled_outputs':[s.name for s in vor.outputs if s.enabled]}
        white = tree.nodes.new('ShaderNodeTexWhiteNoise')
        result['white_noise_dimensions'] = {}
        for dimension in ['1D','2D','3D','4D']:
            white.noise_dimensions = dimension
            result['white_noise_dimensions'][dimension] = [s.name for s in white.inputs if s.enabled]
        vm = tree.nodes.new('ShaderNodeVectorMath')
        result['vector_math_operations'] = {}
        for operation in ['ADD','SCALE','DOT_PRODUCT','SNAP','ABSOLUTE','NORMALIZE']:
            vm.operation = operation
            result['vector_math_operations'][operation] = {
                'inputs':[{'name':s.name,'id':s.identifier,'enabled':s.enabled} for s in vm.inputs],
                'outputs':[{'name':s.name,'enabled':s.enabled} for s in vm.outputs]}
        obj = r.box('LinkedA',material=mat)
        linked = r.obj('LinkedB',obj.data)
        obj.color,linked.color = (.4,.1,.03,1),(.03,.15,.4,1)
        result['object_color_representation'] = {'separate_objects':obj!=linked,'same_mesh':obj.data==linked.data,
            'same_material':obj.data.materials[0]==linked.data.materials[0],
            'colors':[list(obj.color),list(linked.color)]}
        # Two explicit per-loop maps: render-active UV is deliberately not the named one.
        uv_a = obj.data.uv_layers.new(name='LayoutA')
        uv_b = obj.data.uv_layers.new(name='LayoutB')
        uv_a.active_render = True
        uvnode = tree.nodes.new('ShaderNodeUVMap')
        uvnode.uv_map = 'LayoutB'
        result['uv_named_map'] = {'render_active':[u.name for u in obj.data.uv_layers if u.active_render],
                                 'explicit_node_name':uvnode.uv_map,'missing_name_runtime':'not tested'}
        result['assertions_passed'] = (result['object_color_representation']['separate_objects']
            and result['object_color_representation']['same_mesh'] and uvnode.uv_map!=uv_a.name)
        assert result['assertions_passed']
    return result


def render_case(case, output_path):
    if case not in CASES:
        raise ValueError(case)
    with ResearchScene() as r:
        scene, target = r.scene, (0,0,.4)
        objects, parameters = [], {}
        if case.startswith('coord'):
            source = 'Generated' if case.endswith('generated') else 'Object'
            mat = cell_material(r,source,0,False)
            for name,size,x in [('Small',(.7,.9,.12),-1.0),('Wide',(1.4,.9,.12),.45)]:
                obj = r.box(name,size,mat)
                obj.location.x = x
                objects.append(obj)
            target = (-.1,0,.05)
            parameters.update(coordinates=source,dimensions=[[.7,.9,.12],[1.4,.9,.12]],scale=4,
                              randomness=0,offset=[.137,.293,.419],bump=False)
        elif case in ['tile_regular','stone_irregular']:
            randomness = 0 if case=='tile_regular' else 1
            mat = cell_material(r,randomness=randomness)
            objects = [r.box('ContinuousSlab',(1.8,1.3,.12),mat)]
            target = (0,0,.05)
            parameters.update(coordinates='Object',dimensions=[1.8,1.3,.12],scale=4,randomness=randomness,
                              ramp_thresholds=[.035,.07],bump_strength=.45,bump_distance=.02,
                              geometry_scope='One continuous slab, not separately editable tiles or displaced grout')
        elif case.startswith('object'):
            mat = r.material('Shared',(.2,.2,.2))
            tree = mat.node_tree
            info = tree.nodes.new('ShaderNodeObjectInfo')
            bsdf = tree.nodes.get('Principled BSDF')
            if case=='object_colors':
                tree.links.new(info.outputs['Color'],bsdf.inputs['Base Color'])
            else:
                ramp = tree.nodes.new('ShaderNodeValToRGB')
                ramp.color_ramp.elements[0].color = (.035,.08,.15,1)
                ramp.color_ramp.elements[1].color = (.55,.27,.055,1)
                tree.links.new(info.outputs['Random'],ramp.inputs['Factor'])
                tree.links.new(ramp.outputs['Color'],bsdf.inputs['Base Color'])
            first = r.box('Linked0',(.38,.45,.6),mat)
            objects = [first]+[r.obj('Linked'+str(i),first.data) for i in range(1,5)]
            for i,obj in enumerate(objects):
                obj.location.x = (i-2)*.5
                obj.color = (.055+.11*i,.09+.025*i,.25-.04*i,1)
            parameters.update(shared_mesh=True,shared_material=True,separate_editable_objects=5,
                              object_colors=[list(o.color) for o in objects],random_persistence='not tested across renaming/rebuilds')
        else:
            mat = r.material('LobeComparison',(.35,.35,.35))
            bsdf = mat.node_tree.nodes.get('Principled BSDF')
            metallic = 1 if case.startswith('metal') else 0
            roughness = .12 if case=='metal_smooth' else .65
            bsdf.inputs['Metallic'].default_value = metallic
            bsdf.inputs['Roughness'].default_value = roughness
            if case=='coat_roughbase':
                bsdf.inputs['Coat Weight'].default_value = 1
                bsdf.inputs['Coat Roughness'].default_value = .06
            objects = [sphere(r,mat)]
            target = (0,0,.65)
            parameters.update(base_color=[.35,.35,.35],metallic=metallic,roughness=roughness,
                              coat_weight=1 if case=='coat_roughbase' else 0,coat_roughness=.06 if case=='coat_roughbase' else .03)
        parameters['graph'] = graph_record(mat)
        parameters['evaluated_subjects'] = [r.snapshot(obj)[0] for obj in objects]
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
        camera_obj.location = (3,-5,4) if case.startswith('coord') or case in ['tile_regular','stone_irregular'] else (3,-5,3.5)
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
