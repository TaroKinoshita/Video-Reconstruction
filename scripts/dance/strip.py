"""film | test | test ... rows of the skirt or suit tests: strip.py OUT.jpg "FRAME FRAME" TAG=label ... (folders of preview.py --tag; Film_rebuild python, has PIL)"""
import sys
from PIL import Image, ImageDraw
f = sys.argv[2].split(); c = [q.split("=") for q in sys.argv[3:]]; w, h = 480, 350; S = Image.new("RGB", (w * len(f), h * (len(c) + 1))); d = ImageDraw.Draw(S)
for j, (t, l) in enumerate([("", "film")] + c):
    for i, q in enumerate(f): S.paste(Image.open(f"runs/dance/{t}/{i:03d}.jpg" if t else f"runs/dance/film/{int(q):04d}.jpg").convert("RGB").resize((w, h)), (i * w, j * h))
    d.text((8, j * h + 6), l, fill="yellow", font_size=26)
S.save(sys.argv[1], quality=90)
