"""Bounded shader diagnostics: one linear atlas and three planar brick views."""
import math
import bpy
from mathutils import Vector
from vrecon.scene.manual_cloth import ImageScene


def active(sockets, name, kind):
    values = [s for s in sockets if s.name == name and s.type == kind and s.enabled]
    assert len(values) == 1, (name, kind, [s.identifier for s in values])
    return values[0]


def constant_vector(tree, value):
    n = tree.nodes.new('ShaderNodeCombineXYZ')
    for s, v in zip(n.inputs, value):
        s.default_value = v
    return n.outputs[0]


def settings(r, x, y):
    s = r.scene
    s.render.engine = 'CYCLES'
    s.cycles.device, s.cycles.samples = 'CPU', 16
    s.cycles.use_denoising = False
    s.render.threads_mode, s.render.threads = 'FIXED', 4
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = x, y, 100
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode, s.render.image_settings.color_depth = 'RGBA', '8'
    s.view_settings.view_transform, s.view_settings.look = 'AgX', 'None'
    s.view_settings.exposure, s.view_settings.gamma = 0, 1
    s.view_settings.use_curve_mapping = s.view_settings.use_white_balance = False
    w = r.data('worlds', 'PatternWorld'); w.use_nodes = True
    w.node_tree.nodes.get('Background').inputs['Strength'].default_value = 0
    s.world = w


def camera(r, position, target, scale):
    c = r.data('cameras', 'PatternCamera'); c.type = 'ORTHO'; c.ortho_scale = scale
    obj = r.obj('PatternCamera', c); obj.location = position
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z', 'Y').to_euler()
    r.scene.camera = obj


def brick(tree):
    n = tree.nodes.new('ShaderNodeTexBrick')
    n.offset, n.squash = 0, 1
    for name, value in [('Scale',1),('Mortar Size',.02),('Mortar Smooth',0),('Brick Width',.5),('Row Height',.25)]:
        n.inputs[name].default_value = value
    for name, color in [('Color1',(.6,.1,.05,1)),('Color2',(.15,.3,.05,1)),('Mortar',(.05,.05,.05,1))]:
        n.inputs[name].default_value = color
    return n


def atlas(exr, png):
    rows = []
    with ImageScene() as r:
        settings(r,500,400); s = r.scene
        s.cycles.samples, s.cycles.max_bounces = 1, 0
        camera(r,(0,0,10),(0,0,0),5)
        specs = [('mapping_'+t,t) for t in ['POINT','TEXTURE','VECTOR','NORMAL']]
        specs += [('linear_'+str(x),x) for x in [-.5,.25,1.5]]
        specs += [('radial_y',None),('mortar',None),('interior',None),('bias_minus',-1),('bias_plus',1),
                  ('range_clamp',True),('range_extend',False),('mix_clamp',True),('mix_extend',False),
                  ('ramp_color',None),('ramp_alpha',None)]
        for i,(name, option) in enumerate(specs):
            m = r.data('materials',name); m.use_nodes = True
            t = m.node_tree; t.nodes.clear(); n = None
            if name.startswith('mapping_'):
                n = t.nodes.new('ShaderNodeMapping'); n.vector_type = option
                for key,val in [('Location',(.1,.2,.3)),('Rotation',(0,0,math.pi/2)),('Scale',(2,3,4))]:
                    if key in n.inputs: n.inputs[key].default_value = val
                t.links.new(constant_vector(t,(.2,.3,.4)),n.inputs['Vector']); out = n.outputs['Vector']
            elif name.startswith('linear_') or name == 'radial_y':
                n = t.nodes.new('ShaderNodeTexGradient'); n.gradient_type = 'LINEAR' if name.startswith('linear_') else 'RADIAL'
                t.links.new(constant_vector(t,(option,0,0) if option is not None else (0,1,0)),n.inputs['Vector'])
                out = n.outputs['Factor']
            elif name in ['mortar','interior','bias_minus','bias_plus']:
                n = brick(t)
                t.links.new(constant_vector(t,(0,0,0) if name=='mortar' else (.25,.125,0)),n.inputs['Vector'])
                if name.startswith('bias_'): n.inputs['Bias'].default_value = option
                out = n.outputs['Color' if name.startswith('bias_') else 'Factor']
            elif name.startswith('range_'):
                n = t.nodes.new('ShaderNodeMapRange'); n.clamp = option
                for key,val in [('Value',1.5),('From Min',0),('From Max',1),('To Min',.2),('To Max',.8)]:
                    active(n.inputs,key,'VALUE').default_value = val
                out = n.outputs['Result']
            elif name.startswith('mix_'):
                n = t.nodes.new('ShaderNodeMix'); n.data_type = 'FLOAT'; n.clamp_factor = option
                for key,val in [('Factor',1.5),('A',.2),('B',.8)]: active(n.inputs,key,'VALUE').default_value = val
                out = active(n.outputs,'Result','VALUE')
            else:
                n = t.nodes.new('ShaderNodeValToRGB'); n.inputs['Factor'].default_value = .25
                n.color_ramp.color_mode, n.color_ramp.interpolation = 'RGB','LINEAR'
                n.color_ramp.elements[0].color = (0,0,1,0)
                n.color_ramp.elements[1].color = (1,0,0,1)
                out = n.outputs['Alpha' if name=='ramp_alpha' else 'Color']
            # Encode signed/HDR results into positive emission without display conversion.
            mul = t.nodes.new('ShaderNodeVectorMath'); mul.operation = 'SCALE'; mul.inputs['Scale'].default_value = .1
            t.links.new(out,mul.inputs[0])
            add = t.nodes.new('ShaderNodeVectorMath'); add.operation = 'ADD'; add.inputs[1].default_value = (.5,.5,.5)
            t.links.new(mul.outputs['Vector'],add.inputs[0])
            em = t.nodes.new('ShaderNodeEmission'); t.links.new(add.outputs['Vector'],em.inputs['Color'])
            output = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(em.outputs[0],output.inputs['Surface'])
            col,row = i%5,i//5; x,y = col-2,row-1.5
            r.mesh(name,[(x-.4,y-.4,0),(x+.4,y-.4,0),(x+.4,y+.4,0),(x-.4,y+.4,0)],[(0,1,2,3)],m)
            rows.append({'case':name,'pixel':[col*100+50,row*100+50]})
        s.render.image_settings.file_format, s.render.image_settings.color_depth = 'OPEN_EXR','32'
        s.render.filepath = exr
        with bpy.context.temp_override(scene=s,view_layer=s.view_layers[0]): bpy.ops.render.render(write_still=True)
        image = r.load_image(exr); pixels = list(image.pixels)
        for row in rows:
            x,y = row['pixel']; start = 4*(y*500+x)
            row['encoded_rgb'] = pixels[start:start+3]
            row['decoded'] = [(v-.5)*10 for v in row['encoded_rgb']]
        s.render.image_settings.file_format, s.render.image_settings.color_depth = 'PNG','8'
        bpy.data.images['Render Result'].save_render(png,scene=s)
    return {'version':bpy.app.version_string,'encoding':'rgb = 0.5 + 0.1 * value; decoded from 32-bit linear EXR',
            'resolution':[500,400],'pixel_origin':'bottom left','cases':rows,'render_invocations':1,'exr':exr,'png':png}


def display(case, path):
    with ImageScene() as r:
        settings(r,480,360); s = r.scene
        m = r.material('Brick',(.3,.15,.06)); t = m.node_tree; bsdf = t.nodes.get('Principled BSDF')
        coord = t.nodes.new('ShaderNodeTexCoord'); mapping = t.nodes.new('ShaderNodeMapping')
        mapping.vector_type = 'TEXTURE' if case=='texture_mapping' else 'POINT'
        mapping.inputs['Scale'].default_value = (2,2,2)
        t.links.new(coord.outputs['Object'],mapping.inputs['Vector'])
        tex = brick(t); tex.offset = .5
        t.links.new(mapping.outputs[0],tex.inputs['Vector']); t.links.new(tex.outputs['Color'],bsdf.inputs['Base Color'])
        height = tex.outputs['Factor']
        if case != 'raw_mask':
            invert = t.nodes.new('ShaderNodeMath'); invert.operation = 'SUBTRACT'; invert.inputs[0].default_value = 1
            t.links.new(height,invert.inputs[1]); height = invert.outputs[0]
        bump = t.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 1; bump.inputs['Distance'].default_value = .004
        t.links.new(height,bump.inputs['Height']); t.links.new(bump.outputs['Normal'],bsdf.inputs['Normal'])
        rough = t.nodes.new('ShaderNodeMapRange'); rough.inputs['To Min'].default_value = .5; rough.inputs['To Max'].default_value = .85
        t.links.new(tex.outputs['Factor'],rough.inputs['Value']); t.links.new(rough.outputs['Result'],bsdf.inputs['Roughness'])
        obj = r.mesh('BrickPlane',[(-1,-.6,.03),(1,-.6,.03),(1,.6,.03),(-1,.6,.03)],[(0,1,2,3)],m)
        floor = r.material('Floor',(.1,.1,.1)); r.box('Floor',(3,2,.02),floor)
        lamp = r.data('lights','Raking','AREA'); lamp.energy, lamp.shape, lamp.size = 350,'DISK',1
        light = r.obj('Raking',lamp); light.location = (-1,-1,2)
        light.rotation_euler = (-light.location).to_track_quat('-Z','Y').to_euler()
        camera(r,(1.5,-2,2.4),(0,0,0),2.8)
        s.render.filepath = path
        with bpy.context.temp_override(scene=s,view_layer=s.view_layers[0]): bpy.ops.render.render(write_still=True)
        return {'case':case,'image':path,'render_invocations':1,'mapping_type':mapping.vector_type,
                'mapping_scale':[2,2,2],'bump_height':'Factor' if case=='raw_mask' else '1-Factor',
                'bump_distance':.004,'surface_vertices':len(obj.data.vertices),'surface_faces':len(obj.data.polygons),
                'limits':'Single planar material; Bump changes normals only. No individual brick geometry or calibrated material.'}
