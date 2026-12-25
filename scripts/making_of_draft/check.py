"""Check a finished making-of video: decodes to the end, no sound, sudden picture changes, contact sheet.
Film_rebuild python, from the repo root: check.py VIDEO.mp4 SHEET.jpg [seconds between pictures, default 3]"""
import json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
v, out = sys.argv[1:3]; step = float(sys.argv[3]) if len(sys.argv) > 3 else 3.
i = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", v], capture_output=True, encoding="utf-8").stdout)
dur = float(i["format"]["duration"]); s = i["streams"]; print("streams", [(q["codec_type"], q.get("width"), q.get("height"), q.get("nb_frames")) for q in s], "seconds", round(dur, 2))
w, h = 480, 270; N = 6; n = round(dur * 24); cut = [n * k // N for k in range(N + 1)]


def part(k):                       # six parts at the same time; each starts one frame early, so that no change is missed
    a = max(0, cut[k] - 1); q = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a / 24:.5f}", "-i", v, "-frames:v", str(cut[k + 1] - a), "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    x = np.frombuffer(q.stdout, np.uint8).reshape(-1, h, w, 3); return a, x, q.stderr.decode("utf-8", "replace")


R = list(ThreadPoolExecutor(3).map(part, range(N))); print("frames read", sum(len(x) for _, x, _ in R) - (N - 1), "of", n, "| errors:", " ".join(e for *_, e in R).strip() or "none")
J = [(a + k + 1, float(q)) for a, x, _ in R for k, q in enumerate(np.abs(np.diff(x[:, ::3, ::3].astype(np.int16), axis=0)).mean((1, 2, 3)))]
print("sudden changes (second, size):", [(round(f / 24, 2), round(q, 1)) for f, q in J if q > 12])
T = np.arange(step / 2, dur, step); C = 6; S = Image.new("RGB", (C * w, -(-len(T) // C) * h)); d = ImageDraw.Draw(S)
for k, t in enumerate(T):
    f = int(t * 24); a, x, _ = next(r for r in reversed(R) if r[0] <= f); S.paste(Image.fromarray(x[min(f - a, len(x) - 1)]), (k % C * w, k // C * h)); d.text((k % C * w + 6, k // C * h + h - 24), f"{t:.1f}", fill="yellow", font_size=18)
S.save(out, quality=88)
