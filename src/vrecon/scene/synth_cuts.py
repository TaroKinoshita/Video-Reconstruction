"""Film-like cuts of a known Blender scene, with the true cameras: a test clip for placing cuts in one space.

  blender -b --factory-startup --disable-autoexec SCENE.blend -P src/vrecon/scene/synth_cuts.py -- OUT_DIR [--cuts 4] [--frames 48] [--seed 1] [--eevee 1]

Cameras are chosen the same way for any scene: standing places inside the closed space (floor below, ceiling or sky
above, nothing within 0.6 m during the whole cut), eye height 1.1-1.8 m, looking at a person when there is one (else at the middle of the
place), lens 24-50 mm, each cut from a direction at least 40 degrees from the others, with a slow push or slide.
Writes OUT_DIR/cut_NN/0001.png ... and OUT_DIR/truth.json: per cut its first frame in the scene and the camera
(4x4 world matrix, Blender axes) and lens per frame. The film's own cameras and markers are not used.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
out = Path(argv[0])
opt = {argv[i][2:]: int(argv[i + 1]) for i in range(1, len(argv) - 1, 2)}
CUTS, FRAMES, rng = opt.get("cuts", 4), opt.get("frames", 48), np.random.default_rng(opt.get("seed", 1))
sc = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()
people = [o for o in (bpy.data.collections["People"].all_objects if "People" in bpy.data.collections else []) if o.type == "MESH"]
meshes = [o for o in sc.objects if o.type == "MESH" and o not in people and not o.hide_render]
for m in sc.timeline_markers:
    m.camera = None


def ray(p, d, far):
    hit, at, _, _, ob, _ = sc.ray_cast(dg, Vector(p), Vector(d).normalized(), distance=far)
    return (at - Vector(p)).length if hit else None


lo, hi = np.full(3, 1e9), np.full(3, -1e9)
for o in meshes:
    for c in o.bound_box:
        w = np.array(o.matrix_world @ Vector(c))
        lo, hi = np.minimum(lo, w), np.maximum(hi, w)
span = min(30, (hi - lo)[:2].max())
mid = (lo + hi) / 2


def floor_under(x, y):
    """The lowest surface facing up at (x, y): the floor, not the roof."""
    z, best = hi[2] + 1, None
    for _ in range(20):
        hit, at, n, _, _, _ = sc.ray_cast(dg, Vector((x, y, z)), Vector((0, 0, -1)), distance=z - lo[2] + 1)
        if not hit:
            break
        if n.z > 0.7:
            best = at.z
        z = at.z - 1e-3
    return best


def target(f):
    """Middle of the people at frame f (else the middle of the place)."""
    sc.frame_set(f)
    if not people:
        return Vector(mid)
    P = [o.matrix_world @ Vector(c) for o in people for c in o.bound_box]
    return sum(P, Vector()) / len(P)


def clear(eye, f):
    """At frame f: nothing within 0.6 m around the eye, and the people (or the middle) in view."""
    sc.frame_set(f)
    if any(ray(eye, (math.cos(b), math.sin(b), 0), 0.6) is not None for b in np.linspace(0, 2 * math.pi, 12, endpoint=False)):
        return False
    t = target(f)
    dist = (t - eye).length
    seen = ray(eye, t - eye, dist)
    return seen is None or seen >= 0.8 * dist


def good_place(t, f0):
    """Places that stay clear for the whole cut (people move: checked at its first, middle and last frame)."""
    for _ in range(4000):
        r, a = rng.uniform(1.5, 0.45 * span), rng.uniform(0, 2 * math.pi)
        x, y = t.x + r * math.cos(a), t.y + r * math.sin(a)
        z0 = floor_under(x, y)
        if z0 is None:
            continue
        eye = Vector((x, y, z0 + rng.uniform(1.1, 1.8)))
        up = ray(eye, (0, 0, 1), 50)
        if up is not None and up < 0.4:
            continue
        if not all(clear(eye, f) for f in (f0, f0 + FRAMES // 2, f0 + FRAMES - 1)):
            continue
        yield eye, a


cam = bpy.data.objects.new("synth_cam", bpy.data.cameras.new("synth_cam"))
sc.collection.objects.link(cam)
sc.camera = cam
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 960, 540, 100
sc.render.fps = 24
sc.render.image_settings.file_format = "PNG"
if opt.get("eevee") and sc.render.engine != "BLENDER_EEVEE_NEXT":  # fast test clips (cut detection needs no Cycles light)
    sc.render.engine = "BLENDER_EEVEE_NEXT"
if sc.render.engine == "BLENDER_EEVEE_NEXT":
    sc.eevee.taa_render_samples = min(sc.eevee.taa_render_samples, 16)
truth, dirs = {"cuts": []}, []
length = sc.frame_end - sc.frame_start + 1
for k in range(CUTS):
    f0 = sc.frame_start + int(k * max(0, length - FRAMES) / max(1, CUTS - 1))
    t0 = target(f0)
    pick = None
    for eye, a in good_place(t0, f0):
        if all(abs((a - b + math.pi) % (2 * math.pi) - math.pi) > math.radians(40) for b in dirs):
            pick = (eye, a)
            break
    if pick is None:
        print("no place for cut", k)
        continue
    eye, a = pick
    dirs.append(a)
    lens = float(rng.uniform(24, 50))
    look = (t0 - eye).normalized()
    side = look.cross(Vector((0, 0, 1))).normalized()
    move = (look if rng.random() < 0.5 else side) * float(rng.uniform(-0.4, 0.4))
    frames = []
    for i in range(FRAMES):
        f = f0 + i
        tt = target(f)
        p = eye + move * (i / max(1, FRAMES - 1))
        q = (tt.lerp(t0, 0.7) - p).to_track_quat("-Z", "Y")  # follows the people a little, as an operator would
        cam.matrix_world = Matrix.Translation(p) @ q.to_matrix().to_4x4()
        cam.data.lens = lens
        sc.render.filepath = str(out / f"cut_{k:02d}" / f"{i + 1:04d}.png")
        bpy.ops.render.render(write_still=True)
        frames.append([list(r) for r in cam.matrix_world])
    truth["cuts"].append({"frame0": f0, "lens_mm": lens, "sensor_mm": cam.data.sensor_width, "c2w": frames})
    print(f"cut {k}: frame {f0}, eye {np.round(eye, 2).tolist()}, lens {lens:.0f} mm", flush=True)
(out / "truth.json").write_text(json.dumps(truth), encoding="utf-8")
