"""Bounded Cycles displacement diagnostics; synthetic fixtures, no external assets."""
import math
import bpy
import bmesh
from mathutils import Vector
from vrecon.scene.manual_construction import ResearchScene
from vrecon.scene.manual_cloth import ImageScene
from vrecon.scene.manual_materials import sphere, graph_record

NUMERIC = ['height_bump','height_true','height_both','height_object_scaled','height_world_scaled']
APPEARANCE = ['relief_bump','relief_true','relief_pixel','relief_object']


def configure(r):
    s = r.scene
    s.render.engine = 'CYCLES'
    s.cycles.device,s.cycles.samples,s.cycles.seed = 'CPU',32,0
    s.cycles.use_adaptive_sampling = False
    s.cycles.use_denoising,s.cycles.denoising_use_gpu = True,False
    s.cycles.denoiser = 'OPENIMAGEDENOISE'
    s.render.threads_mode,s.render.threads = 'FIXED',4
    s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage = 480,400,100
    s.render.image_settings.file_format,s.render.image_settings.color_mode,s.render.image_settings.color_depth = 'PNG','RGBA','8'
    s.view_settings.view_transform,s.view_settings.look = 'AgX','None'
    s.view_settings.exposure,s.view_settings.gamma = 0,1
    s.view_settings.use_curve_mapping = s.view_settings.use_white_balance = False
    s.display_settings.display_device = 'sRGB'
    s.cycles.dicing_rate,s.cycles.preview_dicing_rate = 1,8
    s.cycles.max_subdivisions,s.cycles.offscreen_dicing_scale = 6,4


def render_case(case,root):
    if case not in NUMERIC+APPEARANCE:
        raise ValueError(case)
    numeric = case in NUMERIC
    with ImageScene() as r:
        configure(r)
        mat = r.material('Relief',(.32,.23,.12))
        mat.displacement_method = 'BUMP' if case.endswith('bump') else ('BOTH' if case=='height_both' else 'DISPLACEMENT')
        mat.max_vertex_displacement = 0
        tree = mat.node_tree
        out = tree.nodes.get('Material Output')
        disp = tree.nodes.new('ShaderNodeDisplacement')
        disp.space = 'WORLD' if case=='height_world_scaled' else 'OBJECT'
        disp.inputs['Midlevel'].default_value = .5
        disp.inputs['Scale'].default_value = .2 if numeric else .22
        disp.inputs['Height'].default_value = 1
        tree.links.new(disp.outputs['Displacement'],out.inputs['Displacement'])
        if numeric:
            obj = r.mesh('Plane',[(-1,-1,.3),(1,-1,.3),(1,1,.3),(-1,1,.3)],[(0,1,2,3)],mat)
            if case.endswith('scaled'):
                obj.scale.z = 2
            geometry = tree.nodes.new('ShaderNodeNewGeometry')
            separate = tree.nodes.new('ShaderNodeSeparateXYZ')
            emission = tree.nodes.new('ShaderNodeEmission')
            emission.inputs['Strength'].default_value = 1
            tree.links.new(geometry.outputs['Position'],separate.inputs['Vector'])
            tree.links.new(separate.outputs['Z'],emission.inputs['Color'])
            tree.links.new(emission.outputs['Emission'],out.inputs['Surface'])
            r.scene.cycles.samples,r.scene.cycles.use_denoising = 1,False
        else:
            obj = sphere(r,mat)
            obj.location.z = .85
            coords = tree.nodes.new('ShaderNodeTexCoord')
            noise = tree.nodes.new('ShaderNodeTexNoise')
            noise.inputs['Scale'].default_value = 5
            noise.inputs['Detail'].default_value = 2
            tree.links.new(coords.outputs['Object'],noise.inputs['Vector'])
            tree.links.new(noise.outputs['Fac'],disp.inputs['Height'])
            floor = r.material('Ground',(.18,.18,.18))
            r.mesh('Ground',[(-3,-3,0),(3,-3,0),(3,3,0),(-3,3,0)],[(0,1,2,3)],floor)
            light = r.data('lights','Area','AREA')
            light.energy,light.shape,light.size = 500,'DISK',2
            lamp = r.obj('Area',light)
            lamp.location = (-2,-3,4)
            lamp.rotation_euler = (Vector((0,0,.7))-lamp.location).to_track_quat('-Z','Y').to_euler()
        mod = obj.modifiers.new('Subdivision','SUBSURF')
        mod.subdivision_type = 'SIMPLE'
        mod.levels = mod.render_levels = 2 if not numeric else 1
        mod.use_adaptive_subdivision = case in ['relief_pixel','relief_object']
        mod.adaptive_space = 'OBJECT' if case=='relief_object' else 'PIXEL'
        mod.adaptive_pixel_size,mod.adaptive_object_edge_length = 2,.03
        world = r.data('worlds','World')
        world.use_nodes = True
        world.node_tree.nodes.get('Background').inputs['Strength'].default_value = 0 if numeric else .15
        r.scene.world = world
        cam = r.data('cameras','Camera')
        camera = r.obj('Camera',cam)
        camera.location = (0,0,4) if numeric else (2,-3,1.8)
        target = Vector((0,0,0)) if numeric else Vector((0,0,.8))
        camera.rotation_euler = (target-camera.location).to_track_quat('-Z','Y').to_euler()
        if numeric:
            cam.type,cam.ortho_scale = 'ORTHO',2.4
        else:
            cam.lens = 55
        r.scene.camera = camera
        record = {'case':case,'version':bpy.app.version_string,'engine':'CYCLES','device':'CPU','threads':4,
            'samples':r.scene.cycles.samples,'render_invocations':1,'resolution':[480,400],
            'material_method':mat.displacement_method,'space':disp.space,'midlevel':.5,
            'scale':disp.inputs['Scale'].default_value,'object_scale':list(obj.scale),
            'viewport_snapshot':r.snapshot(obj)[0],
            'subdivision':{key:getattr(mod,key) for key in ['subdivision_type','levels','render_levels','use_adaptive_subdivision','adaptive_space','adaptive_pixel_size','adaptive_object_edge_length']},
            'scene_subdivision':{key:getattr(r.scene.cycles,key) for key in ['dicing_rate','preview_dicing_rate','max_subdivisions','offscreen_dicing_scale']},
            'adaptive_ray_sampling':False,'material_graph':graph_record(mat),
            'production_preset':False,'fixture':'Raised diagnostic sphere, not a ground-contact quality test' if not numeric else 'Flat upward plane; emission encodes world shading-point Z'}
        path = root+'/'+case+('.exr' if numeric else '_front.png')
        if numeric:
            r.scene.render.image_settings.file_format,r.scene.render.image_settings.color_depth = 'OPEN_EXR','32'
        r.scene.render.filepath = path
        bpy.ops.render.render(scene=r.scene.name,write_still=True)
        record['image'] = path
        if numeric:
            linear = r.load_image(path)
            pixel = list(linear.pixels[4*(200*480+240):4*(200*480+240)+3])
            expected = {'height_bump':.3,'height_true':.4,'height_both':.4,'height_object_scaled':.8,'height_world_scaled':.7}[case]
            record.update(expected_world_z=expected,observed_world_z_rgb=pixel,pixel_bottom_origin=[240,200],tolerance=1e-4)
            assert max(abs(value-expected) for value in pixel)<1e-4,(case,pixel,expected)
            r.scene.render.image_settings.file_format,r.scene.render.image_settings.color_depth = 'PNG','8'
            png = root+'/'+case+'_front.png'
            bpy.data.images['Render Result'].save_render(png,scene=r.scene)
            record['display_exports'] = [{'image':png,'view_transform':'AgX'}]
        return record
