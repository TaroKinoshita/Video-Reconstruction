"""suit_sheet.py TAG OUT.jpg COLS [film] FRAME ... : the pictures of the last preview run with this tag on one sheet, film next to each when asked (Film_rebuild python)"""
import sys
from PIL import Image, ImageDraw
tag, out, C, *f = sys.argv[1:]; C = int(C); film = "film" in f; f = [q for q in f if q != "film"]; I = []
for i, q in enumerate(f):
    if film: I.append((q, f"runs/dance/film/{int(q):04d}.jpg"))
    I.append((q, f"runs/dance/{tag}/{i:03d}.jpg"))
w, h = 640, 467; S = Image.new("RGB", (C * w, -(-len(I) // C) * h)); d = ImageDraw.Draw(S)
for i, (q, p) in enumerate(I): S.paste(Image.open(p).convert("RGB").resize((w, h)), (i % C * w, i // C * h)); d.text((i % C * w + 8, i // C * h + 6), q, fill="yellow", font_size=28)
S.save(out, quality=86)
