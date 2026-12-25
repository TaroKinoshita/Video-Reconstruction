"""Making-of: storyboard picture from the material that exists. Output runs/making_of/storyboard.jpg"""
import subprocess, numpy as np; from pathlib import Path; from PIL import Image, ImageDraw, ImageFont
T = Path("runs/making_of/test"); V = Path("runs/venue/tennis"); C = Path("runs/recipes/tennis_scene/props/final"); G = Path("runs/tennis/main"); w, h = 620, 349; BG = (11, 13, 13); OR = (255, 150, 60)
f = lambda n, b="bahnschrift.ttf": ImageFont.truetype("C:/Windows/Fonts/"+b, n)
def fr(p, t): r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(p), "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True).stdout; import io; return Image.open(io.BytesIO(r)).convert("RGB")
I = lambda p: Image.open(p).convert("RGB")
def cut(im, a, b): s = max(a/im.width, b/im.height); q = im.resize((round(im.width*s), round(im.height*s)), 3); x, y = (q.width-a)//2, (q.height-b)//2; return q.crop((x, y, x+a, y+b))
def row(L, arrow=False):
    n = len(L); g = 26 if arrow else 4; a = (w-g*(n-1))//n; b = min(h, int(a*.95) if n > 1 else h) if n < 4 else h//2; o = Image.new("RGB", (w, h), BG); d = ImageDraw.Draw(o); y = (h-b)//2
    for i, im in enumerate(L):
        o.paste(cut(im, a, b), (i*(a+g), y))
        if arrow and i: x = i*(a+g); d.polygon([(x-20, h//2-9), (x-6, h//2), (x-20, h//2+9)], fill=OR)
    return o
def grid(L, c): r = -(-len(L)//c); o = Image.new("RGB", (w, h), BG); [o.paste(cut(im, w//c-4, h//r-4), (i%c*(w//c), i//c*(h//r))) for i, im in enumerate(L)]; return o
o90 = next(Path("runs/pipeline/tennis_v2v/controls").glob("controls_orbit90*"))/"control_clay.mp4"; src = lambda t: fr("runs/human/tennis/tennis.mp4", t); t8 = I(T/"truth_syn2_08.jpg"); t11 = I(T/"truth_syn2_11.jpg"); test = lambda t: fr(T/"test_tennis.mp4", t)
tr = lambda a, r, c: a.crop((c*640, r*352, c*640+640, r*352+352)); syn = [fr(f"evaluation/synthetic_v2/syn2_{i:02d}/video.mp4", 1.5) for i in range(1, 13)]; look = lambda m, t: fr(C/f"controls_{m}/control_look.mp4", t); vw = I(V/"fal2c/views.png")
P = [("1  0:00", "ONE VIDEO, ANY CAMERA", row([src(4), fr(G/"orbit90__clay_inv__s43/video.mp4", 2.6)], 1)), ("2  0:10", "VIDEO > 3D > NEW VIDEO", row([src(4), fr(o90, 2.6), fr(G/"orbit90__clay_inv__s43/video.mp4", 2.6)], 1)), ("3  0:20", "KNOWN ANSWER", row([tr(t8, 1, 0).crop((150, 80, 520, 330)), tr(t8, 1, 1).crop((150, 80, 520, 330)), tr(t8, 1, 2).crop((150, 80, 520, 330))], 1)),
 ("4  0:45", "12 TESTS / SIDE VIEW", grid(syn, 4)), ("5  0:55", "OBJECTS", test(4.4)), ("6  1:07", "BODY MOTION", row([test(6.6).crop((351, 0, 1569, 1080)), fr(C/"controls_source/control_clay.mp4", 4)], 1)), ("7  1:22", "CAMERA", grid([test(8.7), test(10.3), test(10.8), test(12.4)], 2)), ("8  1:37", "RACKET + BALL", cut(I("runs/human/tennis/props_masks_check.png"), w, h)),
 ("9  1:52", "BEYOND THE FRAME", row([I(V/"outside/canvas.png"), I(V/"outside/natural_medium_0.png"), I(T/"fly/0071.png")], 1)), ("10  2:10", "ONE SCENE, MANY LAYERS", grid([fr(C/f"controls_source/control_{k}.mp4", 4) for k in ("look", "clay", "depth", "canny", "id")]+[look("orbit180", 6)], 3)), ("11  2:22", "GENERATED", test(14.7)), ("12  2:42", "BEFORE / AFTER", cut(fr("runs/p5/tennis/s1_orbit45_side_by_side.mp4", 2), w, h)),
 ("13  2:52", "SAME SERVE, 3 CAMERAS", row([fr(G/f"{k}__clay_inv__s43/video.mp4", 2.2) for k in ("source", "dolly", "orbit90")]))]
S = Image.new("RGB", (1920, 5*(h+62)+10), BG); d = ImageDraw.Draw(S)
for i, (n, t, im) in enumerate(P): X, Y = 10+i%3*640, 10+i//3*(h+62); d.text((X, Y+6), n, font=f(24), fill=OR); d.text((X+115, Y+6), t, font=f(24), fill=(238, 238, 234)); S.paste(cut(im, w, h) if im.size != (w, h) else im, (X, Y+42))
S.save("runs/making_of/storyboard.jpg", quality=90)
