"""Making-of: starts in the film camera, flies out over the 3D scene (scene frozen at one frame). blender -b scene.blend --python this -- OUT_DIR FRAME N WIDTH   Also writes fly.json: the film camera point and the four corners of its picture, as seen in every picture (0..1, y down), for the 2D overlay. The .blend is not saved."""
import bpy, sys, json, math
from pathlib import Path; from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view as wv
a = sys.argv[sys.argv.index("--")+1:]; out = Path(a[0]); F, N, W = int(a[1]), int(a[2]), int(a[3]); s = bpy.context.scene; r = s.render; s.frame_set(F); f0 = s.camera; M = f0.matrix_world.copy(); fw, fh = r.resolution_x, r.resolution_y
r.engine = "BLENDER_WORKBENCH"; h = s.display.shading; h.light = "STUDIO"; h.color_type = "MATERIAL"; h.show_shadows = True; h.show_cavity = True; h.cavity_type = "BOTH"; s.display.render_aa = "8"; s.view_settings.view_transform = "Standard"
if s.world: s.world.color = (.012, .014, .014)
f = f0.data.lens/f0.data.sensor_width*fw; cd = bpy.data.cameras.new("v"); o = bpy.data.objects.new("v", cd); s.collection.objects.link(o); s.camera = o; cd.sensor_width = 36; cd.clip_end = 500; H = W*9//16; r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100; l0 = f*(H/fh)/W*36; r.image_settings.file_format = "PNG"
C = M.translation; d = 6.5; w = fw/f*d/2; k = fh/f*d/2; P = [C]+[M @ Vector((x, y, -d)) for x, y in ((-w, k), (w, k), (w, -k), (-w, -k))]
p1, p2 = Vector((1.5, -21, 13)), Vector((13, -31, 17)); q0 = M.to_quaternion(); T0 = M @ Vector((0, 0, -d)); T1 = Vector((-1, -9, 0)); up0 = q0; J = {}
for i in range(N):
    t = i/(N-1); e = t*t*t*(t*(6*t-15)+10); p = C*(1-e)**2+p1*2*e*(1-e)+p2*e*e; L = ((T0*(1-e)+T1*e)-p).to_track_quat("-Z", "Y"); o.matrix_world = Matrix.Translation(p) @ q0.slerp(L, min(1, e*12)).to_matrix().to_4x4(); cd.lens = l0*(1-e)+26*e; bpy.context.view_layer.update()
    J[i] = [[c.x, 1-c.y, c.z] for c in (wv(s, o, v) for v in P)]; r.filepath = str(out/f"{i:04d}.png")
    if not Path(r.filepath).exists(): bpy.ops.render.render(write_still=True)
(out/"fly.json").write_text(json.dumps(J)); print("FLY done")
