"""consecutive film frames (top) and body previews (bottom). motion_strip.py OUT.jpg TAG CROP_X0,X1 FRAME... [--over: bodies drawn over the film] ; previews in runs/dance/TAG/000.jpg.."""
import sys, subprocess, os, io
from PIL import Image, ImageDraw
out, tag, cr = sys.argv[1:4]; f = [int(q) for q in sys.argv[4:] if q != "--over"]; n = len(f); C = 9; w, h = 640, 467
x0, x1 = map(int, cr.split(",")); cw = x1 - x0; R = -(-n // C); S = Image.new("RGB", (C * cw, R * 2 * h)); d = ImageDraw.Draw(S)
sel = "+".join(f"eq(n\\,{q-1})" for q in f)
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.environ["LOCALAPPDATA"] + "/vrecon/work/F062/F062_shot00.mp4", "-vf", f"select={sel},scale={w}:{h}", "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
for i, q in enumerate(f):
    a = Image.frombytes("RGB", (w, h), raw[i * w * h * 3:(i + 1) * w * h * 3]); b = Image.open(f"runs/dance/{tag}/{i:03d}.jpg").resize((w, h)); X, Y = i % C * cw, i // C * 2 * h
    if "--over" in sys.argv: m = b.convert("L").point(lambda v: 150 if v > 14 else 0); b = Image.composite(b, a, m)
    S.paste(a.crop((x0, 0, x1, h)), (X, Y)); S.paste(b.crop((x0, 0, x1, h)), (X, Y + h)); d.text((X + 5, Y + 4), str(q), fill="yellow", font_size=26)
S.save(out, quality=85)
