# Edit scene.blend in place: hollow shell, front-plate vents, chip material. Camera/lights/world untouched.
import bpy, math
OUT="C:/Users/kinos/OneDrive/デスクトップ/MyProject/Video-Reconstruction/runs/knowledge_pilot/kuse_retest/runs/A2_assisted"
NOISE_SCALE=float(__import__('os').environ.get('CHIP_SCALE','15')); THR=float(__import__('os').environ.get('CHIP_THR','0.54'))
sc=bpy.context.scene; shell=bpy.data.objects["FanShell"]
for m in list(shell.modifiers): shell.modifiers.remove(m)
# old rear cutters out
vc=bpy.data.collections["VentCutters"]
for o in list(vc.objects): bpy.data.objects.remove(o,do_unlink=True)
# capsule cutters on the front plate (x=+0.08), extending past both faces
for i,(y,z,ln) in enumerate([(0,0.05,0.05),(0,0.034,0.07),(0,-0.034,0.07),(0,-0.05,0.05)]):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.08,y,z))
    c=bpy.context.object; c.name=f"VentCut_{i}"; c.scale=(0.03,ln,0.009)
    bpy.ops.object.transform_apply(scale=True)
    bv=c.modifiers.new("Capsule","BEVEL"); bv.width=0.0044; bv.segments=6; bv.affect='EDGES'
    bv.limit_method='ANGLE'
    for col in c.users_collection: col.objects.unlink(c)
    vc.objects.link(c); c.display_type='WIRE'; c.hide_render=True
# modifier stack: rounded edge (chip-eligible slot 1) -> hollow -> vents -> small rim bevel (slot 1)
b=shell.modifiers.new("RoundEdge","BEVEL"); b.width=0.02; b.segments=8; b.limit_method='ANGLE'; b.material=1
s=shell.modifiers.new("Hollow","SOLIDIFY"); s.thickness=0.004; s.offset=-1
bo=shell.modifiers.new("Vents","BOOLEAN"); bo.operand_type='COLLECTION'; bo.collection=vc; bo.solver='EXACT'; bo.operation='DIFFERENCE'
r=shell.modifiers.new("SlotRim","BEVEL"); r.width=0.0012; r.segments=2; r.limit_method='ANGLE'; r.angle_limit=math.radians(60); r.material=1
# materials: same graph, Edge Band 0 / 1
def paint_mat(name, band):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes=True
    nt=m.node_tree; N=nt.nodes; L=nt.links; N.clear()
    out=N.new('ShaderNodeOutputMaterial')
    paint=N.new('ShaderNodeBsdfPrincipled'); paint.name="Paint"
    paint.inputs['Base Color'].default_value=(0.057,0.235,0.077,1); paint.inputs['Metallic'].default_value=0
    paint.inputs['Roughness'].default_value=0.38; paint.inputs['Coat Weight'].default_value=0.15
    metal=N.new('ShaderNodeBsdfPrincipled'); metal.name="BareMetal"
    metal.inputs['Base Color'].default_value=(0.62,0.62,0.6,1); metal.inputs['Metallic'].default_value=1; metal.inputs['Roughness'].default_value=0.3
    tc=N.new('ShaderNodeTexCoord'); noise=N.new('ShaderNodeTexNoise'); noise.name="ChipNoise"; noise.normalize=True
    noise.inputs['Scale'].default_value=NOISE_SCALE; noise.inputs['Detail'].default_value=6
    gt=N.new('ShaderNodeMath'); gt.name="ChipThreshold"; gt.operation='GREATER_THAN'; gt.inputs[1].default_value=THR
    eb=N.new('ShaderNodeValue'); eb.name="EdgeBand"; eb.outputs[0].default_value=band
    wear=N.new('ShaderNodeValue'); wear.name="WearEnable"; wear.outputs[0].default_value=1.0
    mul=N.new('ShaderNodeMath'); mul.operation='MULTIPLY'; mul2=N.new('ShaderNodeMath'); mul2.operation='MULTIPLY'
    mix=N.new('ShaderNodeMixShader')
    L.new(tc.outputs['Generated'],noise.inputs['Vector']); L.new(noise.outputs['Fac'],gt.inputs[0])
    L.new(gt.outputs[0],mul.inputs[0]); L.new(eb.outputs[0],mul.inputs[1])
    L.new(mul.outputs[0],mul2.inputs[0]); L.new(wear.outputs[0],mul2.inputs[1])
    L.new(mul2.outputs[0],mix.inputs['Fac']); L.new(paint.outputs[0],mix.inputs[1]); L.new(metal.outputs[0],mix.inputs[2])
    L.new(mix.outputs[0],out.inputs['Surface']); return m
shell.data.materials.clear()
shell.data.materials.append(paint_mat("GreenPaint_Body",0.0)); shell.data.materials.append(paint_mat("GreenPaint_EdgeBand",1.0))
for p in shell.data.polygons: p.material_index=0
# dark internal backing
if "VentBacking" not in bpy.data.objects:
    bpy.ops.mesh.primitive_cylinder_add(radius=0.07, depth=0.003, location=(0.055,0,0), rotation=(0,math.radians(90),0))
    bk=bpy.context.object; bk.name="VentBacking"
    dm=bpy.data.materials.new("InteriorDark"); dm.use_nodes=True; pb=dm.node_tree.nodes['Principled BSDF']
    pb.inputs['Base Color'].default_value=(0.01,0.01,0.01,1); pb.inputs['Roughness'].default_value=0.8; bk.data.materials.append(dm)
# smooth with sharp-angle split
bpy.context.view_layer.objects.active=shell; shell.select_set(True)
try: bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
except Exception as e: print("autosmooth",e)
seam=bpy.data.objects["SideSeam"]; seam.location.x=0.0
bpy.ops.wm.save_as_mainfile(filepath=OUT+"/scene.blend")
