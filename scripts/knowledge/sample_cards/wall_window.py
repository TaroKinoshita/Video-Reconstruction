# Aged plaster wall (painted image: broad mottling, stains, dirt toward floor and corner) + window with a painted city view.
import bpy, math, numpy as np, os
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; D = os.path.dirname(__file__)
def noise(H, W, scale, seed):
    g = np.random.default_rng(seed).random((int(H / scale) + 2, int(W / scale) + 2)).astype(np.float32)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); yi, xi = y / scale, x / scale; y0, x0 = yi.astype(int), xi.astype(int); fy, fx = yi - y0, xi - x0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    return (g[y0, x0] * (1 - fx) + g[y0, x0 + 1] * fx) * (1 - fy) + (g[y0 + 1, x0] * (1 - fx) + g[y0 + 1, x0 + 1] * fx) * fy
def fbm(H, W, scales, seed): return sum(noise(H, W, s, seed + i) / (i + 1) for i, s in enumerate(scales)) / sum(1 / (i + 1) for i in range(len(scales)))
def image(name, arr):
    H, W = arr.shape[:2]; im = bpy.data.images.new(name, W, H)
    im.pixels.foreach_set(np.concatenate([arr[::-1], np.ones((H, W, 1))], 2).astype(np.float32).ravel())
    im.filepath_raw = os.path.join(D, name + '.png'); im.file_format = 'PNG'; im.save(); return im  # a generated image must be saved (or packed after saving) to render
# wall: 4 m x 2.7 m at ~256 px/m
H, W = 700, 1024; y, x = np.mgrid[0:H, 0:W].astype(np.float32); v, u = y / H, x / W   # v=0 top
base = fbm(H, W, (180, 60, 20), 1); fine = fbm(H, W, (4, 2), 9)
wall = np.array([.62, .55, .45], np.float32) * (.86 + .22 * base[..., None])            # warm old paint, mottled
for cx, cy, rx, ry in [(.15, .25, .12, .2), (.7, .1, .2, .06), (.85, .55, .06, .25)]:     # water stains, faint
    m = np.exp(-(((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2)) * np.clip((noise(H, W, 30, 5) - .3) * 3, 0, 1); wall *= (1 - .14 * m[..., None])
wall *= (1 - .3 * np.clip((v - .75) / .25, 0, 1) ** 2)[..., None]                       # dirt toward the floor
wall *= (1 - .12 * np.exp(-u / .05))[..., None]                                          # darker into the corner
wall += (fine - .5)[..., None] * .03
WALL = image("WallPlaster", np.clip(wall, 0, 1))
# view outside: sky gradient + sun glow, three layers of buildings fading with haze, window grids with a few lit
VH, VW = 900, 1200; y, x = np.mgrid[0:VH, 0:VW].astype(np.float32); t = y / VH
sky = np.array([.42, .5, .62]) * (1 - t[..., None]) + np.array([.95, .78, .55]) * t[..., None]
sky += np.array([1, .8, .5]) * np.exp(-(((x - VW * .2) / VW) ** 2 + ((y - VH * .55) / VH) ** 2) / .04)[..., None] * .5
view = sky.astype(np.float32); rng = np.random.default_rng(2)
for layer, (top, col, haze) in enumerate([(.30, (.55, .5, .48), .55), (.42, (.42, .32, .25), .3), (.55, (.30, .2, .14), .08)]):
    xs = np.cumsum(rng.uniform(.08, .2, 20)) * VW; xs = np.concatenate([[0], xs]); c = np.array(col)
    for i in range(len(xs) - 1):
        x0, x1 = int(xs[i]), int(min(xs[i + 1], VW)); ty = int(VH * (top + rng.uniform(-.06, .06)))
        if x0 >= VW: break
        blk = np.broadcast_to(c * rng.uniform(.85, 1.15), (VH - ty, x1 - x0, 3)).copy()
        sy, sx = int(rng.integers(16, 26)), int(rng.integers(12, 20)); yy, xx = np.mgrid[0:VH - ty, 0:x1 - x0]; win = ((yy % sy) > sy * .35) & ((yy % sy) < sy * .8) & ((xx % sx) > sx * .3) & ((xx % sx) < sx * .75) & (yy > 14)
        lit = rng.random(((VH - ty) // sy + 1, (x1 - x0) // sx + 1)) < .12
        blk[win] = blk[win] * .45; L = win & lit[yy // sy, xx // sx]; blk[L] = np.array([1., .78, .45])
        view[ty:, x0:x1] = blk * (1 - haze) + sky[ty:, x0:x1] * haze
for _ in range(3): view = (view + np.roll(view, 2, 0) + np.roll(view, -2, 0) + np.roll(view, 2, 1) + np.roll(view, -2, 1)) / 5  # soft focus through old glass
VIEW = image("WindowView", np.clip(view, 0, 1))
def mat_img(name, im, rough=.9, emit=False, bump=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = im
    if name == "Plaster":  # wall box: Generated x -> u, z -> v (no UV step)
        tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); cmb = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs[0], cmb.inputs[0]); nt.links.new(sep.outputs[2], cmb.inputs[1]); nt.links.new(cmb.outputs[0], tx.inputs[0])
    if emit:
        out = nt.nodes["Material Output"]; e = nt.nodes.new("ShaderNodeEmission"); e.inputs[1].default_value = 1.6
        nt.links.new(tx.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], out.inputs[0]); return m
    nt.links.new(tx.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough
    if bump:
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60; bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        nt.links.new(nz.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m
def plain(name, col, rough=.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; return m
# wall (y=0 plane, x 0..4, z 0..2.7) with a window hole by boolean
bpy.ops.mesh.primitive_cube_add(location=(2, .06, 1.35), scale=(2, .06, 1.35)); wl = bpy.context.object; wl.name = "Wall"
bpy.ops.object.transform_apply(scale=True); bpy.ops.mesh.primitive_cube_add(location=(2.2, .06, 1.45), scale=(.6, .3, .7)); hole = bpy.context.object
bo = wl.modifiers.new("hole", "BOOLEAN"); bo.object = hole; hole.hide_render = True; hole.hide_viewport = True
bpy.context.view_layer.objects.active = wl; bpy.ops.object.modifier_apply(modifier="hole")
wl.data.materials.clear(); wl.data.materials.append(mat_img("Plaster", WALL, .9, bump=.05))  # boolean apply leaves an empty slot 0
bpy.ops.mesh.primitive_cube_add(location=(2, -.005, .06), scale=(2, .012, .06)); bpy.context.object.name = "Skirting"; bpy.context.object.data.materials.append(plain("Paint", (.75, .72, .64), .4))
fr = plain("Frame", (.85, .83, .78), .4)
for nm, loc, sc_ in [("Frame_T", (2.2, .0, 2.13), (.62, .05, .03)), ("Frame_B", (2.2, -.02, .77), (.66, .09, .03)), ("Frame_L", (1.6, 0, 1.45), (.03, .05, .7)), ("Frame_R", (2.8, 0, 1.45), (.03, .05, .7)), ("Mullion", (2.2, .06, 1.45), (.015, .02, .68)), ("Transom", (2.2, .06, 1.6), (.6, .02, .015))]:
    bpy.ops.mesh.primitive_cube_add(location=loc, scale=sc_); bpy.context.object.name = nm; bpy.context.object.data.materials.append(fr)
bpy.ops.mesh.primitive_plane_add(size=1, location=(2.2, 8, 2.0), rotation=(math.pi / 2, 0, 0)); bd = bpy.context.object; bd.name = "WindowView"; bd.scale = (12, 9, 1)
bd.data.materials.append(mat_img("View", VIEW, emit=True)); bd.visible_shadow = False   # a backdrop must not shade the room
bpy.ops.mesh.primitive_plane_add(size=10, location=(2, -3, 0)); bpy.context.object.data.materials.append(plain("Floor", (.18, .1, .05), .5))
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(75), 0, math.radians(200))); s = bpy.context.object.data; s.energy = 2; s.color = (1, .8, .55)
bpy.ops.object.light_add(type="AREA", location=(2, -3, 2.4)); a = bpy.context.object.data; a.energy = 90; a.size = 3
sc.world = bpy.data.worlds.new("W"); sc.world.use_nodes = True; sc.world.node_tree.nodes["Background"].inputs[1].default_value = .2
bpy.ops.object.camera_add(location=(1.2, -3.6, 1.55)); cam = bpy.context.object; sc.camera = cam; cam.rotation_euler = (math.radians(88), 0, math.radians(-12)); cam.data.lens = 26
sc.render.engine = "CYCLES"; sc.cycles.samples = 64; sc.cycles.device = "GPU"; sc.render.resolution_x, sc.render.resolution_y = 960, 540
sc.render.filepath = os.path.join(D, "wall_window.png"); bpy.ops.render.render(write_still=True)
