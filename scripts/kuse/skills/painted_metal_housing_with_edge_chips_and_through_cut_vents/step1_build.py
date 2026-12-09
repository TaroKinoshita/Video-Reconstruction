import bpy, math
OUT="C:/Users/kinos/OneDrive/デスクトップ/MyProject/Video-Reconstruction/runs/knowledge_pilot/kuse_retest/runs/A2_assisted"
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc=bpy.context.scene
# Shell: cylinder along X with bevelled rounded edges
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.09, depth=0.16, rotation=(0,math.radians(90),0))
shell=bpy.context.object; shell.name="FanShell"
b=shell.modifiers.new("RoundEdge","BEVEL"); b.width=0.03; b.segments=8; b.limit_method='ANGLE'
# Vents: slot cutters on the rear cap (boolean, editable)
vc=bpy.data.collections.new("VentCutters"); sc.collection.children.link(vc)
for i in range(5):
    z=-0.04+i*0.02
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.08,0,z))
    c=bpy.context.object; c.name=f"VentCut_{i}"; c.scale=(0.03,0.09,0.008)
    for col in c.users_collection: col.objects.unlink(c)
    vc.objects.link(c); c.display_type='WIRE'; c.hide_render=True
bpy.ops.mesh.primitive_cube_add(size=1); dummy=bpy.context.object  # placeholder removed below
bpy.data.objects.remove(dummy)
bo=shell.modifiers.new("Vents","BOOLEAN"); bo.operand_type='COLLECTION'; bo.collection=vc; bo.solver='EXACT'
shell.modifiers.move(1,0)  # boolean before bevel? keep bevel after: order Vents, RoundEdge
bpy.ops.object.shade_smooth()
# Side seam: thin dark groove ring
bpy.ops.mesh.primitive_torus_add(major_radius=0.0905, minor_radius=0.0018, location=(0.015,0,0), rotation=(0,math.radians(90),0), major_segments=96)
seam=bpy.context.object; seam.name="SideSeam"; bpy.ops.object.shade_smooth()
# Front stub / shaft
bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=0.05, location=(0.1,0,0), rotation=(0,math.radians(90),0))
shaft=bpy.context.object; shaft.name="Shaft"
# Paint material
m=bpy.data.materials.new("GreenPaint_Chipped"); m.use_nodes=True
nt=m.node_tree; N=nt.nodes; L=nt.links; N.clear()
out=N.new('ShaderNodeOutputMaterial')
paint=N.new('ShaderNodeBsdfPrincipled'); paint.name="Paint"
paint.inputs['Base Color'].default_value=(0.06,0.22,0.10,1); paint.inputs['Roughness'].default_value=0.35
paint.inputs['Coat Weight'].default_value=0.3
metal=N.new('ShaderNodeBsdfPrincipled'); metal.name="BareMetal"
metal.inputs['Base Color'].default_value=(0.6,0.6,0.6,1); metal.inputs['Metallic'].default_value=1; metal.inputs['Roughness'].default_value=0.4
mix=N.new('ShaderNodeMixShader')
# chip mask: edge wear (geometry pointiness via AO inverted) * noise
ao=N.new('ShaderNodeAmbientOcclusion'); ao.inside=True; ao.samples=8; ao.inputs['Distance'].default_value=0.01
noise=N.new('ShaderNodeTexNoise'); noise.name="ChipNoise"; noise.inputs['Scale'].default_value=60; noise.inputs['Detail'].default_value=8
mul=N.new('ShaderNodeMath'); mul.operation='MULTIPLY'
inv=N.new('ShaderNodeMath'); inv.operation='SUBTRACT'; inv.inputs[0].default_value=1.0
ramp=N.new('ShaderNodeValToRGB'); ramp.name="ChipThreshold"
ramp.color_ramp.elements[0].position=0.30; ramp.color_ramp.elements[1].position=0.34
L.new(ao.outputs['AO'],inv.inputs[1]); L.new(inv.outputs[0],mul.inputs[0]); L.new(noise.outputs['Fac'],mul.inputs[1])
L.new(mul.outputs[0],ramp.inputs['Fac'])
L.new(ramp.outputs['Color'],mix.inputs['Fac']); L.new(paint.outputs[0],mix.inputs[1]); L.new(metal.outputs[0],mix.inputs[2])
L.new(mix.outputs[0],out.inputs['Surface'])
shell.data.materials.append(m)
dk=bpy.data.materials.new("SeamDark"); dk.use_nodes=True; dk.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0.02,0.05,0.03,1)
seam.data.materials.append(dk)
st=bpy.data.materials.new("Steel"); st.use_nodes=True; p=st.node_tree.nodes['Principled BSDF']; p.inputs['Metallic'].default_value=1; p.inputs['Roughness'].default_value=0.3
shaft.data.materials.append(st)
# Studio: backdrop
bpy.ops.mesh.primitive_plane_add(size=3, location=(0,0,-0.09)); fl=bpy.context.object; fl.name="Backdrop"
gm=bpy.data.materials.new("StudioGrey"); gm.use_nodes=True; gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0.35,0.35,0.35,1)
fl.data.materials.append(gm)
# Camera three-quarter close
bpy.ops.object.camera_add(location=(0.38,-0.42,0.22)); cam=bpy.context.object; cam.name="Camera"; cam.data.lens=55
t=cam.constraints.new('TRACK_TO'); bpy.ops.object.empty_add(location=(0,0,0)); tgt=bpy.context.object; tgt.name="CamTarget"; t.target=tgt
sc.camera=cam
def area(name,loc,e,size):
    bpy.ops.object.light_add(type='AREA',location=loc); l=bpy.context.object; l.name=name; l.data.energy=e; l.data.size=size
    c=l.constraints.new('TRACK_TO'); c.target=tgt
area("Key",(0.5,-0.4,0.6),14,0.6); area("Fill",(-0.5,-0.5,0.3),4,0.8); area("Rim",(-0.3,0.6,0.5),8,0.5)
w=bpy.data.worlds.new("W"); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.05,0.05,0.05,1)
sc.render.engine='CYCLES'; sc.render.resolution_x=640; sc.render.resolution_y=480
sc.cycles.samples=128; sc.cycles.use_denoising=True
sc.view_settings.view_transform='AgX'
p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='OPTIX'; p.get_devices(); [setattr(d,'use',True) for d in p.devices]; sc.cycles.device='GPU'
bpy.ops.wm.save_as_mainfile(filepath=OUT+"/scene.blend")
