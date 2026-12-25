"""film cut-outs above, look pictures below. dress_sheet.py OUT.jpg "0,90" FRAME...  (Film_rebuild python)"""
import sys, subprocess, os
from PIL import Image, ImageDraw
f = [int(q) for q in sys.argv[3:]]; w, h = 480, 600; rows = sys.argv[2].split(","); C = len(f); S = Image.new("RGB", (C * w, (len(rows) + 1) * h)); d = ImageDraw.Draw(S)
T = sys.argv[1] + ".film.jpg"; subprocess.run([sys.executable, "-B", "scripts/dance/dress_film.py", T, *map(str, f)]); F = Image.open(T)
for i, q in enumerate(f):
    c, r = i % 4, i // 4; S.paste(F.crop((c * 640, r * 800, c * 640 + 640, r * 800 + 800)).resize((w, h)), (i * w, 0)); d.text((i * w + 8, 6), str(q), fill="yellow", font_size=32)
    for j, s in enumerate(rows): S.paste(Image.open(f"runs/dance/pv_dress/look_{s}_{q}.jpg").convert("RGB").resize((w, h)), (i * w, (j + 1) * h))
F.close(); os.remove(T); S.save(sys.argv[1], quality=88)
