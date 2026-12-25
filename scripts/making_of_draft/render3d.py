"""Making-of, 3D shots. Run: .venv/Scripts/python.exe scripts/making_of_draft/render3d.py SHOT [--fps 12] [--k 1] [--every N]
Shots: src body cam body3d ball venue move. Writes runs/making_of_draft/r3d/SHOT/%04d.png (alpha) and cams.json with the
4x4 projection of every picture, so that compose.py can draw lines on top. The .blend is opened, never saved.
The canvas is 1280x720 (times --k); the film picture sits at height 580, centred at (640, 330), and the source camera is
rendered with the same framing, so film and 3D lie exactly on each other."""
import argparse, json, math, sys
from pathlib import Path
import bpy
from mathutils import Matrix, Quaternion, Vector

ap = argparse.ArgumentParser()
ap.add_argument("shot"); ap.add_argument("--fps", type=float, default=12); ap.add_argument("--k", type=float, default=1)
ap.add_argument("--every", type=int, default=1); ap.add_argument("--dir", default="runs/making_of_draft")
a = ap.parse_args()
ROOT = Path.cwd(); OUT = ROOT / a.dir / "r3d" / a.shot; OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT / "runs/pipeline/tennis_v2v/controls/scene.blend"))
S = bpy.context.scene; O = S.objects
SRC_FPS, F0 = 29.827, 157.9        # film frame (1-based) at the start of the generated window (scene second 5.26)
FPX = 2104.06 * 580 / 720
S.render.engine = "BLENDER_WORKBENCH"; S.render.film_transparent = True
S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = round(1280 * a.k), round(720 * a.k), 100
S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_mode = "RGBA"; S.render.image_settings.compression = 15
S.view_settings.view_transform = "Standard"; S.display.render_aa = "8"
sh = S.display.shading
sh.light = "STUDIO"; sh.color_type = "OBJECT"; sh.show_shadows = True; sh.shadow_intensity = .35
sh.show_cavity = True; sh.cavity_type = "BOTH"
CLAY, SEEN, GUESS = (.62, .64, .68, 1), (.10, .42, .56, 1), (.72, .30, .06, 1)
BASE = {"floor": (.060, .070, .085, 1), "court": (.085, .115, .165, 1), "court_lines": (.95, .95, .95, 1)}
for o in O:
    o.color = BASE.get(o.name, CLAY)
    if o.name == "tennis ball": o.display.show_shadows = False; o.color = (.75, .95, .10, 1)
    if o.name == "tennis racket": o.color = (.95, .20, .32, 1)
PERSON = ["obj_person_01", "tennis racket", "tennis ball"]
PLACE = ["floor", "court", "court_lines", "net", "net_tape"]
SEEN_O = ["wall_far_wall", "wall_left_wall", "stand_far_stand", "stand_left_stand", "stand_corner_far_stand_left_stand", "crowd_far_stand", "crowd_left_stand"]
GUESS_O = ["wall_right_wall", "wall_near_wall", "stand_right_stand", "stand_near_stand", "stand_corner_far_stand_right_stand",
           "stand_corner_left_stand_near_stand", "stand_corner_right_stand_near_stand", "crowd_right_stand", "crowd_near_stand"]
MESH = [o.name for o in O if o.type == "MESH"]; REST = [n for n in MESH if n not in PERSON + PLACE + SEEN_O + GUESS_O]
def show(names):
    for n in MESH: O[n].hide_render = n not in names
src = O["cam_001"]
cd = bpy.data.cameras.new("mk"); cam = bpy.data.objects.new("mk", cd); S.collection.objects.link(cam); S.camera = cam
cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36; cd.clip_end = 800; cd.clip_start = .05; cd.shift_y = -30 / 1280
LENS = FPX / 1280 * 36
ease = lambda x: (lambda t: t * t * t * (t * (6 * t - 15) + 10))(min(1, max(0, x)))
def sframe(f): S.frame_set(int(f), subframe=f - int(f))
def look(p, t): return Matrix.Translation(p) @ (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
def mix(A, B, e, la, lb):
    q = A.to_quaternion(); r = B.to_quaternion()
    if q.dot(r) < 0: r.negate()
    return Matrix.Translation(A.translation.lerp(B.translation, e)) @ q.slerp(r, e).to_matrix().to_4x4(), la * (lb / la) ** e
def path(keys, e):
    """keys: [(e, pose, lens)]"""
    for (e0, A, la), (e1, B, lb) in zip(keys, keys[1:]):
        if e <= e1: return mix(A, B, ease((e - e0) / (e1 - e0)), la, lb)
    return keys[-1][1].copy(), keys[-1][2]
def freeze(name, f, col):
    """a still copy of a moving mesh at film frame f"""
    sframe(f); dg = bpy.context.evaluated_depsgraph_get(); e = O[name].evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(e); me.transform(O[name].matrix_world); o = bpy.data.objects.new(f"still_{name}_{f}", me)
    S.collection.objects.link(o); o.color = col; o.display.show_shadows = False
    if col[3] < 1: o.show_transparent = True
    return o
def paint(name):
    """venue shot: what the film picture covers gets SEEN, the rest GUESS; the meshes are cut along the edges of the picture"""
    import bmesh
    o = O[name]; me = o.data; keep = name in PERSON + PLACE; W2 = o.matrix_world; inv = M0.inverted(); x, y = 406 / 2104.06, 360 / 2104.06
    bm = bmesh.new(); bm.from_mesh(me)
    if not keep and name not in REST:
        c = W2.inverted() @ M0.translation; R = W2.inverted().to_3x3() @ M0.to_3x3()
        for nrm in ((1, 0, x), (-1, 0, x), (0, 1, y), (0, -1, y)): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=c, plane_no=(R @ Vector(nrm)).normalized())
    lay = bm.loops.layers.float_color.new("mk")
    for fc in bm.faces:
        q = inv @ (W2 @ fc.calc_center_median()); s = q.z < 0 and abs(q.x) <= -q.z * x and abs(q.y) <= -q.z * y
        col = tuple(o.color) if keep else SEEN if s or name in REST else GUESS
        for l in fc.loops: l[lay] = col
    bm.to_mesh(me); bm.free(); me.color_attributes.active_color_name = "mk"
prj = json.loads((ROOT / "runs/pipeline/tennis_v2v/controls/project.json").read_text(encoding="utf-8"))
ch = next(o for o in prj["reconstruction"]["objects"] if o["kind"] == "character")
PIV = Vector((ch["keys"][0] if ch.get("keys") else ch["rest"])["pose"]["translation"]); PIV.z = 0
def moved(M, t):
    """the move orbit90+dolly-60 of scripts/camera_moves.py, at progress t"""
    R = Matrix.Rotation(math.radians(90 * t), 4, "Z"); c = R @ (M.translation - PIV) + PIV
    c = c + (Vector((PIV.x, PIV.y, c.z)) - c) * (-.6 * t); return Matrix.Translation(c) @ (R @ M).to_quaternion().to_matrix().to_4x4()

DUR = dict(src=5.17, body=5.17, cam=9, body3d=8, ball=10, venue=22, move=10.34)[a.shot]
sframe(F0); M0 = src.matrix_world.copy(); set_up = {}
if a.shot == "src": show(MESH)
elif a.shot == "body": show(PERSON[:2])
elif a.shot == "cam": show(PLACE)
elif a.shot == "body3d":
    show(PLACE + ["obj_person_01", "tennis racket"])
    gh = [freeze("obj_person_01", f, (.10, .60, .80, .22)) for f in (196, 208, 218, 226, 236, 246)]
elif a.shot == "ball": show(PLACE + PERSON)
elif a.shot in ("venue", "move"):
    show(MESH if a.shot == "venue" else [n for n in MESH if "near_stand" not in n])
    if a.shot == "venue":
        sh.color_type = "VERTEX"
        for n in MESH: paint(n)
RISE = [(["net", "net_tape"], 1.5, 1), (REST, 2.3, 1), (["wall_far_wall", "wall_left_wall"], 3.2, 1.2), (["wall_right_wall", "wall_near_wall"], 4.4, 1.2),
        (["stand_far_stand", "stand_left_stand", "stand_corner_far_stand_left_stand"], 5.6, 2), (["stand_right_stand", "stand_corner_far_stand_right_stand"], 8, 2),
        (["stand_near_stand", "stand_corner_left_stand_near_stand", "stand_corner_right_stand_near_stand"], 9.6, 2),
        (["crowd_far_stand", "crowd_left_stand"], 12, 1.5), (["crowd_right_stand", "crowd_near_stand"], 13.2, 1.5)]
J = {"fps": a.fps, "pivot": list(PIV), "frames": {}}
N = round(DUR * a.fps)
for i in range(N):
    if i % a.every: continue
    t = i / a.fps; f = F0 + min(t, 5.16) * SRC_FPS; v = None
    if a.shot == "cam": f = F0
    if a.shot == "body3d": f = F0 + 28 + max(0, t - 1) * 13
    if a.shot == "ball": f = 192 + 60 * min(1, t / 7.5)
    if a.shot == "venue": f = F0 + min(t * .3, 5) * SRC_FPS
    if a.shot == "move": f = F0 + t / 2 * SRC_FPS
    sframe(min(f, 312)); M = src.matrix_world.copy(); lens = LENS; pose = M
    if a.shot == "cam": pose, lens = path([(0, M, LENS), (.8, M, LENS), (6.5, look((-13, -31, 11), (1, -10, 0)), 34), (9, look((-11, -32, 12), (1, -10, 0)), 34)], t)
    if a.shot == "body3d":
        pose, lens = path([(0, M0, LENS), (1, M0, LENS), (5.5, look((5.6, -18.2, 2.6), (-1.0, -11.6, 1.15)), 50), (8, look((7.2, -14.6, 2.4), (-.9, -11.6, 1.15)), 50)], t)
        for o, ff in zip(gh, (196, 208, 218, 226, 236, 246)): o.hide_render = f < ff + 4
    if a.shot == "ball":
        pose, lens = path([(0, look((4.9, -14.0, 1.7), (-1.0, -11.6, 1.85)), 33), (5.2, look((4.9, -14.0, 1.7), (-1.0, -11.6, 1.85)), 33), (10, look((13.5, -13, 5.6), (.6, -3.6, .3)), 27)], t)
    if a.shot == "venue":
        pose, lens = path([(0, M0, LENS), (1, M0, LENS), (11, look((-3, -33, 14), (0, -4, 0)), 26), (18, look((-38, -58, 46), (0, -1, 0)), 32), (22, look((-46, -50, 46), (0, -1, 0)), 32)], t)
        for names, t0, d in RISE:
            e = ease((t - t0) / d)
            for n in names: O[n].hide_render = e <= 0; O[n].scale.z = max(e, .001)
    if a.shot == "move": v = moved(M, t / 10.34); pose, lens = look((-9, -31, 15), (3.6, -13.2, .5)), 36
    cam.matrix_world = pose; cd.lens = lens; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    P = cam.calc_matrix_camera(dg, x=S.render.resolution_x, y=S.render.resolution_y) @ cam.matrix_world.inverted()
    J["frames"][i] = {"P": [list(r) for r in P], "f": f, "src": [list(r) for r in M], "v": v and [list(r) for r in v]}
    S.render.filepath = str(OUT / f"{i:04d}.png"); bpy.ops.render.render(write_still=True)
rig = O["obj_person_01_rig"]; T = {}
if a.shot == "body":      # world joints, ball and racket for every film frame, for the overlays
    for f in range(150, 313):
        S.frame_set(f); T[f] = {"j": {b.name: list(rig.matrix_world @ b.head) for b in rig.pose.bones}, "ball": list(O["tennis ball"].matrix_world.translation), "src": [list(r) for r in src.matrix_world]}
    (OUT.parent / "tracks.json").write_text(json.dumps({"parents": {b.name: b.parent and b.parent.name for b in rig.pose.bones}, "frames": T}))
(OUT / "cams.json").write_text(json.dumps(J)); print("DONE", a.shot, N)
