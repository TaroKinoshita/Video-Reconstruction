# Rug test: pattern painted with numpy into an image (no PIL), used as Base Color, wool by fine noise bump.
import bpy, math, numpy as np, os
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
W, H = 1536, 1024; rng = np.random.default_rng(4)
y, x = np.mgrid[0:H, 0:W].astype(np.float32); u, v = x / W, y / H
C = {k: np.array(c, np.float32) / 255 for k, c in dict(field=(128, 32, 30), navy=(28, 36, 62), cream=(222, 205, 170), rust=(170, 74, 38), sage=(110, 120, 88), gold=(196, 150, 70)).items()}
def noise(scale, seed):
    g = np.random.default_rng(seed).random((int(H / scale) + 2, int(W / scale) + 2)).astype(np.float32)
    yi, xi = y / scale, x / scale; y0, x0 = yi.astype(int), xi.astype(int); fy, fx = yi - y0, xi - x0
    return (g[y0, x0] * (1 - fx) + g[y0, x0 + 1] * fx) * (1 - fy) + (g[y0 + 1, x0] * (1 - fx) + g[y0 + 1, x0 + 1] * fx) * fy
img = np.ones((H, W, 3), np.float32) * C["field"]
abrash = .5 + .5 * np.sin(v * math.tau * 5 + noise(120, 1) * 4)              # dye bands across the rug
img *= (.88 + .16 * abrash)[..., None]
def put(mask, col, a=1.0): global img; m = (np.clip(mask, 0, 1) * a)[..., None]; img = img * (1 - m) + col * m
bd = np.minimum(np.minimum(u, 1 - u) * W / H, np.minimum(v, 1 - v))             # distance to edge (in rug heights)
# field lattice of small florets: diamond grid, 4-petal shapes
gx, gy = (u * 18) % 1 - .5, (v * 12 + .5 * (np.floor(u * 18) % 2)) % 1 - .5
r, a = np.hypot(gx, gy), np.arctan2(gy, gx)
put((r < .22 * (.6 + .4 * np.abs(np.cos(2 * a)))) & (bd > .14), C["navy"], .8)
put((r < .08) & (bd > .14), C["gold"], .9)
put((np.abs(np.abs(gx) + np.abs(gy) - .45) < .03) & (bd > .14), C["cream"], .35)  # fine diamond lines
# medallion: scalloped ellipses in layers
cx, cy = (u - .5) * W / H, v - .5; rr = np.hypot(cx / .3, cy / .22); t = np.arctan2(cy, cx)
for s, col in [(1, "navy"), (.88, "cream"), (.8, "rust"), (.62, "navy"), (.45, "gold"), (.3, "field"), (.15, "cream")]:
    put(rr * (1 + .05 * np.sin(t * 28)) < s, C[col], .95)
# corner spandrels
for sx in (0, 1):
    for sy in (0, 1):
        ex, ey = np.abs(u - sx) * W / H / .3, np.abs(v - sy) / .2
        put((np.hypot(ex, ey) < 1) & (bd > .12), C["navy"], .9)
# border: three bands with a repeating motif in the wide band
put(bd < .12, C["navy"]); put((bd > .025) & (bd < .035), C["cream"]); put((bd > .095) & (bd < .105), C["cream"])
along = np.where(np.minimum(u, 1 - u) * W / H < np.minimum(v, 1 - v), v * 14, u * 21)
m = np.hypot((along % 1) - .5, (bd - .065) / .03 * .5); put((m < .32) & (bd > .035) & (bd < .095), C["rust"], .9)
put((m < .12) & (bd > .035) & (bd < .095), C["gold"])
img *= (.85 + .3 * noise(3, 7))[..., None] * (.93 + .1 * noise(40, 9))[..., None]   # knot grain and wear
img = np.clip(img, 0, 1)
im = bpy.data.images.new("RugPattern", W, H); im.pixels.foreach_set(np.concatenate([img[::-1], np.ones((H, W, 1), np.float32)], 2).astype(np.float32).ravel())
im.filepath_raw = os.path.join(os.path.dirname(__file__), "rug_pattern.png"); im.file_format = "PNG"; im.save()
m = bpy.data.materials.new("Rug"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = im; nt.links.new(tx.outputs[0], b.inputs["Base Color"])
b.inputs["Roughness"].default_value = .95; b.inputs["Sheen Weight"].default_value = .3
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 900; bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .25
nt.links.new(nz.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, .006)); rug = bpy.context.object; rug.name = "Rug"; rug.scale = (2.4, 1.6, 1); rug.data.materials.append(m)
rug.modifiers.new("t", "SOLIDIFY").thickness = .012; bv = rug.modifiers.new("b", "BEVEL"); bv.width = .004
fl = bpy.data.materials.new("Floor"); fl.use_nodes = True; fl.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.2, .12, .06, 1)
bpy.ops.mesh.primitive_plane_add(size=8); bpy.context.object.data.materials.append(fl)
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(55), 0, math.radians(30))); bpy.context.object.data.energy = 3
sc.world = bpy.data.worlds.new("W"); sc.world.use_nodes = True; sc.world.node_tree.nodes["Background"].inputs[1].default_value = .5
bpy.ops.object.camera_add(location=(0, -2.6, 1.6)); cam = bpy.context.object; sc.camera = cam; cam.rotation_euler = (math.radians(58), 0, 0); cam.data.lens = 32
sc.render.engine = "CYCLES"; sc.cycles.samples = 48; sc.cycles.device = "GPU"; sc.render.resolution_x, sc.render.resolution_y = 800, 500
sc.render.filepath = os.path.join(os.path.dirname(__file__), "rug.png"); bpy.ops.render.render(write_still=True)
