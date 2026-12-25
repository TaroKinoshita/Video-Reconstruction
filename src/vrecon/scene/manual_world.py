"""Original World/sky/importance-sampling diagnostics, Blender 5.2.

Uses one synthetic linear EXR, never an external HDRI or film image.
"""
import math
import bpy
from mathutils import Vector
from vrecon.scene.manual_construction import ResearchScene
from vrecon.scene.manual_cloth import ImageScene
from vrecon.scene.manual_materials import sphere, graph_record


CASES = ['env_base','env_rotated','camera_background','env_strength2','world_no_shadow',
         'sky_low','sky_high','sampling_none','sampling_manual']


def configure(r):
    s = r.scene
    s.render.engine = 'CYCLES'
    s.cycles.device,s.cycles.samples,s.cycles.seed = 'CPU',64,0
    s.cycles.use_adaptive_sampling = False
    s.cycles.use_denoising,s.cycles.denoising_use_gpu = True,False
    s.cycles.denoiser,s.cycles.denoising_input_passes,s.cycles.denoising_prefilter = 'OPENIMAGEDENOISE','RGB_ALBEDO_NORMAL','ACCURATE'
    s.cycles.max_bounces,s.cycles.diffuse_bounces,s.cycles.glossy_bounces = 8,4,4
    s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
    s.cycles.sample_clamp_direct,s.cycles.sample_clamp_indirect,s.cycles.blur_glossy = 0,0,0
    s.cycles.use_light_tree = True
    s.render.threads_mode,s.render.threads = 'FIXED',4
    s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage = 480,400,100
    s.render.image_settings.file_format,s.render.image_settings.color_mode,s.render.image_settings.color_depth = 'PNG','RGBA','8'
    s.view_settings.view_transform,s.view_settings.look = 'AgX','None'
    s.view_settings.exposure,s.view_settings.gamma = 0,1
    s.view_settings.use_curve_mapping = s.view_settings.use_white_balance = False
    s.display_settings.display_device = 'sRGB'


def make_fixture(path):
    with ImageScene() as r:
        configure(r)
        image = bpy.data.images.new('ManualResearch_Environment',width=128,height=64,float_buffer=True,alpha=True)
        r.images.append(image)
        image.colorspace_settings.name = 'Linear Rec.709'
        pixels = []
        for y in range(64):
            for x in range(128):
                pixels.extend((18,12,6,1) if 22<=x<34 and 43<=y<55 else (.05,.07,.1,1))
        image.pixels.foreach_set(pixels)
        image.update()
        r.scene.render.image_settings.file_format,r.scene.render.image_settings.color_depth = 'OPEN_EXR','32'
        image.save_render(path,scene=r.scene)
        check = r.load_image(path)
        samples = {str((x,y)):list(check.pixels[4*(y*128+x):4*(y*128+x)+4]) for x,y in [(0,0),(26,48)]}
        assert abs(samples[str((26,48))][0]-18)<1e-5
        assert abs(samples[str((0,0))][0]-.05)<1e-5
        return {'path':path,'size':[128,64],'space':image.colorspace_settings.name,'format':'32-bit linear EXR',
            'background_rgb':[.05,.07,.1],'patch_rgb':[18,12,6],'patch_pixels_half_open':[[22,43],[34,55]],
            'pixel_origin':'bottom left','reloaded_samples':samples,'source':'Original synthetic fixture, no real environment or calibration'}


def environment(r,case,fixture_path):
    world = r.data('worlds','World')
    world.use_nodes = True
    tree = world.node_tree
    bg,out = tree.nodes.get('Background'),tree.nodes.get('World Output')
    params = {}
    if case.startswith('sky'):
        sky = tree.nodes.new('ShaderNodeTexSky')
        sky.sky_type,sky.sun_disc = 'MULTIPLE_SCATTERING',True
        sky.sun_elevation = math.radians(15 if case=='sky_low' else 60)
        sky.sun_rotation,sky.sun_intensity,sky.sun_size = 0,1,math.radians(.545)
        sky.altitude,sky.air_density,sky.aerosol_density,sky.ozone_density = 100,1,1,1
        sky.ground_albedo = .3
        tree.links.new(sky.outputs['Color'],bg.inputs['Color'])
        r.scene.view_settings.exposure = -6
        params.update(sky_type=sky.sky_type,sun_elevation=sky.sun_elevation,sun_rotation=sky.sun_rotation,
            sun_disc=sky.sun_disc,sun_size=sky.sun_size,altitude=sky.altitude,
            air=sky.air_density,aerosols=sky.aerosol_density,ozone=sky.ozone_density,ground_albedo=sky.ground_albedo)
    else:
        image = r.load_image(fixture_path)
        image.name = 'ManualResearch_Environment'
        tex = tree.nodes.new('ShaderNodeTexEnvironment')
        tex.image,tex.projection,tex.interpolation = image,'EQUIRECTANGULAR','Linear'
        coords = tree.nodes.new('ShaderNodeTexCoord')
        mapping = tree.nodes.new('ShaderNodeMapping')
        mapping.vector_type = 'VECTOR'
        mapping.inputs['Rotation'].default_value[2] = math.pi/2 if case=='env_rotated' else 0
        tree.links.new(coords.outputs['Generated'],mapping.inputs['Vector'])
        tree.links.new(mapping.outputs['Vector'],tex.inputs['Vector'])
        tree.links.new(tex.outputs['Color'],bg.inputs['Color'])
        params.update(fixture=fixture_path,projection=tex.projection,image_space=image.colorspace_settings.name,
            rotation_z=mapping.inputs['Rotation'].default_value[2],coordinate_graph='World Generated → Vector Mapping → Environment')
    bg.inputs['Strength'].default_value = 2 if case=='env_strength2' else 1
    if case=='camera_background':
        visible = tree.nodes.new('ShaderNodeBackground')
        visible.inputs['Color'].default_value = (.08,.12,.25,1)
        visible.inputs['Strength'].default_value = 1
        path = tree.nodes.new('ShaderNodeLightPath')
        mix = tree.nodes.new('ShaderNodeMixShader')
        tree.links.new(path.outputs['Is Camera Ray'],mix.inputs[0])
        tree.links.new(bg.outputs['Background'],mix.inputs[1])
        tree.links.new(visible.outputs['Background'],mix.inputs[2])
        tree.links.new(mix.outputs['Shader'],out.inputs['Surface'])
    world.cycles.sampling_method = 'NONE' if case=='sampling_none' else 'MANUAL'
    world.cycles.sample_map_resolution = 256
    world.cycles.use_shadows = case!='world_no_shadow'
    r.scene.world = world
    params.update(background_strength=bg.inputs['Strength'].default_value,sampling_method=world.cycles.sampling_method,
        sample_map_resolution=world.cycles.sample_map_resolution,use_shadows=world.cycles.use_shadows,
        camera_only_background=case=='camera_background',graph=graph_record(world))
    return world,params


def probe(fixture_path):
    result = {'version':bpy.app.version_string,'scope':'World/sky/sampling property assignments; rendered behavior is recorded separately'}
    with ImageScene() as r:
        configure(r)
        for case in ['env_base','env_rotated','camera_background','sky_low']:
            world,params = environment(r,case,fixture_path)
            result[case] = params
        r.scene.cycles.use_adaptive_sampling = True
        r.scene.cycles.adaptive_threshold,r.scene.cycles.adaptive_min_samples = .02,8
        result['adaptive_assignment'] = {'enabled':r.scene.cycles.use_adaptive_sampling,
            'threshold':r.scene.cycles.adaptive_threshold,'min_samples':r.scene.cycles.adaptive_min_samples,
            'render_validation':False}
        assert result['env_rotated']['rotation_z']>1.5
        assert result['camera_background']['camera_only_background']
        assert result['sky_low']['sky_type']=='MULTIPLE_SCATTERING'
        result['assertions_passed'] = True
    return result


def render_case(case,output_path,fixture_path):
    if case not in CASES:
        raise ValueError(case)
    with ImageScene() as r:
        configure(r)
        world,params = environment(r,case,fixture_path)
        if case.startswith('sampling'):
            r.scene.cycles.samples,r.scene.cycles.use_denoising = 16,False
        diffuse = r.material('Diffuse',(.45,.45,.45))
        metal = r.material('Metal',(.55,.55,.55))
        metal.node_tree.nodes.get('Principled BSDF').inputs['Metallic'].default_value = 1
        metal.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value = .12
        left,right = sphere(r,diffuse),sphere(r,metal)
        left.location.x,right.location.x = -.8,.8
        box = r.box('Occluder',(.45,.45,1.35),diffuse)
        box.location = (0,1.2,0)
        floor = r.material('Ground',(.18,.18,.18))
        r.mesh('Ground',[(-3,-3,0),(3,-3,0),(3,3,0),(-3,3,0)],[(0,1,2,3)],floor)
        cam = r.data('cameras','Camera')
        cam.lens,cam.sensor_width,cam.sensor_fit = 48,36,'HORIZONTAL'
        camera = r.obj('Camera',cam)
        camera.location = (3,-5,2.4)
        camera.rotation_euler = (Vector((0,0,.6))-camera.location).to_track_quat('-Z','Y').to_euler()
        r.scene.camera = camera
        params['subjects'] = [r.snapshot(obj)[0] for obj in [left,right,box]]
        params['sampling'] = {name:getattr(r.scene.cycles,name) for name in ['samples','use_adaptive_sampling','use_denoising',
            'denoising_use_gpu','denoiser','denoising_input_passes','denoising_prefilter','use_light_tree','seed']}
        params['light_objects'] = 0
        params['view'] = {'view':'AgX','exposure':r.scene.view_settings.exposure,'gamma':r.scene.view_settings.gamma,'look':'None','display':'sRGB'}
        r.scene.render.filepath = output_path
        bpy.ops.render.render(scene=r.scene.name,write_still=True)
        return {'case':case,'image':output_path,'version':bpy.app.version_string,'parameters':params,'render_invocations':1,
            'engine':'CYCLES','device':'CPU','samples':r.scene.cycles.samples,'threads':4,'seed':0,
            'resolution':[480,400],'view_transform':'AgX','production_preset':False}
