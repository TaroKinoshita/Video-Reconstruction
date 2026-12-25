"""film | render pairs: render_sheet.py OUT.jpg DIR FRAME ...  (Film_rebuild python)"""
import subprocess, sys, os
from pathlib import Path
from PIL import Image, ImageDraw
D = Path("runs/dance"); f = [int(q) for q in sys.argv[3:]]; C = min(2, len(f)); w, h = 960, 700; S = Image.new("RGB", (C * 2 * w, -(-len(f) // C) * h)); d = ImageDraw.Draw(S)
for i, q in enumerate(f):
    p = D / f"film/{q:04d}.jpg"
    if not p.exists(): p.parent.mkdir(exist_ok=True); subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(Path(os.environ["LOCALAPPDATA"]) / "vrecon/work/F062/F062_shot00.mp4"), "-vf", f"select=eq(n\\,{q - 1}),scale=640:-1", "-frames:v", "1", str(p)])
    for j, x in enumerate((p, D / sys.argv[2] / f"{q:04d}.png")): S.paste(Image.open(x).convert("RGB").resize((w, h)), ((i % C * 2 + j) * w, i // C * h))
    d.text((i % C * 2 * w + 8, i // C * h + 6), str(q), fill="yellow", font_size=32)
S.save(sys.argv[1], quality=88)
