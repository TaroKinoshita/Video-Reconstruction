"""Dance room with mannequins: picture and shot.
blender -b runs/f062_final/scene_t2.blend -P scripts/dance/render.py -- [--frames 1-296 | 1,25,57] [--scale 100] [--samples 48] [--engine cycles|eevee] [--part 1/2] [--dir render] [--cloth dress.npz suit.npz] [--redo] [--save FILE.blend]
Finished frames are skipped. The room's .blend is only read. Film | render and the movies: scripts/dance/render_movie.py"""
import argparse, os, sys, time
from pathlib import Path
import bpy, bmesh, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
sys.path.insert(0, str(Path(__file__).parent)); import render_art as art
p = argparse.ArgumentParser(); A = p.add_argument; A("--frames", default="1-296"); A("--scale", type=int, default=100); A("--samples", type=int, default=24); A("--engine", default="cycles"); A("--part", default="1/1"); A("--dir", default="render"); A("--cloth", nargs="*", default=["dress.npz", "suit.npz"]); A("--people", default=""); A("--redo", action="store_true"); A("--allow-old", action="store_true"); A("--save", default=""); A("--side", type=float, default=0.); A("--cpu", action="store_true"); A("--seed", type=int, default=7); A("--threshold", type=float, default=.02); A("--exposure", type=float, default=.35)
a = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []); D = Path("runs/dance"); OUT = D / a.dir; OUT.mkdir(parents=True, exist_ok=True)
fr = [f for q in a.frames.split(",") for f in (range(int(q.split("-")[0]), int(q.split("-")[1]) + 1) if "-" in q else [int(q)])]; pi, pn = map(int, a.part.split("/")); fr = fr[len(fr) * (pi - 1) // pn:len(fr) * pi // pn]
name = lambda f: OUT / f"{f:04d}.png"
if not a.redo: fr = [f for f in fr if not name(f).exists()]
if not fr and not a.save: print("RENDER nothing left"); sys.exit()
t0 = time.time(); s = bpy.context.scene; r = s.render

# ---------------------------------------------------------------- people and clothes
P = np.load(D / (a.people or ("people2.npz" if (D / "people2.npz").exists() else "people.npz"))); M = {}                     # name -> [verts per frame, faces, uv]
for k in P.files:
    if k.endswith("_f"): M[k[:-2]] = [P[k[:-2] + "_v"], P[k], None]
def sleeves(V, F, length=.2):
    """the two lower sleeves of a whole shirt, measured along the cloth from the wrists: they fill the gap when the jacket sleeve rides up over separate cuffs"""
    import heapq
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, k = np.unique(E, axis=0, return_counts=True); v = V[len(V) // 2]; near = {}
    for i, j in u: L = float(np.linalg.norm(v[i] - v[j])); near.setdefault(int(i), []).append((int(j), L)); near.setdefault(int(j), []).append((int(i), L))
    rim = {}
    for i, j in u[k == 1]: rim.setdefault(int(i), []).append(int(j)); rim.setdefault(int(j), []).append(int(i))
    loops, seen = [], set()
    for i in rim:
        if i in seen: continue
        st, L = [i], []; seen.add(i)
        while st:
            c = st.pop(); L.append(c); new = [x for x in rim[c] if x not in seen]; seen.update(new); st += new
        loops.append(L)
    loops = sorted((L for L in loops if len(L) > 12), key=lambda L: np.linalg.norm(np.ptp(v[L], axis=0)))[:2]; d = {i: 0. for L in loops for i in L}; h = [(0., i) for i in d]
    while h:
        c, i = heapq.heappop(h)
        for j, L in near[i] if c <= d[i] else []:
            if c + L < min(d.get(j, 9), length): d[j] = c + L; heapq.heappush(h, (c + L, j))
    keep = np.zeros(len(v), bool); keep[list(d)] = True; F = F[keep[F].all(1)]; i, G = np.unique(F, return_inverse=True); return [V[:, i], G.reshape(-1, 3), None]
def rings(v): n, R_, C, _ = v.shape; I = np.arange(R_ * C).reshape(R_, C); J = np.roll(I, -1, 1); return [v.reshape(n, -1, 3), np.stack([I[:-1], I[1:], J[1:], J[:-1]], -1).reshape(-1, 4), None]
SHIRT = M.get("man_0_top")
for c in a.cloth:
    if not (D / c).exists():
        if a.allow_old: print("RENDER no", c, "- old costume used"); continue
        print("RENDER stopped: no", c, "(--allow-old uses the old costume)"); sys.exit(1)
    U = np.load(D / c)
    if "v" in U.files: M["woman_0_skirt"] = rings(U["v"]); M["woman_0_petticoat"] = rings(U["petti"]) if "petti" in U.files else M["woman_0_petticoat"]
    for k in U.files:
        if k.endswith("_v"): M[k[:-2]] = [U[k], U[k[:-2] + "_f"], U[k[:-2] + "_uv"] if k[:-2] + "_uv" in U.files else None]
    for k in (U["hide"] if "hide" in U.files else []): M.pop(str(k), None)
if SHIRT and "man_0_top" in M and len(M["man_0_top"][1]) < len(SHIRT[1]) / 3: M["man_0_shirtsleeves"] = sleeves(*SHIRT[:2])
for c in list(bpy.data.collections):
    if c.name.startswith(("man_cut", "woman_cut")):
        for o in list(c.objects): bpy.data.objects.remove(o, do_unlink=True)
short = {k: len(m[0]) for k, m in M.items() if fr and len(m[0]) < max(fr)}
if short: print("RENDER stopped: these clothes have too few frames for frame", max(fr), short); sys.exit(1)      # clothes left behind while the body moves on
REST = min(240, min(len(m[0]) for m in M.values()) - 1); N = {k: len(m[0]) for k, m in M.items()}; at = lambda k, f: M[k][0][min(f - 1, N[k] - 1)].astype(np.float32)


def down(n, v, F, uv):
    """distance along the cloth from its top edge, in metres: where the stripes go"""
    if uv is not None:                           # metres per unit of uv, from the cloth itself
        q = np.concatenate([F[:, [0, 1]], F[:, [1, 2]]]); e = uv[q[:, 0]] - uv[q[:, 1]]; L = ((v[q[:, 0]] - v[q[:, 1]]) ** 2).sum(1); g = np.abs(e).max(1) < .4; k = np.linalg.lstsq(e[g] ** 2, L[g], rcond=None)[0]; return uv[:, 1] * np.sqrt(max(k[1], 1e-6))
    na = int(F[0][1] - F[0][0])
    if ("skirt" in n or "petticoat" in n) and na > 8 and len(v) % na == 0:         # rings, first one at the waist
        g = v.reshape(-1, na, 3); return np.repeat(np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(g, axis=0), axis=2).mean(1))]), na)
    return v[:, 2].max() - v[:, 2]


def covered(n, by, reach, deep=.025, edge=.02, looks=7):
    """points of n that lie under the garments `by` on every one of a few frames: their faces are left out, so nothing pokes through"""
    v0, F, _ = M[n]; hid = np.ones(v0.shape[1], bool); T = F if F.shape[1] == 3 else np.concatenate([F[:, :3], F[:, [0, 2, 3]]])
    for f in np.linspace(1, min(N[n], *(N[b] for b in by)), looks).astype(int):
        v = at(n, f); k = np.cross(v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]]); nn = np.zeros_like(v)
        for c in range(3): np.add.at(nn, T[:, c], k)
        nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9; hit = np.zeros(len(v), bool)
        for b in by:
            t = BVHTree.FromPolygons(at(b, f).tolist(), M[b][1].tolist())
            for i in np.where(hid & ~hit)[0]:
                if t.ray_cast(Vector((v[i] - nn[i] * deep).tolist()), Vector(nn[i].tolist()), reach + deep)[0] is not None: hit[i] = True
        hid &= hit
    v = at(n, REST + 1); free = np.zeros(len(v), bool); free[F[~hid[F].all(1)].ravel()] = True; k = KDTree(int(free.sum()))          # a margin of `edge` metres is kept
    for q in np.where(free)[0]: k.insert(Vector(v[q].tolist()), int(q))
    k.balance()
    for q in np.where(hid)[0]: hid[q] = k.find(Vector(v[q].tolist()))[2] > edge
    return hid[F].all(1)


# ---------------------------------------------------------------- materials
def mat(n, col, rough=.6, sheen=0., bump=0., scale=900., metal=0., stripe=None, mottle=0., sub=0., coat=0.):
    m = bpy.data.materials.new(n); m.use_nodes = True; T = m.node_tree; b = T.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Sheen Weight"].default_value = sheen; b.inputs["Sheen Roughness"].default_value = .5; b.inputs["Coat Weight"].default_value = coat; b.inputs["Specular IOR Level"].default_value = .3
    if sub: b.inputs["Subsurface Weight"].default_value = sub; b.inputs["Subsurface Radius"].default_value = (.02, .01, .006); b.inputs["Subsurface Scale"].default_value = .5
    new = lambda t, **q: [setattr(x := T.nodes.new(t), k, v) for k, v in q.items()] and x or T.nodes.new(t); L = T.links.new; c = (*col, 1); b.inputs["Base Color"].default_value = c; src = None
    if stripe or bump or mottle: at_ = new("ShaderNodeAttribute", attribute_name="rest")
    if stripe:                                   # thin darker lines across the cloth: colour, spacing and width in metres
        sc, step, wide = stripe; d = new("ShaderNodeAttribute", attribute_name="down"); f = new("ShaderNodeMath", operation="PINGPONG"); L(d.outputs["Fac"], f.inputs[0]); f.inputs[1].default_value = step / 2; g = new("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); L(f.outputs[0], g.inputs[0]); g.inputs[1].default_value = wide / 2 - .0012; g.inputs[2].default_value = wide / 2 + .0012; g.inputs[3].default_value = 1; g.inputs[4].default_value = 0
        x = new("ShaderNodeMix", data_type="RGBA"); L(g.outputs[0], x.inputs[0]); x.inputs[6].default_value = c; x.inputs[7].default_value = (*sc, 1); src = x.outputs[2]
    if mottle:                                   # threads of slightly different shade
        z = new("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = 480; z.inputs["Detail"].default_value = 3; L(at_.outputs["Vector"], z.inputs["Vector"]); h = new("ShaderNodeHueSaturation"); w = new("ShaderNodeMapRange"); L(z.outputs["Fac"], w.inputs[0]); w.inputs[1].default_value = .3; w.inputs[2].default_value = .7; w.inputs[3].default_value = 1 - mottle; w.inputs[4].default_value = 1 + mottle; L(w.outputs[0], h.inputs["Value"]); h.inputs["Color"].default_value = c
        if src: L(src, h.inputs["Color"])
        src = h.outputs[0]
    if src: L(src, b.inputs["Base Color"])
    if bump: z = new("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = scale; z.inputs["Detail"].default_value = 2; L(at_.outputs["Vector"], z.inputs["Vector"]); u = new("ShaderNodeBump"); u.inputs["Strength"].default_value = bump; u.inputs["Distance"].default_value = .001; L(z.outputs["Fac"], u.inputs["Height"]); L(u.outputs[0], b.inputs["Normal"])
    return m


PINK, LINE = (.82, .32, .56), (.46, .06, .19)
Mt = {"skin": mat("skin", (.90, .56, .33), .48, sub=.12), "dress": mat("dress", PINK, .62, .35, .25, 700, stripe=(LINE, .034, .0048), mottle=.05), "lace": mat("lace", (.88, .87, .85), .7, .3, .5, 260), "dark": mat("dark", (.055, .012, .025), .55, .2), "sash": mat("sash", (.52, .13, .24), .5, .3),
      "wool": mat("wool", (.112, .086, .098), .85, .18, .35, 700, mottle=.14), "lapel": mat("lapel", (.122, .094, .106), .85, .18, .35, 700, mottle=.14), "shirt": mat("shirt", (.86, .85, .82), .65, .2, .2), "tie": mat("tie", (.018, .017, .024), .42, .2), "leather": mat("leather", (.13, .035, .02), .32, coat=.4), "black": mat("black", (.015, .014, .015), .35, coat=.3), "gold": mat("gold", (.8, .55, .25), .3, metal=1)}
WHAT = (("man_0_body", "skin"), ("woman_0_body", "skin"), ("man_0_shoes", "leather"), ("woman_0_shoes", "black"), ("coatcollar", "lapel"), ("lapel", "lapel"), ("man_0_collar", "shirt"), ("man_0_top", "shirt"), ("cuff", "shirt"), ("shirt", "shirt"), ("tie", "tie"), ("pocketsquare", "shirt"), ("pendant", "gold"), ("button", "black"), ("cordpink", "sash"), ("cord", "dark"), ("ribbon", "dark"), ("petticoat", "lace"), ("lace", "lace"), ("sashbow", "dark"), ("sash", "sash"), ("trim", "dark"), ("bow", "dark"), ("woman_0_cuffs", "dark"))
which = lambda n: "dark" if n == "woman_0_cuffs" else next((m for k, m in WHAT if (n.startswith(k) if "man_0" in k else k in n)), "dress" if n.startswith("woman") else "wool")

# ---------------------------------------------------------------- meshes
C = bpy.data.collections.new("Dancers"); s.collection.children.link(C); O = {}; SOFT = ("skirt", "petticoat", "top", "jacket", "trousers", "sleeve", "ruffle")
for n, (V, F, uv) in M.items():
    who = n.split("_")[0]; cut = np.zeros(len(F), bool)
    if n.endswith("_body"): by = [k for k in M if k.startswith(who + "_") and any(q in k for q in (("jacket", "trousers", "shoes", "man_0_top") if who == "man" else ("woman_0_top", "bodice", "shoes")))]; cut = covered(n, by, .09) if by else cut
    if n == "man_0_top" and "man_0_jacket" in M: cut = covered(n, ["man_0_jacket"], .025, .045, .15, 20)      # sleeves slide, so its cuffs keep a long margin; the taken-in jacket may lie inside the old shirt
    v = at(n, REST + 1); me = bpy.data.meshes.new(n); me.from_pydata(v.tolist(), [], F[~cut].tolist()); o = bpy.data.objects.new(n, me); C.objects.link(o); O[n] = o
    na = int(F[0][1] - F[0][0])
    if F.shape[1] == 3 and not cut.any() and na > 8 and len(v) % na == 0 and len(F) == 2 * (len(v) - na) and F[0][2] == na + 1: I = np.arange(len(v)).reshape(-1, na); J = np.roll(I, -1, 1); me.clear_geometry(); me.from_pydata(v.tolist(), [], np.stack([I[:-1], I[1:], J[1:], J[:-1]], -1).reshape(-1, 4).tolist())     # a woven grid: its own squares
    elif F.shape[1] == 3:                        # triangle pairs back to quads, so the smoothing runs evenly
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.join_triangles(b, faces=b.faces, angle_face_threshold=.6, angle_shape_threshold=.9); b.to_mesh(me); b.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.materials.append(Mt[which(n)])
    q = me.attributes.new("rest", "FLOAT_VECTOR", "POINT"); q.data.foreach_set("vector", v.ravel()); q = me.attributes.new("down", "FLOAT", "POINT"); q.data.foreach_set("value", np.asarray(down(n, v, F, uv), np.float32))
    if any(k in n for k in SOFT):
        if "petticoat" not in n: x = o.modifiers.new("thick", "SOLIDIFY"); x.thickness = .0018 if who == "man" else .0012; x.offset = 0
        x = o.modifiers.new("fine", "SUBSURF"); x.levels = x.render_levels = 1
print("RENDER people", round(time.time() - t0, 1), "s", flush=True)

# ---------------------------------------------------------------- the room: the film's layout, quiet colours
QUIET = {"wall": ((.60, .525, .43), .9), "white_wood": ((.68, .62, .53), .55), "trim": ((.68, .63, .55), .55), "ceiling": ((.85, .84, .82), .9), "ceiling2": ((.85, .84, .82), .9), "carpet": ((.070, .128, .132), .95), "step": ((.72, .69, .63), .6),
         "red_plain": ((.19, .045, .037), .42), "red_lacquer": ((.225, .052, .042), .38), "red_seat": ((.34, .06, .05), .8), "dark_wood": ((.075, .04, .026), .4), "ebony": ((.03, .024, .022), .35), "gilt": ((.45, .31, .13), .45), "soil": ((.05, .035, .025), .95), "leaf": ((.10, .20, .06), .55), "stem": ((.12, .17, .06), .6)}
for n, (c, q) in QUIET.items():
    m = bpy.data.materials.get(n)
    if m: k = mat(n + "_quiet", c, q); m.user_remap(k)
def drawn():                                     # drawn once, then kept (they change with render_art.py)
    f = D / "render_art.npz"; src = Path(art.__file__)
    if not f.exists() or f.stat().st_mtime < src.stat().st_mtime: q = {"rider": art.landscape(420, 750, 3, False), "print": art.landscape(800, 500, 8, True), "curtain": art.curtain()}; g = f.with_name(f"render_art_{os.getpid()}.npz"); np.savez_compressed(g, **{k: (v * 255).round().astype(np.uint8) for k, v in q.items()}); os.replace(g, f)
    q = np.load(f); return {k: q[k] / 255. for k in q.files}
ART = drawn()
def picture(n, px):                              # numpy picture (rows from the top, display colours) -> image
    i = bpy.data.images.new(n, px.shape[1], px.shape[0]); i.pixels.foreach_set(np.concatenate([px[::-1], np.ones((*px.shape[:2], 1))], 2).astype(np.float32).ravel()); i.pack(); return i
for o in list(bpy.data.objects):                 # the coarse riding picture gives way to drawn ones
    if o.name.startswith("rider_"): bpy.data.objects.remove(o, do_unlink=True)
for n, px in (("picture_rider_image", ART["rider"]), ("picture_print_image", ART["print"])):
    o = bpy.data.objects[n]; m = mat(n, (.5, .5, .5), .6); T = m.node_tree; b = T.nodes["Principled BSDF"]; x = T.nodes.new("ShaderNodeTexImage"); x.image = picture(n, px); u = T.nodes.new("ShaderNodeUVMap"); u.uv_map = "sheet"; T.links.new(u.outputs[0], x.inputs[0]); T.links.new(x.outputs[0], b.inputs["Base Color"]); me = o.data; l = me.uv_layers.new(name="sheet"); c = np.array([v.co for v in me.vertices]); lo, hi = c.min(0), c.max(0)
    for q in me.loops: v = (c[q.vertex_index] - lo) / (hi - lo + 1e-9); l.data[q.index].uv = (v[0], v[2])
    me.materials.clear(); me.materials.append(m)
T = bpy.data.materials["chintz"].node_tree; x = T.nodes["Image Texture"]; x.image = picture("curtain", ART["curtain"]); T.links.new(x.outputs[0], T.nodes["Principled BSDF"].inputs["Base Color"])
q = T.nodes["Mapping.001"].inputs["Scale"]; q.default_value = [k / 1.45 for k in q.default_value]          # larger blossoms, as in the film
for o in list(bpy.data.objects):
    if o.type == "LIGHT": bpy.data.objects.remove(o, do_unlink=True)
def area(n, loc, to, size, power, col=(1, 1, 1)):
    l = bpy.data.lights.new(n, "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size; l.energy = power; l.color = col; o = bpy.data.objects.new(n, l); s.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False; return o
area("window", (-3.1, 2.2, 2.7), (0, 5, 1.0), (1.7, 1.5), 260, (1, .95, .88)); area("sky", (.2, 5.2, 3.2), (.2, 5.2, 0), (4.5, 4.), 62, (.95, .98, 1)); area("back", (-1.2, 7.6, 3.15), (-1.0, 8.6, 1.0), (2.4, 1.0), 40); area("fill", (2.2, .8, 2.2), (.3, 5, 1.1), (2., 2.), 30, (.93, .97, 1)); area("garden", (3.6, 6.3, 2.6), (1.2, 5.2, .9), (1.6, 1.8), 95, (1, .98, .94)); area("outside", (5.5, 9.6, 4), (4, 7.5, .5), (3, 3), 160)
area("low", (.1, 2.0, .35), (.1, 5, .45), (3.2, .5), 26, (1, .97, .93))          # lifts the undersides: skirt, petticoat, trouser legs
w = bpy.data.worlds.new("soft"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.93, .96, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .6

# ---------------------------------------------------------------- camera and render
cam = s.camera; cam.animation_data_clear(); cam.data.animation_data_clear(); cam.constraints.clear(); cam.parent = None; cam.data.lens, cam.data.sensor_width = float(P["lens"]), float(P["sensor"]); cam.data.dof.use_dof = False; r.resolution_x, r.resolution_y = (int(q) for q in P["size"]); r.resolution_percentage = a.scale; r.use_compositing = r.use_sequencer = False; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.view_settings.exposure = a.exposure; r.use_persistent_data = True; r.use_motion_blur = False
if a.engine == "cycles":
    r.engine = "CYCLES"; c = s.cycles; c.samples = a.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = a.threshold; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_use_gpu = not a.cpu; c.max_bounces = 5; c.diffuse_bounces = 3; c.glossy_bounces = 2; c.transmission_bounces = 3; c.transparent_max_bounces = 6; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4; c.blur_glossy = 1; c.use_light_tree = True; c.seed = a.seed; q = bpy.context.preferences.addons["cycles"].preferences; q.compute_device_type = "OPTIX"; q.get_devices()
    for x in q.devices: x.use = x.type == "OPTIX"
    c.device = "CPU" if a.cpu else "GPU"
else: r.engine = "BLENDER_EEVEE_NEXT"; s.eevee.taa_render_samples = a.samples; s.eevee.use_raytracing = True; s.eevee.use_shadows = True


def tuck(n_, v, f, outer, gap, side=-1, reach=.03):
    """layers stay in order: points of an inner layer that touch or pass the outer cloth go back behind it (side -1); small things sewn on top come out in front (side 1)"""
    k = at(outer, f); F = M[outer][1]; t = BVHTree.FromPolygons(k.tolist(), F.tolist()); m = k[F[:, :3]]; w = np.cross(m[:, 1] - m[:, 0], m[:, 2] - m[:, 0]); so = np.sign((w * (m.mean(1) - k.mean(0))).sum()); sg = so * side; v = v.copy(); G = M[n_][1][:, :3]; m = v[G]; w = np.cross(m[:, 1] - m[:, 0], m[:, 2] - m[:, 0]); so *= np.sign((w * (m.mean(1) - v.mean(0))).sum()); own = np.zeros_like(v)
    for c in range(3): np.add.at(own, G[:, c], w * so)
    for _ in range(2):
        for i in range(len(v)):
            q, n, _i, d = t.find_nearest(Vector(v[i].tolist()), reach)
            if q is None or side < 0 and sum(own[i][j] * n[j] for j in range(3)) <= 0: continue          # another part of the cloth, facing the other way: a sleeve resting on the front
            e = sum((v[i][j] - q[j]) * n[j] for j in range(3)) * sg
            if e < gap and d * d - e * e < 1.6e-5: v[i] += np.array(n) * sg * (gap - e)          # only where the cloth really lies over the point, not past its hem
    return v
LAYER = {"woman_0_petticoat": ("woman_0_skirt", .005), "woman_0_lace": ("woman_0_skirt", .005), "man_0_top": ("man_0_jacket", .004), "man_0_shirtsleeves": ("man_0_jacket", .004), "man_0_pocketsquare": ("man_0_jacket", .003, 1)}


def put(f):
    for n, o in O.items(): v = at(n, f); o.data.vertices.foreach_set("co", (tuck(n, v, f, *LAYER[n]) if n in LAYER and LAYER[n][0] in M else v).ravel()); o.data.update()
    M_ = Matrix(P["cam"][f - 1].tolist())
    if a.side: c = Matrix.Translation((.1, 4.95, 0)); M_ = c @ Matrix.Rotation(np.radians(a.side), 4, "Z") @ c.inverted() @ M_
    cam.matrix_world = M_


if a.save: put(1); bpy.ops.wm.save_as_mainfile(filepath=str((D / a.save).resolve()), copy=True)
for f in fr:
    t = time.time() if (f != fr[0]) else t0; put(f); s.cycles.seed = a.seed if a.seed >= 0 else f; print("RENDER placed", f, round(time.time() - t, 1), "s", flush=True); q = name(f).with_name(f"part{pi}_{f:04d}.png"); r.filepath = str(q.resolve()); bpy.ops.render.render(write_still=True); os.replace(q, name(f)); print("RENDER", f, round(time.time() - t, 1), "s", flush=True)
