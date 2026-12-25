"""Original developmental wood/leaf controls, not species or furniture calibration."""
import bpy
import bmesh
import json
import math
import random
import sys
from pathlib import Path
from mathutils import Vector


def material(name, color, roughness=.5):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color,1)
    bsdf.inputs['Roughness'].default_value = roughness
    return mat


def mesh(name, verts, faces, mat):
    data = bpy.data.meshes.new(name+'Mesh')
    data.from_pydata(verts,[],faces)
    data.update()
    data.materials.append(mat)
    obj = bpy.data.objects.new(name,data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def setup(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = name
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 32
    sc.cycles.use_denoising = True
    sc.cycles.seed = 7
    sc.render.resolution_x = 800
    sc.render.resolution_y = 600
    sc.render.resolution_percentage = 100
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 6
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'AgX'
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 1
    sc.world = bpy.data.worlds.new('World')
    sc.world.use_nodes = True
    sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .12
    return sc


def point(obj, target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()


def camera(position, target, ortho):
    data = bpy.data.cameras.new('Camera')
    data.type = 'ORTHO'; data.ortho_scale = ortho
    obj = bpy.data.objects.new('Camera',data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = position; point(obj,target)
    bpy.context.scene.camera = obj
    return obj


def area(position, target, power=650, size=3):
    data = bpy.data.lights.new('Area','AREA')
    data.energy = power; data.shape = 'DISK'; data.size = size
    obj = bpy.data.objects.new('Area',data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = position; point(obj,target)


def box(name, size, location, mat):
    bpy.ops.mesh.primitive_cube_add(size=1,location=location)
    obj = bpy.context.object; obj.name = name
    # Dimensions in mesh coordinates; Object scale stays unit.
    for v in obj.data.vertices:
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
    obj.data.materials.append(mat)
    bevel = obj.modifiers.new('SmallEdge','BEVEL'); bevel.width=.004; bevel.segments=3
    obj.data.update()
    bpy.context.view_layer.update()
    return obj


def wood_material(profile):
    mat = material('Wood_'+profile,(.2,.09,.03),.45)
    tree = mat.node_tree; nodes = tree.nodes; links = tree.links
    tex = nodes.new('ShaderNodeTexCoord')
    mapping = nodes.new('ShaderNodeMapping'); mapping.vector_type='POINT'
    links.new(tex.outputs['Object'],mapping.inputs['Vector'])
    mapping.inputs['Location'].default_value=(.13,.37,.53)
    mapping.inputs['Scale'].default_value=(2,2,.32) if profile=='legacy_rings' else (65,20,.8)
    noise=nodes.new('ShaderNodeTexNoise'); noise.noise_dimensions='3D'; noise.noise_type='FBM'; noise.normalize=True
    noise.inputs['Scale'].default_value=22 if profile=='legacy_rings' else 1
    noise.inputs['Detail'].default_value=2
    links.new(mapping.outputs['Vector'],noise.inputs['Vector'])
    field=noise.outputs['Factor']
    if profile=='legacy_rings':
        wave=nodes.new('ShaderNodeTexWave');wave.wave_type='RINGS';wave.rings_direction='Z';wave.wave_profile='SIN'
        for key,value in {'Scale':3,'Distortion':8,'Detail':4,'Detail Scale':1.7,'Detail Roughness':.7}.items():
            wave.inputs[key].default_value=value
        links.new(mapping.outputs['Vector'],wave.inputs['Vector'])
        fine=nodes.new('ShaderNodeMath');fine.operation='MULTIPLY';fine.inputs[1].default_value=.35
        links.new(noise.outputs['Factor'],fine.inputs[0])
        mix=nodes.new('ShaderNodeMath');mix.operation='MULTIPLY_ADD';mix.inputs[1].default_value=.65
        links.new(wave.outputs['Factor'],mix.inputs[0]);links.new(fine.outputs[0],mix.inputs[2]);field=mix.outputs[0]
    ramp=nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position=.2; ramp.color_ramp.elements[1].position=.8
    ramp.color_ramp.elements[0].color=(.12,.055,.018,1);ramp.color_ramp.elements[1].color=(.32,.17,.065,1)
    links.new(field,ramp.inputs['Factor'])
    links.new(ramp.outputs['Color'],nodes.get('Principled BSDF').inputs['Base Color'])
    return mat


def leaf_geometry(length, width, fold, droop, arch, skew, rows=12):
    # One base/tip vertex avoids zero-width grid quads and degenerate endpoint faces.
    verts=[(0,0,0)]; faces=[]; columns=[-1,-.5,0,.5,1]
    for i in range(1,rows):
        t=i/rows
        half=.5*width*math.sin(math.pi*t)**.7*(1-.35*t)
        for s in columns:
            x=s*half*(1+skew*s*math.sin(math.pi*t))
            z=arch*math.sin(math.pi*t)-droop*t*t+fold*(1-abs(s))*math.sin(math.pi*t)
            verts.append((x,length*t,z))
    tip=len(verts); verts.append((0,length,-droop))
    for j in range(4):faces.append((0,1+j,2+j))
    for i in range(rows-2):
        a=1+i*5;b=a+5
        for j in range(4):faces.append((a+j,b+j,b+j+1,a+j+1))
    last=1+(rows-2)*5
    for j in range(4):faces.append((last+j,tip,last+j+1))
    # Make the sheet consistently +Z-facing before Solidify.
    return verts,[tuple(reversed(face)) for face in faces]


def tube(name, points, radius, mat):
    data=bpy.data.curves.new(name+'Curve','CURVE');data.dimensions='3D'
    data.bevel_depth=radius;data.bevel_resolution=2;data.use_fill_caps=True
    spline=data.splines.new('BEZIER');spline.bezier_points.add(len(points)-1)
    for p,co in zip(spline.bezier_points,points):p.co=co;p.handle_left_type='AUTO';p.handle_right_type='AUTO'
    obj=bpy.data.objects.new(name,data);bpy.context.scene.collection.objects.link(obj);data.materials.append(mat)
    return obj


def leaf(name, location, angle, params, mat):
    verts,faces=leaf_geometry(**params)
    obj=mesh(name,verts,faces,mat);obj.location=location;obj.rotation_euler.z=angle
    bm=bmesh.new();bm.from_mesh(obj.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(obj.data);bm.free()
    for poly in obj.data.polygons:poly.use_smooth=True
    solid=obj.modifiers.new('LeafThickness','SOLIDIFY');solid.thickness=.0008;solid.offset=0
    return obj


def metrics(obj):
    bm=bmesh.new();bm.from_mesh(obj.data)
    raw=dict(vertices=len(bm.verts),faces=len(bm.faces),boundary_edges=sum(e.is_boundary for e in bm.edges),
        zero_area_faces=sum(f.calc_area()<1e-12 for f in bm.faces),z_range=max(v.co.z for v in bm.verts)-min(v.co.z for v in bm.verts))
    bm.free()
    evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());data=evaluated.to_mesh()
    bm=bmesh.new();bm.from_mesh(data)
    raw['evaluated_boundary_edges']=sum(e.is_boundary for e in bm.edges)
    raw['evaluated_nonmanifold_edges']=sum(not e.is_manifold for e in bm.edges)
    bm.free();evaluated.to_mesh_clear()
    return raw


def render(sc, output, name):
    sc.render.filepath=str(output/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    return dict(case=name,image=str(output/(name+'.png')),render_invocations=1,version=bpy.app.version_string,
        engine=sc.render.engine,device=sc.cycles.device,resolution=[800,600],samples=32,seed=7)


def main(output):
    output.mkdir(parents=True,exist_ok=True)
    records=[]; result=dict(parameters_are='Project inferences and diagnostic controls; no species/finish accuracy claim',cases={})
    sc=setup('WoodFeedback')
    for i,profile in enumerate(['legacy_rings','straight_veneer']):
        obj=box(profile,(.6,.035,.9),((i-.5)*.8,0,.6),wood_material(profile))
        result['cases'][profile]=dict(dimensions=list(obj.dimensions),object_scale=list(obj.scale),
            mapping_scale=list(next(n for n in obj.data.materials[0].node_tree.nodes if n.type=='MAPPING').inputs['Scale'].default_value),
            note='Left: legacy field adapted to vertical Z grain; right: low-contrast elongated Noise. Same lighting, color ramp, no bump.')
    box('Floor',(3,3,.04),(0,0,0),material('Floor',(.2,.2,.2)))
    camera((1.5,-4,2),(0,0,.55),2.1);area((-2,-3,4),(0,0,.5),500,3)
    records.append(render(sc,output,'wood_pair'))
    bpy.ops.wm.save_as_mainfile(filepath=str(output/'wood_pair.blend'))
    sc=setup('LeafFeedback')
    green=material('LeafGreen',(.035,.13,.025),.6)
    flat=leaf('FlatControl',(-.4,-.8,.4),0,dict(length=.55,width=.28,fold=0,droop=0,arch=0,skew=0),green)
    folded=leaf('FoldedControl',(.4,-.8,.4),0,dict(length=.55,width=.28,fold=.035,droop=.16,arch=.05,skew=.15),green)
    result['cases']['flat_leaf']=metrics(flat);result['cases']['folded_leaf']=metrics(folded)
    rng=random.Random(23);stem=material('Stem',(.045,.085,.015),.65)
    potmat=material('Pot',(.18,.07,.025),.6)
    bpy.ops.mesh.primitive_cone_add(vertices=48,radius1=.17,radius2=.22,depth=.34,location=(0,.7,.19))
    bpy.context.object.name='PotControl';bpy.context.object.data.materials.append(potmat)
    leaves=[]
    for branch in range(4):
        theta=branch*math.tau/4+.2
        top=.945+.02*branch
        tip=Vector((.04*math.cos(theta),.7+.04*math.sin(theta),top))
        base=Vector((0,.7,.35))
        tube('Stem'+str(branch),[base,(base+tip)/2,tip],.006,stem)
        for level in range(6):
            h=.42+level*.105+.02*branch
            phi=theta+level*2.4+rng.uniform(-.25,.25)
            start=base.lerp(tip,(h-.35)/(top-.35))
            end=start+Vector((.08*math.cos(phi),.08*math.sin(phi),.015))
            tube(f'Petiole_{branch}_{level}',[start,end],.0025,stem)
            angle=phi-math.pi/2
            p=dict(length=rng.uniform(.25,.39),width=rng.uniform(.12,.19),fold=rng.uniform(.015,.028),
                droop=rng.uniform(.035,.11),arch=.025,skew=rng.uniform(-.18,.18))
            leaves.append(leaf(f'PlantLeaf_{branch}_{level}',end,angle,p,green))
    result['plant']=dict(leaf_count=len(leaves),seed=23,branches=4,editable_leaf_objects=True,
        independent_meshes=len({o.data.as_pointer() for o in leaves}),leaf_metrics=[metrics(o) for o in leaves],
        limits='Generic procedural broadleaf study, not a named botanical species. Solid cone is a pot placeholder, not a hollow planter recipe.')
    box('Floor',(4,4,.03),(0,0,0),material('Floor',(.2,.2,.2)))
    cam=camera((2,-4,3.3),(0,.2,.65),2.45);area((-2,-3,4),(0,.3,.5),600,3)
    records.append(render(sc,output,'leaf_plant_front'))
    cam.location=(-2,3,2.4);point(cam,(0,.2,.65))
    records.append(render(sc,output,'leaf_plant_rear'))
    bpy.ops.wm.save_as_mainfile(filepath=str(output/'leaf_plant.blend'))
    result.update(version=bpy.app.version_string,engine='CYCLES',records=records)
    (output/'measurements.json').write_text(json.dumps(result,indent=2),encoding='utf-8')


def readback(output):
    report={}
    for filename in ['wood_pair.blend','leaf_plant.blend']:
        bpy.ops.wm.open_mainfile(filepath=str(output/filename))
        sc=bpy.context.scene
        row=dict(version=bpy.app.version_string,engine=sc.render.engine,objects=len(sc.objects))
        if filename=='wood_pair.blend':
            row['dimensions']={name:list(bpy.data.objects[name].dimensions) for name in ['legacy_rings','straight_veneer']}
            row['wood_nodes']={name:[dict(type=n.bl_idname,inputs=[s.name for s in n.inputs]) for n in bpy.data.materials['Wood_'+name].node_tree.nodes] for name in ['legacy_rings','straight_veneer']}
        else:
            leaves=[o for o in sc.objects if o.name.startswith('PlantLeaf_')]
            row['leaf_count']=len(leaves)
            row['independent_meshes']=len({o.data.as_pointer() for o in leaves})
            row['leaf_metrics']=[metrics(o) for o in leaves]
            row['controls']={name:metrics(bpy.data.objects[name]) for name in ['FlatControl','FoldedControl']}
        report[filename]=row
    (output/'readback.json').write_text(json.dumps(report,indent=2),encoding='utf-8')


if __name__=='__main__':
    output=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    readback(output) if '--check' in sys.argv else main(output)
