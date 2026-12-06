# Houseplant test: petioles as tapered tubes, broad leaves with a folded midrib and drooping tip, all leaves in one mesh.
import bpy, math, random
from mathutils import Vector, Quaternion
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; rng = random.Random(3)
def mat(name, col, rough=.5, sss=0.0, trans=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Transmission Weight"].default_value = trans
    return m
LEAF = [mat(f"Leaf{i}", c, .45, .15) for i, c in enumerate([(.03, .12, .03), (.05, .17, .04), (.08, .2, .05), (.04, .1, .035)])]
STEM = mat("Stem", (.12, .2, .06), .6); POT = mat("Pot", (.35, .14, .07), .8); SOIL = mat("Soil", (.05, .035, .02), 1)
def tube(name, pts, r0, r1, m):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r0; cu.bevel_resolution = 2
    sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1); sp.use_endpoint_u = True; sp.order_u = 3
    for i, p in enumerate(pts): sp.points[i].co = (*p, 1); sp.points[i].radius = 1 + (r1 / r0 - 1) * i / (len(pts) - 1)
    o = bpy.data.objects.new(name, cu); o.data.materials.append(m); sc.collection.objects.link(o); return o
V, F, FM = [], [], []
def leaf(p0, d, length, width, mi, roll, droop=.35, fold=.18, n_seg=6):
    """Leaf with outline (sin profile, pointed), V-fold along the midrib, tip bent down by droop."""
    d = d.normalized(); side = d.cross(Vector((0, 0, 1)))
    side = (side if side.length > 1e-3 else d.cross(Vector((1, 0, 0)))).normalized(); side = Quaternion(d, roll) @ side
    up = side.cross(d).normalized(); rows = []
    for i in range(n_seg + 1):
        t = i / n_seg; w = width * math.sin(math.pi * min(t * 1.15, 1)) ** .8 * (1 - .15 * t)
        c = p0 + d * (length * t) - Vector((0, 0, 1)) * (droop * length * t * t)  # tip hangs
        rows.append([c - side * w / 2 + up * (fold * w), c, c + side * w / 2 + up * (fold * w)])
    b = len(V)
    for r in rows: V.extend(r)
    for i in range(n_seg):
        for j in range(2):
            a = b + i * 3 + j; F.append((a, a + 1, a + 4, a + 3)); FM.append(mi)
H, R = 0.9, 0.16
bpy.ops.mesh.primitive_cylinder_add(radius=R, depth=.3, location=(0, 0, .15), vertices=48); pot = bpy.context.object; pot.name = "Plant_Pot"; pot.data.materials.append(POT)
pot.modifiers.new("b", "BEVEL").width = .01; s = pot.modifiers.new("s", "SOLIDIFY")
bpy.ops.mesh.primitive_cylinder_add(radius=R * .93, depth=.01, location=(0, 0, .27), vertices=48); bpy.context.object.name = "Plant_Soil"; bpy.context.object.data.materials.append(SOIL)
for k in range(26):
    a = k * 2.39996 + rng.uniform(-.3, .3); out = Vector((math.cos(a), math.sin(a), 0))
    h = H * rng.uniform(.3, 1.0); p0 = Vector((0, 0, .27)) + out * .02
    mid = p0 + out * R * .4 + Vector((0, 0, h * .6)); tip = p0 + out * R * rng.uniform(1.0, 2.2) + Vector((0, 0, h))
    tube(f"Plant_Stem{k}", [p0, mid, tip], .006, .003, STEM)
    L = H * rng.uniform(.28, .42)
    leaf(tip, out * .9 + Vector((0, 0, rng.uniform(-.1, .5))), L, L * rng.uniform(.6, .8), rng.randrange(4), rng.uniform(-.4, .4), droop=rng.uniform(.15, .45))
bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=.014, location=(0, 0, .3)); bpy.context.object.name = "Plant_PotRim"; bpy.context.object.data.materials.append(POT)
me = bpy.data.meshes.new("Plant_Leaves"); me.from_pydata(V, [], F)
for m in LEAF: me.materials.append(m)
for f, mi in zip(me.polygons, FM): f.material_index = mi; f.use_smooth = True
o = bpy.data.objects.new("Plant_Leaves", me); sc.collection.objects.link(o)
o.modifiers.new("sol", "SOLIDIFY").thickness = .0015; o.modifiers.new("sub", "SUBSURF").levels = 1
bpy.ops.mesh.primitive_plane_add(size=6); bpy.context.object.data.materials.append(mat("Floor", (.25, .17, .1), .6))
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 1.2, 3), rotation=(math.pi / 2, 0, 0)); bpy.context.object.data.materials.append(mat("Wall", (.6, .55, .48), .9))
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(60), 0, math.radians(-40))); bpy.context.object.data.energy = 3; bpy.context.object.data.angle = .05
sc.world = bpy.data.worlds.new("W"); sc.world.use_nodes = True; sc.world.node_tree.nodes["Background"].inputs[1].default_value = .4
bpy.ops.object.camera_add(location=(0, -2.4, 1.0)); cam = bpy.context.object; sc.camera = cam
cam.rotation_euler = (Vector((0, 0, .6)) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 45
sc.render.engine = "CYCLES"; sc.cycles.samples = 64; sc.cycles.device = "GPU"; sc.render.resolution_x, sc.render.resolution_y = 640, 640
import os; sc.render.filepath = os.path.join(os.path.dirname(bpy.data.filepath or __file__), "plant.png")
bpy.ops.render.render(write_still=True)
