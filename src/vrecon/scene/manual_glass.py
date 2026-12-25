"""Original glass/transparent/volume diagnostics, Blender 5.2 manual study.

Temporary original geometry only. Settings are comparisons, not glass presets.
"""
import bpy
from mathutils import Vector
from vrecon.scene.manual_construction import ResearchScene
from vrecon.scene.manual_materials import sphere, graph_record


CASES = ['transparent_white','transparent_gray','glass_solid','glass_thinwall',
         'glass_rough','glass_absorption','glass_limited','pane_open','pane_thinwall','pane_solid']


def glass_material(r, case):
    mat = r.material('Transmission', (1,1,1))
    tree = mat.node_tree
    output = tree.nodes.get('Material Output')
    bsdf = tree.nodes.get('Principled BSDF')
    if case.startswith('transparent'):
        tree.nodes.remove(bsdf)
        node = tree.nodes.new('ShaderNodeBsdfTransparent')
        value = 1 if case=='transparent_white' else .65
        node.inputs['Color'].default_value = (value,value,value,1)
        tree.links.new(node.outputs['BSDF'],output.inputs['Surface'])
    else:
        bsdf.inputs['Transmission Weight'].default_value = 1
        bsdf.inputs['Metallic'].default_value = 0
        bsdf.inputs['IOR'].default_value = 1.5
        bsdf.inputs['Roughness'].default_value = .28 if case=='glass_rough' else 0
        bsdf.inputs['Thin Wall'].default_value = case in ['glass_thinwall','pane_thinwall']
        if case=='glass_absorption':
            absorption = tree.nodes.new('ShaderNodeVolumeAbsorption')
            absorption.inputs['Color'].default_value = (.15,.55,.8,1)
            absorption.inputs['Density'].default_value = 1.5
            tree.links.new(absorption.outputs['Volume'],output.inputs['Volume'])
    return mat


def pane(r, material, closed):
    if closed:
        return r.box('ClosedPane',(1.6,.12,1.6),material)
    return r.mesh('SingleInterface',[(-.8,0,0),(.8,0,0),(.8,0,1.6),(-.8,0,1.6)],[(0,1,2,3)],material)


def probe():
    result = {'version':bpy.app.version_string,'scope':'Geometry/interface and datablock checks; EEVEE appearance is not rendered'}
    with ResearchScene() as r:
        mat = glass_material(r,'glass_solid')
        for label,obj in [('open',pane(r,mat,False)),('solid',pane(r,mat,True)),('sphere',sphere(r,mat))]:
            result[label],_ = r.snapshot(obj)
        assert result['open']['boundary_edges']==4
        assert result['solid']['nonmanifold_edges']==0
        assert abs(result['solid']['absolute_signed_volume']-1.6*.12*1.6)<1e-5
        assert result['sphere']['nonmanifold_edges']==0
        output = mat.node_tree.nodes.get('Material Output')
        result['eevee_unlinked_thickness'] = {'is_linked':output.inputs['Thickness'].is_linked,
                                             'socket_default':output.inputs['Thickness'].default_value}
        zero = mat.node_tree.nodes.new('ShaderNodeValue')
        zero.outputs['Value'].default_value = 0
        mat.node_tree.links.new(zero.outputs['Value'],output.inputs['Thickness'])
        mat.thickness_mode = 'SLAB'
        mat.surface_render_method = 'DITHERED'
        mat.use_raytrace_refraction = True
        result['eevee_explicit_zero_thickness'] = {'is_linked':output.inputs['Thickness'].is_linked,
            'linked_value':zero.outputs['Value'].default_value,'thickness_mode':mat.thickness_mode,
            'surface_render_method':mat.surface_render_method,'use_raytrace_refraction':mat.use_raytrace_refraction,
            'render_validation':False}
        result['assertions_passed'] = True
    return result


def checker_backdrop(r):
    light = r.material('BoardLight',(.75,.75,.75))
    dark = r.material('BoardDark',(.045,.07,.095))
    vertices,faces = [],[]
    for z in range(10):
        for x in range(20):
            x0,z0 = -3+x*.3,z*.3
            base = len(vertices)
            vertices.extend([(x0,1.2,z0),(x0+.3,1.2,z0),(x0+.3,1.2,z0+.3),(x0,1.2,z0+.3)])
            faces.append((base,base+1,base+2,base+3))
    obj = r.mesh('Backdrop',vertices,faces,light)
    obj.data.materials.append(dark)
    for i,polygon in enumerate(obj.data.polygons):
        polygon.material_index = ((i//20)+(i%20))%2
    return obj


def render_case(case, output_path):
    if case not in CASES:
        raise ValueError(case)
    with ResearchScene() as r:
        scene, target = r.scene,(0,0,.8)
        mat = glass_material(r,case)
        subject = pane(r,mat,case=='pane_solid') if case.startswith('pane') else sphere(r,mat)
        parameters = {'geometry':'closed_0.12_pane' if case=='pane_solid' else 'single_quad' if case.startswith('pane') else 'closed_sphere_radius_0.65',
            'shader':'Transparent BSDF' if case.startswith('transparent') else 'Principled BSDF',
            'thin_wall':case in ['glass_thinwall','pane_thinwall'],
            'roughness':.28 if case=='glass_rough' else 0,
            'ior':None if case.startswith('transparent') else 1.5,
            'surface_color':[.65,.65,.65] if case=='transparent_gray' else [1,1,1],
            'absorption_color':[.15,.55,.8] if case=='glass_absorption' else None,
            'absorption_density':1.5 if case=='glass_absorption' else 0,
            'graph':graph_record(mat)}
        parameters['evaluated_subject'],_ = r.snapshot(subject)
        checker_backdrop(r)
        floor = r.material('Floor',(.18,.18,.18))
        r.mesh('Ground',[(-20,-20,0),(20,-20,0),(20,20,0),(-20,20,0)],[(0,1,2,3)],floor)
        world = r.data('worlds','World')
        world.use_nodes = True
        world.node_tree.nodes['Background'].inputs['Strength'].default_value = .1
        scene.world = world
        for name,position,power,size in [('Key',(-3,-4,5),650,3),('Fill',(3,-1,4),350,2)]:
            light = r.data('lights',name,'AREA')
            light.energy,light.size,light.normalize = power,size,True
            lamp = r.obj(name,light)
            lamp.location = position
            lamp.rotation_euler = (Vector(target)-lamp.location).to_track_quat('-Z','Y').to_euler()
        camera = r.data('cameras','Camera')
        camera.lens,camera.sensor_width = 55,36
        camera_obj = r.obj('Camera',camera)
        camera_obj.location = (2.6,-5,2.4)
        camera_obj.rotation_euler = (Vector(target)-camera_obj.location).to_track_quat('-Z','Y').to_euler()
        scene.camera = camera_obj
        scene.render.engine = 'CYCLES'
        scene.cycles.device,scene.cycles.samples,scene.cycles.seed = 'CPU',48,0
        scene.cycles.use_denoising = True
        scene.cycles.max_bounces = 12
        scene.cycles.diffuse_bounces,scene.cycles.glossy_bounces = 4,4
        scene.cycles.transmission_bounces = 0 if case=='glass_limited' else 8
        scene.cycles.transparent_max_bounces,scene.cycles.volume_bounces = 8,0
        scene.cycles.caustics_reflective = scene.cycles.caustics_refractive = False
        scene.cycles.sample_clamp_direct,scene.cycles.sample_clamp_indirect = 0,0
        scene.cycles.blur_glossy = 0
        parameters['light_paths'] = {name:getattr(scene.cycles,name) for name in ['max_bounces','diffuse_bounces','glossy_bounces',
            'transmission_bounces','transparent_max_bounces','volume_bounces','caustics_reflective','caustics_refractive',
            'sample_clamp_direct','sample_clamp_indirect','blur_glossy']}
        scene.render.threads_mode,scene.render.threads = 'FIXED',4
        scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage = 480,400,100
        scene.render.image_settings.file_format,scene.render.filepath = 'PNG',output_path
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.exposure,scene.view_settings.gamma = 0,1
        bpy.ops.render.render(scene=scene.name,write_still=True)
        return {'case':case,'image':output_path,'version':bpy.app.version_string,'parameters':parameters,
                'engine':'CYCLES','device':'CPU','samples':48,'threads':4,'seed':0,'resolution':[480,400],
                'view_transform':'AgX','production_preset':False}
