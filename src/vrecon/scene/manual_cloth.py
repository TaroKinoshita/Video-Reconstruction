"""Original sheen, diffuse-transmission and normal-data comparisons, Blender 5.2.

Analytic folds are a static diagnostic, not a Cloth simulation or woven fabric.
"""
import math
import bpy
import bmesh
from mathutils import Vector
from vrecon.scene.manual_construction import ResearchScene
from vrecon.scene.manual_materials import sphere, graph_record
from vrecon.scene.manual_glass import checker_backdrop


CASES = ['sheen_none','sheen_low','sheen_high','cloth_opaque','cloth_translucent','cloth_transparent',
         'normal_zero','normal_gl','normal_dx_wrong','normal_srgb_wrong','normal_uv_wrong']


class ImageScene(ResearchScene):
    def __init__(self):
        super().__init__()
        self.images = []

    def __exit__(self, kind, value, traceback):
        try:
            return super().__exit__(kind,value,traceback)
        finally:
            for image in self.images:
                if image.users:
                    raise RuntimeError('Research image still has users: '+image.name)
                bpy.data.images.remove(image)

    def load_image(self,path):
        image = bpy.data.images.load(path,check_existing=False)
        image.name = 'ManualResearch_NormalFixture'
        self.images.append(image)
        return image


def folded_sheet(r, material):
    verts,faces = [],[]
    nx,nz = 40,24
    for iz in range(nz+1):
        z = 1.8*iz/nz+.02
        for ix in range(nx+1):
            x = -1+2*ix/nx
            y = .11*(1+.15*z)*math.sin(4*math.pi*x+.15*z)
            verts.append((x,y,z))
    for iz in range(nz):
        for ix in range(nx):
            a = iz*(nx+1)+ix
            faces.append((a,a+1,a+nx+2,a+nx+1))
    obj = r.mesh('StaticFoldedSheet',verts,faces,material)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def normal_specimen(r,case,image_path):
    mat = r.material('NormalData',(.22,.15,.07))
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = .3
    obj = r.mesh('UVPlate',[(-1,-.8,.12),(1,-.8,.12),(1,.8,.12),(-1,.8,.12)],[(0,1,2,3)],mat)
    primary = obj.data.uv_layers.new(name='SurfaceUV')
    rotated = obj.data.uv_layers.new(name='RotatedTangents')
    primary.active_render = True
    for i,(u,v) in enumerate([(0,0),(1,0),(1,1),(0,1)]):
        primary.data[i].uv = (u,v)
        rotated.data[i].uv = (1-v,u)
    image = r.load_image(image_path)
    image.colorspace_settings.name = 'sRGB' if case=='normal_srgb_wrong' else 'Non-Color'
    tex = mat.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image,tex.interpolation,tex.extension = image,'Linear','REPEAT'
    uv = mat.node_tree.nodes.new('ShaderNodeUVMap')
    uv.uv_map = 'SurfaceUV'
    normal = mat.node_tree.nodes.new('ShaderNodeNormalMap')
    normal.space,normal.convention,normal.base = 'TANGENT','DIRECTX' if case=='normal_dx_wrong' else 'OPENGL','DISPLACED'
    normal.uv_map = 'RotatedTangents' if case=='normal_uv_wrong' else 'SurfaceUV'
    normal.inputs['Strength'].default_value = 0 if case=='normal_zero' else 1
    mat.node_tree.links.new(uv.outputs['UV'],tex.inputs['Vector'])
    mat.node_tree.links.new(tex.outputs['Color'],normal.inputs['Color'])
    mat.node_tree.links.new(normal.outputs['Normal'],bsdf.inputs['Normal'])
    settings = {'color_space':image.colorspace_settings.name,'convention':normal.convention,
        'image_uv':uv.uv_map,'tangent_uv':normal.uv_map,'strength':normal.inputs['Strength'].default_value,
        'normal_space':normal.space,'base':normal.base,'interpolation':tex.interpolation,
        'image_size':list(image.size),'geometry':'unchanged open quad; no displacement or actual relief'}
    return obj,mat,settings


def probe(image_path):
    result = {'version':bpy.app.version_string,'scope':'Same geometry/UV and image interpretation state; no full tangent reconstruction or numeric shader evaluation'}
    with ImageScene() as r:
        for case in ['normal_zero','normal_gl','normal_dx_wrong','normal_srgb_wrong','normal_uv_wrong']:
            obj,mat,settings = normal_specimen(r,case,image_path)
            settings['evaluated_subject'],_ = r.snapshot(obj)
            result[case] = settings
        assert all(result[c]['evaluated_subject']['vertices']==4 and result[c]['evaluated_subject']['faces']==1
                   for c in ['normal_zero','normal_gl','normal_dx_wrong','normal_srgb_wrong','normal_uv_wrong'])
        assert result['normal_gl']['image_uv']==result['normal_gl']['tangent_uv']
        assert result['normal_uv_wrong']['image_uv']!=result['normal_uv_wrong']['tangent_uv']
        assert result['normal_srgb_wrong']['color_space']=='sRGB'
        result['assertions_passed'] = True
    return result


def render_case(case, output_path, image_path):
    if case not in CASES:
        raise ValueError(case)
    with ImageScene() as r:
        scene, target = r.scene,(0,0,.65)
        parameters = {}
        if case.startswith('normal'):
            obj,mat,parameters = normal_specimen(r,case,image_path)
            target = (0,0,.12)
        else:
            mat = r.material('FabricBase',(.12,.025,.045))
            bsdf = mat.node_tree.nodes.get('Principled BSDF')
            bsdf.inputs['Roughness'].default_value = .7
            if case.startswith('sheen'):
                weight = 0 if case=='sheen_none' else 1
                roughness = .3 if case=='sheen_low' else .8
                bsdf.inputs['Sheen Weight'].default_value = weight
                bsdf.inputs['Sheen Roughness'].default_value = roughness
                bsdf.inputs['Sheen Tint'].default_value = (.65,.16,.22,1)
                obj = sphere(r,mat)
                parameters.update(sheen_weight=weight,sheen_roughness=roughness,sheen_tint=[.65,.16,.22],
                                  base_roughness=.7,geometry='smooth sphere; no generated fibers')
            else:
                if case=='cloth_translucent':
                    trans = mat.node_tree.nodes.new('ShaderNodeBsdfTranslucent')
                    trans.inputs['Color'].default_value = (.65,.35,.23,1)
                    mix = mat.node_tree.nodes.new('ShaderNodeMixShader')
                    mix.inputs[0].default_value = .65
                    mat.node_tree.links.new(bsdf.outputs['BSDF'],mix.inputs[1])
                    mat.node_tree.links.new(trans.outputs['BSDF'],mix.inputs[2])
                    mat.node_tree.links.new(mix.outputs['Shader'],mat.node_tree.nodes.get('Material Output').inputs['Surface'])
                elif case=='cloth_transparent':
                    trans = mat.node_tree.nodes.new('ShaderNodeBsdfTransparent')
                    trans.inputs['Color'].default_value = (1,1,1,1)
                    mat.node_tree.links.new(trans.outputs['BSDF'],mat.node_tree.nodes.get('Material Output').inputs['Surface'])
                obj = folded_sheet(r,mat)
                checker_backdrop(r)
                target = (0,0,.9)
                parameters.update(geometry='static analytic open folded sheet; not Cloth simulation',
                    mix_translucent=.65 if case=='cloth_translucent' else 0,
                    transparent=case=='cloth_transparent',backlit=True)
        parameters['graph'] = graph_record(mat)
        parameters['evaluated_subject'],_ = r.snapshot(obj)
        floor = r.material('Floor',(.18,.18,.18))
        r.mesh('Ground',[(-20,-20,0),(20,-20,0),(20,20,0),(-20,20,0)],[(0,1,2,3)],floor)
        world = r.data('worlds','World')
        world.use_nodes = True
        world.node_tree.nodes['Background'].inputs['Strength'].default_value = .08
        scene.world = world
        lights = [('Back',(0,.8,2.4),700,1.3),('Front',(1,-3,3),80,2)] if case.startswith('cloth') else [('Key',(-3,-4,5),650,3),('Fill',(3,1,4),350,2)]
        for name,position,power,size in lights:
            light = r.data('lights',name,'AREA')
            light.energy,light.size,light.normalize = power,size,True
            lamp = r.obj(name,light)
            lamp.location = position
            lamp.rotation_euler = (Vector(target)-lamp.location).to_track_quat('-Z','Y').to_euler()
        camera = r.data('cameras','Camera')
        camera.lens,camera.sensor_width = 55,36
        camera_obj = r.obj('Camera',camera)
        camera_obj.location = (2.6,-4,3.8) if case.startswith('normal') else (2.6,-5,2.4) if case.startswith('cloth') else (3,-5,3.5)
        camera_obj.rotation_euler = (Vector(target)-camera_obj.location).to_track_quat('-Z','Y').to_euler()
        scene.camera = camera_obj
        scene.render.engine = 'CYCLES'
        scene.cycles.device,scene.cycles.samples,scene.cycles.seed = 'CPU',32,0
        scene.cycles.use_denoising = True
        scene.cycles.max_bounces,scene.cycles.transmission_bounces,scene.cycles.transparent_max_bounces = 12,8,8
        scene.cycles.diffuse_bounces,scene.cycles.glossy_bounces,scene.cycles.volume_bounces = 4,4,0
        scene.cycles.caustics_reflective = scene.cycles.caustics_refractive = False
        scene.cycles.sample_clamp_direct,scene.cycles.sample_clamp_indirect,scene.cycles.blur_glossy = 0,0,0
        parameters['light_paths'] = {name:getattr(scene.cycles,name) for name in ['max_bounces','diffuse_bounces','glossy_bounces',
            'transmission_bounces','transparent_max_bounces','volume_bounces','caustics_reflective','caustics_refractive',
            'sample_clamp_direct','sample_clamp_indirect','blur_glossy']}
        parameters['lights'] = lights
        scene.render.threads_mode,scene.render.threads = 'FIXED',4
        scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage = 480,400,100
        scene.render.image_settings.file_format,scene.render.filepath = 'PNG',output_path
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.exposure,scene.view_settings.gamma = 0,1
        bpy.ops.render.render(scene=scene.name,write_still=True)
        return {'case':case,'image':output_path,'version':bpy.app.version_string,'parameters':parameters,
                'engine':'CYCLES','device':'CPU','samples':32,'threads':4,'seed':0,'resolution':[480,400],
                'view_transform':'AgX','production_preset':False}
