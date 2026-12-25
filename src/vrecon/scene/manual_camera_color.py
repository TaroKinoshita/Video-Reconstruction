"""Original camera projections and one-render/multiple-view color diagnostics.

No working-space, OS-display or original-scene settings are changed.
"""
import math
import bpy
from mathutils import Vector
from vrecon.scene.manual_construction import ResearchScene
from vrecon.scene.manual_cloth import ImageScene


CASES = ['lens_35','lens_70','lens_70_dolly','shift_vertical','tilt_up','orthographic','dof_front']


def settings(r):
    s = r.scene
    s.render.engine = 'CYCLES'
    s.cycles.device,s.cycles.samples,s.cycles.seed = 'CPU',32,0
    s.cycles.use_denoising = True
    s.render.threads_mode,s.render.threads = 'FIXED',4
    s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage = 480,400,100
    s.render.pixel_aspect_x,s.render.pixel_aspect_y = 1,1
    s.render.image_settings.file_format,s.render.image_settings.color_mode = 'PNG','RGBA'
    s.render.image_settings.color_depth = '8'
    s.view_settings.view_transform,s.view_settings.look = 'AgX','None'
    s.view_settings.exposure,s.view_settings.gamma = 0,1
    s.view_settings.use_curve_mapping = s.view_settings.use_white_balance = False
    s.display_settings.display_device = 'sRGB'


def camera(r,case='lens_35'):
    c = r.data('cameras','Camera')
    c.type,c.sensor_fit,c.sensor_width,c.sensor_height,c.lens = 'PERSP','HORIZONTAL',36,24,35
    c.clip_start,c.clip_end = .1,100
    obj = r.obj('Camera',c)
    obj.location = (0,-12 if case=='lens_70_dolly' else -6,1.3)
    target = Vector((0,0,2.3 if case=='tilt_up' else 1.3))
    obj.rotation_euler = (target-obj.location).to_track_quat('-Z','Y').to_euler()
    if case in ['lens_70','lens_70_dolly','dof_front']:
        c.lens = 70
    if case=='shift_vertical':
        c.shift_y = .16
    if case=='orthographic':
        c.type,c.ortho_scale = 'ORTHO',6
    if case=='dof_front':
        focus = r.obj('Focus',None)
        focus.location = (0,-2,1.3)
        c.dof.use_dof,c.dof.focus_object,c.dof.aperture_fstop = True,focus,.7
    r.scene.camera = obj
    return obj


def project(r,obj,point):
    with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        evaluated = obj.evaluated_get(dg)
        matrix = obj.calc_matrix_camera(dg,x=480,y=400,
            scale_x=r.scene.render.pixel_aspect_x,scale_y=r.scene.render.pixel_aspect_y)
        local = evaluated.matrix_world.inverted() @ Vector(point)
        clip = matrix @ local.to_4d()
        return [float(.5+.5*clip.x/clip.w),float(.5+.5*clip.y/clip.w),float(-local.z)]


def camera_record(r,obj):
    c = obj.data
    result = {k:getattr(c,k) for k in ['type','lens','sensor_fit','sensor_width','sensor_height','shift_x','shift_y','clip_start','clip_end','ortho_scale']}
    result.update(location=list(obj.location),rotation_euler=list(obj.rotation_euler),resolution=[480,400],
        pixel_aspect=[r.scene.render.pixel_aspect_x,r.scene.render.pixel_aspect_y],
        dof={'enabled':c.dof.use_dof,'focus_object':c.dof.focus_object.name if c.dof.focus_object else None,
             'focus_distance':c.dof.focus_distance,'fstop':c.dof.aperture_fstop})
    result['same_width_segments'] = {str(y):[project(r,obj,(-.5,y,1.3)),project(r,obj,(.5,y,1.3))] for y in [-2,0,2]}
    result['vertical_line'] = [project(r,obj,(1,0,0)),project(r,obj,(1,0,3))]
    return result


def probe():
    result = {'version':bpy.app.version_string,'scope':'Native camera matrix projections; no lens-distortion fitting or motion tracking'}
    with ResearchScene() as r:
        settings(r)
        for case in CASES[:-1]:
            result[case] = camera_record(r,camera(r,case))
        obj = camera(r)
        obj.data.lens,obj.data.sensor_width = 70,72
        result['lens70_sensor72'] = camera_record(r,obj)
        obj = camera(r)
        frame = obj.data.view_frame(scene=r.scene)
        result['frame_angles'] = {'camera_angle_x':obj.data.angle_x,'camera_angle_y':obj.data.angle_y,
            'render_frame_vertical':2*math.atan(abs(frame[0].y/frame[0].z)),
            'render_frame_horizontal':2*math.atan(abs(frame[0].x/frame[0].z))}
        r.scene.render.pixel_aspect_x = 2
        result['nonsquare_pixels'] = camera_record(r,obj)
        def span(case,depth):
            a,b = result[case]['same_width_segments'][str(depth)]
            return b[0]-a[0]
        assert abs(span('lens_70',0)/span('lens_35',0)-2)<1e-5
        assert abs(span('lens70_sensor72',0)-span('lens_35',0))<1e-6
        assert abs(span('lens_70_dolly',0)-span('lens_35',0))<1e-6
        assert abs(span('lens_70_dolly',-2)/span('lens_70_dolly',2)-span('lens_35',-2)/span('lens_35',2))>.1
        assert abs(span('orthographic',-2)-span('orthographic',2))<1e-6
        assert abs(result['shift_vertical']['vertical_line'][1][0]-result['shift_vertical']['vertical_line'][0][0])<1e-6
        assert abs(result['tilt_up']['vertical_line'][1][0]-result['tilt_up']['vertical_line'][0][0])>.001
        result['assertions_passed'] = True
    return result


def render_case(case, output_path):
    if case not in CASES:
        raise ValueError(case)
    with ResearchScene() as r:
        settings(r)
        blue,orange = r.material('Blue',(.05,.2,.3)),r.material('Orange',(.55,.14,.025))
        for name,position,dimensions,mat in [('Left',(-1.2,0,0),(.7,.5,3),blue),('Right',(1.2,0,0),(.7,.5,3),blue),
            ('Foreground',(0,-2,0),(.8,.5,1.5),orange),('Background',(0,2,0),(.8,.5,1.5),orange)]:
            obj = r.box(name,dimensions,mat)
            obj.location = position
        ground = r.material('Ground',(.18,.18,.18))
        r.mesh('Ground',[(-20,-20,0),(20,-20,0),(20,20,0),(-20,20,0)],[(0,1,2,3)],ground)
        world = r.data('worlds','World')
        world.use_nodes = True
        world.node_tree.nodes['Background'].inputs['Strength'].default_value = .1
        r.scene.world = world
        for name,position,power,size in [('Key',(-3,-4,6),900,3),('Fill',(3,3,5),500,3)]:
            light = r.data('lights',name,'AREA')
            light.energy,light.size,light.normalize = power,size,True
            lamp = r.obj(name,light)
            lamp.location = position
            lamp.rotation_euler = (Vector((0,0,1.3))-lamp.location).to_track_quat('-Z','Y').to_euler()
        obj = camera(r,case)
        params = camera_record(r,obj)
        r.scene.render.filepath = output_path
        bpy.ops.render.render(scene=r.scene.name,write_still=True)
        return {'case':case,'image':output_path,'version':bpy.app.version_string,'parameters':params,
            'render_invocations':1,'engine':'CYCLES','device':'CPU','samples':32,'threads':4,'seed':0,
            'resolution':[480,400],'view_transform':'AgX','production_preset':False}


def render_color_chart(output_root):
    with ImageScene() as r:
        settings(r)
        r.scene.cycles.samples,r.scene.cycles.max_bounces = 1,0
        r.scene.cycles.use_denoising = False
        obj = camera(r,'orthographic')
        obj.location,obj.rotation_euler,obj.data.ortho_scale = (0,0,10),(0,0,0),3.6
        patches = [[.01,.01,.01],[.18,.18,.18],[1,1,1],[4,4,4],
                   [1,.02,.02],[.02,1,.02],[.02,.02,1],[16,16,16],
                   [4,.08,.08],[.08,4,.08],[.08,.08,4],[.5,.25,.1]]
        records = []
        for i,rgb in enumerate(patches):
            x,y = -1.2+.8*(i%4),.7-.7*(i//4)
            mat = r.material('Patch'+str(i),(.1,.1,.1))
            tree = mat.node_tree
            tree.nodes.remove(tree.nodes.get('Principled BSDF'))
            emission = tree.nodes.new('ShaderNodeEmission')
            emission.inputs['Color'].default_value = (*rgb,1)
            emission.inputs['Strength'].default_value = 1
            tree.links.new(emission.outputs['Emission'],tree.nodes.get('Material Output').inputs['Surface'])
            r.mesh('Patch'+str(i),[(x-.35,y-.28,0),(x+.35,y-.28,0),(x+.35,y+.28,0),(x-.35,y+.28,0)],[(0,1,2,3)],mat)
            p = project(r,obj,(x,y,0))
            records.append({'index':i,'expected_linear':rgb,'sample_pixel_bottom_origin':[int(p[0]*480),int(p[1]*400)]})
        r.scene.render.image_settings.file_format = 'OPEN_EXR'
        r.scene.render.image_settings.color_depth = '32'
        exr_path = output_root+'/linear_chart.exr'
        r.scene.render.filepath = exr_path
        bpy.ops.render.render(scene=r.scene.name,write_still=True)
        rr = bpy.data.images['Render Result']
        linear = bpy.data.images.load(exr_path,check_existing=False)
        linear.name = 'ManualResearch_LinearChart'
        r.images.append(linear)
        def samples():
            return [list(linear.pixels[4*(p['sample_pixel_bottom_origin'][1]*480+p['sample_pixel_bottom_origin'][0]):
                                       4*(p['sample_pixel_bottom_origin'][1]*480+p['sample_pixel_bottom_origin'][0])+3]) for p in records]
        before = samples()
        for p,value in zip(records,before):
            p['observed_linear'] = value
            assert max(abs(a-b) for a,b in zip(p['expected_linear'],value))<1e-4,(p,value)
        r.scene.render.image_settings.file_format,r.scene.render.image_settings.color_depth = 'PNG','8'
        exports = []
        for name,view,exposure,gamma in [('chart_agx','AgX',0,1),('chart_standard','Standard',0,1),
            ('chart_neutral','Khronos PBR Neutral',0,1),('chart_aces2','ACES 2.0',0,1),
            ('chart_falsecolor','False Color',0,1),('chart_agx_plus1','AgX',1,1),('chart_agx_gamma2','AgX',0,2)]:
            r.scene.view_settings.view_transform,r.scene.view_settings.look = view,'None'
            r.scene.view_settings.exposure,r.scene.view_settings.gamma = exposure,gamma
            path = output_root+'/'+name+'_front.png'
            rr.save_render(path,scene=r.scene)
            exports.append({'case':name,'image':path,'view':view,'exposure':exposure,'gamma':gamma,
                'display':'sRGB','look':'None','source_render':'linear_chart.exr','render_invocations':0})
        assert before==samples()
        return {'case':'linear_chart','image':exr_path,'version':bpy.app.version_string,'render_invocations':1,
            'engine':'CYCLES','device':'CPU','samples':1,'threads':4,'seed':0,'resolution':[480,400],
            'working_space':bpy.data.colorspace.working_space,'patches':records,'display_exports':exports,
            'linear_samples_unchanged_after_exports':True,'production_preset':False}
