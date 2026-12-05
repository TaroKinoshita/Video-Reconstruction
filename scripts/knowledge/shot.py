import bpy,sys,runpy
from pathlib import Path
src,out=sys.argv[sys.argv.index('--')+1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
runpy.run_path(src,run_name='__main__')
sc=bpy.context.scene
sc.render.engine='CYCLES'
p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.get_devices()
for d in p.devices:d.use=d.type=='OPTIX'
sc.cycles.device='GPU';sc.cycles.samples=160;sc.cycles.use_denoising=True
sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage=1280,800,100
sc.render.image_settings.file_format='JPEG';sc.render.filepath=out
bpy.ops.render.render(write_still=True)
print('RENDERED',len(bpy.data.objects),'objects')
