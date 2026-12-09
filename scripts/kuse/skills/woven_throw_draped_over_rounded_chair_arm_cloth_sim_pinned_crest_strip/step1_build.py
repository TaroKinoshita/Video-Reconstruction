import bpy, math, bmesh
OUT="C:/Users/kinos/OneDrive/デスクトップ/MyProject/Video-Reconstruction/runs/knowledge_pilot/kuse_retest/runs/B1_assisted"
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc=bpy.context.scene
def mat(name,col,rough=0.8,weave=False):
    m=bpy.data.materials.new(name); m.use_nodes=True
    nt=m.node_tree; b=nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*col,1); b.inputs["Roughness"].default_value=rough
    if weave:
        tc=nt.nodes.new("ShaderNodeTexCoord"); mp=nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value=(28,28,28)
        w1=nt.nodes.new("ShaderNodeTexWave"); w1.wave_type='BANDS'; w1.bands_direction='X'
        w2=nt.nodes.new("ShaderNodeTexWave"); w2.wave_type='BANDS'; w2.bands_direction='Y'
        for w in (w1,w2): w.inputs["Scale"].default_value=1.0; w.inputs["Distortion"].default_value=0.5
        nt.links.new(tc.outputs["UV"],mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"],w1.inputs["Vector"]); nt.links.new(mp.outputs["Vector"],w2.inputs["Vector"])
        mx=nt.nodes.new("ShaderNodeMix"); mx.data_type='FLOAT'; mx.inputs[0].default_value=0.5
        nt.links.new(w1.outputs["Fac"],mx.inputs[2]); nt.links.new(w2.outputs["Fac"],mx.inputs[3])
        cr=nt.nodes.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].color=(col[0]*0.55,col[1]*0.55,col[2]*0.55,1); cr.color_ramp.elements[1].color=(*col,1)
        nt.links.new(mx.outputs[0],cr.inputs[0]); nt.links.new(cr.outputs[0],b.inputs["Base Color"])
        bm=nt.nodes.new("ShaderNodeBump"); bm.inputs["Strength"].default_value=0.35
        nt.links.new(mx.outputs[0],bm.inputs["Height"]); nt.links.new(bm.outputs["Normal"],b.inputs["Normal"])
        b.inputs["Sheen Weight"].default_value=0.4
    return m
fab=mat("Upholstery",(0.10,0.17,0.22),0.85)
wood=mat("Floor",(0.35,0.24,0.15),0.5)
wall=mat("Wall",(0.72,0.70,0.66),0.9)
throwm=mat("WovenThrow",(0.75,0.55,0.30),0.9,weave=True)
def box(name,loc,dim,bev=0.03,m=fab):
    bpy.ops.mesh.primitive_cube_add(location=loc); o=bpy.context.object; o.name=name
    o.scale=(dim[0]/2,dim[1]/2,dim[2]/2); bpy.ops.object.transform_apply(scale=True)
    if bev:
        md=o.modifiers.new("Bevel","BEVEL"); md.width=bev; md.segments=4
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
# chair: seat, back, two arms (rounded top = cylinder + box)
col=bpy.data.collections.new("Chair"); sc.collection.children.link(col)
parts=[]
parts.append(box("Chair_Base",(0,0,0.25),(0.9,0.8,0.3)))
parts.append(box("Chair_Cushion",(0,0.03,0.46),(0.6,0.72,0.14),0.05))
parts.append(box("Chair_Back",(0,0.36,0.75),(0.9,0.16,0.7),0.06))
for side,x in (("R",0.36),("L",-0.36)):
    parts.append(box(f"Chair_ArmBody_{side}",(x,-0.02,0.42),(0.18,0.76,0.36),0.02))
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=0.1,depth=0.76,location=(x,-0.02,0.6),rotation=(math.radians(90),0,0))
    c=bpy.context.object; c.name=f"Chair_ArmRoll_{side}"
    c.data.materials.append(fab); bpy.ops.object.shade_smooth(); parts.append(c)
for p in parts:
    for cc in p.users_collection: cc.objects.unlink(p)
    col.objects.link(p)
    bpy.context.view_layer.objects.active=p; bpy.ops.object.modifier_add(type='COLLISION'); p.collision.thickness_outer=0.012; p.collision.cloth_friction=8
# room
fl=box("Floor",(0,0,-0.005),(6,6,0.01),0,wood); bpy.context.view_layer.objects.active=fl; bpy.ops.object.modifier_add(type='COLLISION')
box("Wall_Back",(0,1.2,1.5),(6,0.05,3),0,wall)
box("Wall_Side",(1.8,0,1.5),(0.05,6,3),0,wall)
# throw source (construction input), dropped over right arm
bpy.ops.mesh.primitive_grid_add(x_subdivisions=60,y_subdivisions=45,size=1,location=(0.32,-0.28,0.716))
t=bpy.context.object; t.name="Throw_SimSource"; t.scale=(0.95,1.0,1); bpy.ops.object.transform_apply(scale=True)
vg=t.vertex_groups.new(name="PinArmTop")
vg.add([v.index for v in t.data.vertices if abs(v.co.x-0.04)<0.03 and v.co.y>-0.2],1.0,'REPLACE')
t.rotation_euler=(0,0,math.radians(4))
t.data.materials.append(throwm)
cl=t.modifiers.new("Cloth","CLOTH"); s=cl.settings
s.quality=10; s.mass=0.4; s.tension_stiffness=20; s.compression_stiffness=20; s.bending_stiffness=0.08
s.air_damping=1.5; s.vertex_group_mass='PinArmTop'
cl.collision_settings.distance_min=0.008; cl.collision_settings.collision_quality=5; cl.collision_settings.use_self_collision=True; cl.collision_settings.self_distance_min=0.003
cl.collision_settings.friction=10
cl.point_cache.frame_start=1; cl.point_cache.frame_end=70
sc.frame_start=1; sc.frame_end=70
bpy.context.view_layer.update()
for f in range(1,71): sc.frame_set(f)
# freeze result as editable mesh
dg=bpy.context.evaluated_depsgraph_get(); ev=t.evaluated_get(dg)
me=bpy.data.meshes.new_from_object(ev); fin=bpy.data.objects.new("Throw",me); sc.collection.objects.link(fin)
fin.matrix_world=t.matrix_world.copy()
so=fin.modifiers.new("Solidify","SOLIDIFY"); so.thickness=0.006; so.offset=0
fin.modifiers.new("Subsurf","SUBSURF").levels=1
for p in me.polygons: p.use_smooth=True
t.hide_render=True; t.hide_viewport=True
sc.frame_set(70)
# camera + lights
cd=bpy.data.cameras.new("Cam"); cd.lens=50; cam=bpy.data.objects.new("Camera",cd); sc.collection.objects.link(cam)
cam.location=(1.35,-1.25,1.15)
tgt=bpy.data.objects.new("CamTarget",None); sc.collection.objects.link(tgt); tgt.location=(0.36,-0.05,0.5)
c=cam.constraints.new("TRACK_TO"); c.target=tgt; c.track_axis='TRACK_NEGATIVE_Z'; c.up_axis='UP_Y'
sc.camera=cam
ld=bpy.data.lights.new("Key","AREA"); ld.energy=150; ld.size=1.2
k=bpy.data.objects.new("Key",ld); sc.collection.objects.link(k); k.location=(1.2,-1.6,2.0)
kc=k.constraints.new("TRACK_TO"); kc.target=tgt; kc.track_axis='TRACK_NEGATIVE_Z'; kc.up_axis='UP_Y'
fd=bpy.data.lights.new("Fill","AREA"); fd.energy=80; fd.size=2
f=bpy.data.objects.new("Fill",fd); sc.collection.objects.link(f); f.location=(-1.0,-1.5,1.4)
fc=f.constraints.new("TRACK_TO"); fc.target=tgt; fc.track_axis='TRACK_NEGATIVE_Z'; fc.up_axis='UP_Y'
w=bpy.data.worlds.new("World"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.5,0.5,0.52,1); w.node_tree.nodes["Background"].inputs[1].default_value=0.3
sc.render.engine='CYCLES'; sc.render.resolution_x=640; sc.render.resolution_y=480; sc.cycles.samples=128; sc.cycles.use_denoising=True
sc.view_settings.view_transform='AgX'
bpy.ops.wm.save_as_mainfile(filepath=OUT+"/scene.blend")
# zmin check
import mathutils
vs=[fin.matrix_world@v.co for v in me.vertices]
print("THROW zmin",min(v.z for v in vs),"zmax",max(v.z for v in vs))
# low-res probe
sc.render.resolution_percentage=40; sc.cycles.samples=24
sc.render.filepath=OUT+"/probe_lowres.png"; bpy.ops.render.render(write_still=True)
sc.render.resolution_percentage=100; sc.cycles.samples=128
bpy.ops.wm.save_as_mainfile(filepath=OUT+"/scene.blend")
