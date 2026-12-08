"""Shot preflight: framing and exposure before the first full frame (counts as no frame).

blender -b --factory-startup SCENE.blend --python shot_check.py -- --target NAME [--target NAME ...] [--output OUT.json]

Framing: the targets' evaluated vertices are projected through the scene camera.
  fill = area of their 2D box / frame area, cropped = share of target vertices outside the frame.
Exposure: a 160x120 probe render at 16 samples (scene settings restored afterwards).
  mean / clipped luminance of the whole frame and of the target box; target saturation.
Status: pass, or warn with reasons. Thresholds are deliberately loose; the image is the final judge.
"""
import argparse, json, sys, tempfile
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

FILL = (0.15, 0.65)      # target box share of the frame
CROP = 0.02              # share of target vertices allowed outside the frame
MEAN = (0.18, 0.72)      # whole-frame mean luminance (display-referred)
CLIP = 0.02              # share of clipped pixels
SAT_MIN = 0.12           # a coloured target should keep some saturation


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", action="append", required=True)
    ap.add_argument("--output", type=Path)
    a = ap.parse_args(argv)
    sc = bpy.context.scene; cam = sc.camera; dg = bpy.context.evaluated_depsgraph_get()
    reasons, uv = [], []
    for n in a.target:
        o = sc.objects.get(n)
        if o is None:
            sys.exit(f"no object {n}")
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        uv += [world_to_camera_view(sc, cam, ev.matrix_world @ v.co) for v in me.vertices]
        ev.to_mesh_clear()
    P = np.array([(p.x, p.y, p.z) for p in uv])
    front = P[:, 2] > 0
    inside = front & (P[:, 0] >= 0) & (P[:, 0] <= 1) & (P[:, 1] >= 0) & (P[:, 1] <= 1)
    cropped = float(1 - inside.mean())
    Q = np.clip(P[front][:, :2], 0, 1)
    x0, y0 = Q.min(0); x1, y1 = Q.max(0)
    fill = float((x1 - x0) * (y1 - y0))
    if cropped > CROP:
        reasons.append(f"{cropped:.0%} of the target is outside the frame: pull back or re-aim before frame 1")
    if fill < FILL[0]:
        reasons.append(f"target fills only {fill:.0%} of the frame: move closer")
    if fill > FILL[1]:
        reasons.append(f"target box fills {fill:.0%} of the frame: the shape may not read, consider pulling back")
    # probe render
    r = sc.render; keep = (r.resolution_x, r.resolution_y, r.resolution_percentage, sc.cycles.samples, r.filepath)
    out = Path(tempfile.gettempdir()) / "vrecon_shot_probe.png"
    try:
        r.resolution_x, r.resolution_y, r.resolution_percentage = 160, 120, 100
        sc.cycles.samples = 16; r.filepath = str(out)
        bpy.ops.render.render(write_still=True)
    finally:
        r.resolution_x, r.resolution_y, r.resolution_percentage, sc.cycles.samples, r.filepath = keep
    img = bpy.data.images.load(str(out)); w, h = img.size
    px = np.array(img.pixels[:]).reshape(h, w, 4)[::-1, :, :3]  # top row first
    bpy.data.images.remove(img)
    lum = px @ np.array([0.2126, 0.7152, 0.0722])
    clipped = float((px.max(2) > 0.985).mean())
    bx = px[int((1 - y1) * h):max(int((1 - y0) * h), int((1 - y1) * h) + 1), int(x0 * w):max(int(x1 * w), int(x0 * w) + 1)]
    mx, mn = bx.max(2), bx.min(2)
    sat = float(np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0).mean()) if bx.size else 0.0
    tlum = float((bx @ np.array([0.2126, 0.7152, 0.0722])).mean()) if bx.size else 0.0
    if not MEAN[0] <= lum.mean() <= MEAN[1]:
        reasons.append(f"frame mean luminance {lum.mean():.2f} outside {MEAN}: adjust light energy or exposure before frame 1")
    if clipped > CLIP:
        reasons.append(f"{clipped:.1%} of pixels clipped: highlights blown, lower the key or exposure")
    if sat < SAT_MIN:
        reasons.append(f"target saturation {sat:.2f}: colours look washed out (too much light or too light a base colour)")
    res = dict(status="warn" if reasons else "pass", reasons=reasons, fill=round(fill, 3), cropped=round(cropped, 3),
               frame_mean=round(float(lum.mean()), 3), clipped=round(clipped, 4), target_mean=round(tlum, 3),
               target_saturation=round(sat, 3), probe=str(out))
    print(json.dumps(res, indent=1))
    if a.output:
        a.output.write_text(json.dumps(res, indent=1), encoding="utf-8")


main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
