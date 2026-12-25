"""film | preview pairs of the last preview.py run as one picture: sheet.py OUT.jpg FRAME ... (TAG=folder of preview.py --tag)   (Film_rebuild python, has PIL)"""
import os, sys
from PIL import Image, ImageDraw
T = os.environ.get("TAG", "pv"); f = sys.argv[2:]; n = len(f); C = min(3, n); w, h = 640, 467; S = Image.new("RGB", (C * 2 * w, -(-n // C) * h)); d = ImageDraw.Draw(S)
for i, q in enumerate(f):
    for j, p in enumerate((f"runs/dance/film/{int(q):04d}.jpg", f"runs/dance/{T}/{i:03d}.jpg")): S.paste(Image.open(p).convert("RGB").resize((w, h)), ((i % C * 2 + j) * w, i // C * h))
    d.text((i % C * 2 * w + 8, i // C * h + 6), q, fill="yellow", font_size=28)
S.save(sys.argv[1], quality=88)
