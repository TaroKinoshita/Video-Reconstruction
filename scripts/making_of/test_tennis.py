"""Making-of: test of the animations drawn by code (no video software). python scripts/making_of/test_tennis.py   Film -> objects -> body -> camera -> flight out into the 3D scene -> new camera, generated. Output runs/making_of/test/test_tennis.mp4 (1920x1080, 24 fps)."""
import json, subprocess, numpy as np, cv2; from pathlib import Path; from PIL import Image, ImageDraw, ImageFont
H = Path("runs/human/tennis"); T = Path("runs/making_of/test"); W, Hh = 1920, 1080; S = 1.5; X0 = (W-1218)//2; BG = np.array([11, 13, 13], np.float32); ORG = (255, 150, 60); K = 120; A2 = np.float32([[S, 0, X0], [0, S, 0]])
ease = lambda t: (lambda x: x*x*(3-2*x))(float(np.clip(t, 0, 1))); F = lambda n: ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", n)
film = lambda i: np.asarray(Image.open(H/f"frames/{i+1:05d}.png").convert("RGB")).astype(np.float32)
place = lambda im, fl=cv2.INTER_CUBIC: cv2.warpAffine(im, A2, (W, Hh), flags=fl, borderValue=tuple(float(v) for v in BG) if im.ndim == 3 else 0)
tag_im = {}
def tag(im, s, a=1.):    # one small word at the upper left
    if s not in tag_im: q = Image.new("L", (600, 60)); ImageDraw.Draw(q).text((0, 6), s, font=F(34), fill=255); tag_im[s] = np.asarray(q).astype(np.float32)[..., None]/255
    m = tag_im[s]*a; im[40:100, 48:648] = im[40:100, 48:648]*(1-m)+np.float32([240, 240, 236])*m; return im
def line(im, p, q, t, col, w):    # a line that grows from p to q
    if t > 0: r = (p[0]+(q[0]-p[0])*t, p[1]+(q[1]-p[1])*t); cv2.line(im, tuple(int(v*16) for v in p), tuple(int(v*16) for v in r), col, w, cv2.LINE_AA, 4)
m = np.load(H/"masks.npz")["masks"][K]; pr = np.load(H/"props_masks.npz")["masks"][K]; bl = np.load(H/"recut/ball_masks.npz")["masks"][K]
O = [("player", (m == 4) & (pr != 2), (255, 176, 0)), ("racket", pr == 2, (235, 70, 110)), ("ball", bl > 0, (215, 255, 60)), ("net", m == 1, (90, 200, 255)), ("people", np.isin(m, (5, 6, 7, 8, 9)), (0, 205, 190)), ("chair", m == 2, (250, 235, 170)), ("stands", m == 3, (120, 110, 235))]
O = [(n, cv2.GaussianBlur(place(k.astype(np.float32), cv2.INTER_LINEAR), (0, 0), 1.2), np.float32(c)) for n, k, c in O]
sk = np.load(H/"gvhmr_skeleton.npz"); q = (sk["K"][K] @ sk["joints_cam"][K].T).T; J2 = q[:, :2]/q[:, 2:]*S+[X0, 0]; par = sk["parents"]; dep = [0]*22
for i in range(1, 22): dep[i] = dep[par[i]]+1
cal = json.loads((H/"court/calibration.json").read_text(encoding="utf-8")); R = np.array([f for f in cal["frames"] if f["frame"] == K][0]["R"]); C = np.array(cal["centre_m"])
def proj(P):
    P = (np.asarray(P, float)-C) @ R.T; return P[:, :2]/P[:, 2:]*2104.06*S+[406*S+X0, 360*S], P[:, 2]
a, b, sv = 5.485, 11.885, 6.4; L = [((-a, -b), (a, -b)), ((-a, b), (a, b)), ((-a, -b), (-a, b)), ((a, -b), (a, b)), ((-4.115, -b), (-4.115, b)), ((4.115, -b), (4.115, b)), ((-4.115, -sv), (4.115, -sv)), ((-4.115, sv), (4.115, sv)), ((0, -sv), (0, sv))]
LP = []
for p, r in L: u, z = proj([[p[0]+(r[0]-p[0])*t, p[1]+(r[1]-p[1])*t, 0] for t in np.linspace(0, 1, 60)]); LP.append([(u[i], u[i+1]) for i in range(59) if z[i] > .3 and z[i+1] > .3])
fly = json.loads((T/"fly/fly.json").read_text()); base = np.clip(place(film(K)), 0, 255); full = film(K)
def vid(p): 
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vf", "scale=1234:1080", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout; return np.frombuffer(r, np.uint8).reshape(-1, 1080, 1234, 3)
out = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{Hh}", "-r", "24", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", str(T/"test_tennis.mp4")], stdin=subprocess.PIPE); n = 0
def put(im):
    global n; im = np.clip(im, 0, 255).astype(np.uint8); out.stdin.write(im.tobytes())
    if n % 14 == 0: Image.fromarray(im).resize((640, 360), 3).save(T/f"s_{n:04d}.jpg", quality=88)
    n += 1
for p in T.glob("s_*.jpg"): p.unlink()
for i in range(K-32, K+1): put(tag(place(film(i)), "VIDEO"))
for i in range(84):    # objects, one after another, wiped from the bottom to the top
    im = base.copy()
    for k, (nm, mk, c) in enumerate(O):
        t = ease((i-6-k*8)/14); e = np.clip((np.arange(Hh)[:, None]-(1-t)*1100)/18, 0, 1).astype(np.float32); w = mk*e*(1-ease((i-74)/10)); im = im*(1-.62*w[..., None])+c*.62*w[..., None]
    put(tag(im, "OBJECTS"))
dark = base*.45+BG*.55
for i in range(52):    # the body, from the hips outwards
    x = ease(i/10); im = np.ascontiguousarray(base*(1-x)+dark*x)
    for j in range(1, 22): line(im, J2[par[j]], J2[j], ease((i-4-dep[j]*4)/6), ORG, 7)
    for j in range(22):
        if i > (4 if j == 0 else 9+dep[j]*4): cv2.circle(im, tuple(int(v*16) for v in J2[j]), 8*16, (250, 250, 245), -1, cv2.LINE_AA, 4)
    put(tag(im, "BODY MOTION"))
for i in range(52):    # the court lines, from which the camera follows
    im = np.ascontiguousarray(dark.copy()); im = np.ascontiguousarray(im)
    for k, seg in enumerate(LP): [line(im, p, r, 1, (255, 90, 60), 5) for p, r in seg[:int(len(seg)*ease((i-2-k*3)/16))]]
    put(tag(im, "CAMERA"))
z = [(k, r, 1) for seg in LP for k, r in seg]; N = len(fly)
for i in range(N+30):    # out of the picture, into the 3D scene
    f = min(i, N-1); im = np.asarray(Image.open(T/f"fly/{f:04d}.png").convert("RGB")).astype(np.float32); p = np.float32([[u*W, v*Hh] for u, v, _ in fly[str(f)]]); M = cv2.getPerspectiveTransform(np.float32([[0, 0], [812, 0], [812, 720], [0, 720]]), p[1:]); q = cv2.warpPerspective(full, M, (W, Hh)); mk = cv2.warpPerspective(np.ones((720, 812), np.float32), M, (W, Hh))[..., None]
    x = ease(i/14); al = .96-.35*ease((i-10)/20)+.35*ease((i-40)/20); im = im*x+BG*(1-x); im = np.ascontiguousarray(im*(1-mk*al)+q*mk*al)
    if fly[str(f)][0][2] > .3: [line(im, p[0], p[k], 1, ORG, 2) for k in range(1, 5)]
    [line(im, p[k], p[k % 4+1], ease(i/10), ORG, 3) for k in range(1, 5)]; put(tag(im, "3D SCENE"))
c = [p for p in Path("runs/pipeline/tennis_v2v/controls").glob("controls_orbit90*")][0]; A, B = vid(c/"control_clay.mp4"), vid("runs/tennis/main/orbit90__clay_inv__s43/video.mp4"); x0 = (W-1234)//2
for i in range(min(len(A), len(B))-24):    # the grey 3D video, wiped to the generated one
    t = ease((i-22)/34); w = int(1234*t); im = np.tile(BG, (Hh, W, 1)); q = A[i].copy(); q[:, :w] = B[i][:, :w]; im[:, x0:x0+1234] = q
    if 0 < w < 1234: im[:, x0+w-2:x0+w+2] = ORG
    put(tag(im, "NEW CAMERA" if t < .5 else "GENERATED"))
out.stdin.close(); out.wait(); print(n, "frames", n/24)
