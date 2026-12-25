"""film frames of the woman, cut out large: dress_film.py OUT.jpg FRAME...  (Film_rebuild python)"""
import sys, os, io, subprocess
from PIL import Image, ImageDraw
import numpy as np
f = [int(q) for q in sys.argv[2:]]; P = np.load("runs/dance/people2.npz" if os.path.exists("runs/dance/people2.npz") else "runs/dance/people.npz"); W, H = P["size"]; B = P["woman_0_body_v"]; C = 4; w, h = 640, 800
sel = "+".join(f"eq(n\\,{q-1})" for q in f); raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.environ["LOCALAPPDATA"] + "/vrecon/work/F062/F062_shot00.mp4", "-vf", f"select={sel},scale={W}:{H}", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
S = Image.new("RGB", (C * w, -(-len(f) // C) * h)); d = ImageDraw.Draw(S)
for i, q in enumerate(sorted(f)):
    a = Image.frombytes("RGB", (int(W), int(H)), raw[i * W * H * 3:(i + 1) * W * H * 3]); m = np.linalg.inv(P["cam"][q - 1]); x = B[q - 1] @ m[:3, :3].T + m[:3, 3]; k = P["lens"] / P["sensor"] * W; u = W / 2 - x[:, 0] / x[:, 2] * k; v = H / 2 + x[:, 1] / x[:, 2] * k
    c = (u.min() + u.max()) / 2; t = v.min() - 10; hh = v.max() - v.min() + 30; ww = hh * w / h; S.paste(a.crop((int(c - ww / 2), int(t), int(c + ww / 2), int(t + hh))).resize((w, h), 3), (i % C * w, i // C * h)); d.text((i % C * w + 8, i // C * h + 6), str(q), fill="yellow", font_size=36)
S.save(sys.argv[1], quality=88)
