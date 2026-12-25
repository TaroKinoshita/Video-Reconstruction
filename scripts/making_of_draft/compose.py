"""Making-of draft: 13 scenes drawn by code, silent. Needs the pictures of render3d.py.
PYTHON scripts/making_of_draft/compose.py [--fps 12] [--k 1] [--only 4,5] [--still]
Writes DIR/parts/NN.mp4 and, when all scenes exist, DIR/making_of.mp4.
PYTHON needs numpy, opencv and pillow (this .venv has no pillow; ../Film_rebuild/.venv has all three).
--still writes a contact sheet (5 pictures per scene) instead of the videos."""
import argparse, json, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("--fps", type=float, default=12); ap.add_argument("--k", type=float, default=1)
ap.add_argument("--dir", default="runs/making_of_draft"); ap.add_argument("--only", default=""); ap.add_argument("--still", action="store_true"); ap.add_argument("--lang", default="en")
A = ap.parse_args()
FPS, K = A.fps, A.k
W, H = round(1280 * K), round(720 * K)
OUT = Path(A.dir); PARTS = "parts_ja" if A.lang == "ja" else "parts"; MO = Path("runs/making_of_draft/more"); R3 = OUT / "r3d"; HT = Path("runs/human/tennis")
BG = np.array([14, 17, 22], np.float32)
CY, OR, WH, GR = (70, 205, 255), (255, 154, 60), (240, 241, 238), (120, 126, 136)
PX, PY, PW, PH = 313, 40, 654, 580          # film picture on the canvas (render3d.py uses the same place)
SRC_FPS, F0 = 29.827, 157.9                 # film frame at the start of the generated window
CTL = Path("runs/pipeline/tennis_v2v/controls"); GEN = Path("runs/tennis/main")
clamp = lambda x, a=0., b=1.: min(b, max(a, x))
ease = lambda x: (lambda t: t * t * (3 - 2 * t))(clamp(x))
ramp = lambda t, a, b: ease((t - a) / (b - a))


# ---------- drawing ----------
def canvas(): return np.broadcast_to(BG, (H, W, 3)).copy()


@lru_cache(64)
def font(n): return ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", round(n * K))


@lru_cache(64)
def font_ja(n): f = ImageFont.truetype("C:/Windows/Fonts/NotoSansJP-VF.ttf", round(n * .93 * K)); f.set_variation_by_axes([500]); return f


def plain(s): return s.replace("°", "").isascii()


def font_of(s, n): return font(n) if plain(s) else font_ja(n)


def say(s):
    """the Japanese version of an on-screen text (--lang ja); "|" = where a line may break"""
    if A.lang != "ja": return s
    from words_ja import JA
    return JA.get(s, s).replace("|", "")


@lru_cache(256)
def _text(s, n):
    s = say(s); f = font_of(s, n); dy = 0 if plain(s) else font(n).getbbox("H")[1] - f.getbbox("国")[1]; b = f.getbbox(s); im = Image.new("L", (b[2] + 4, b[3] + 6)); ImageDraw.Draw(im).text((0, dy), s, font=f, fill=255)
    return np.asarray(im, np.float32)[..., None] / 255


def text(im, s, x, y, n=20, col=WH, a=1., anchor="l"):
    if a <= 0 or not s: return
    m = _text(s, n) * a; h, w = m.shape[:2]; x, y = round(x * K), round(y * K)
    x -= dict(l=0, c=w // 2, r=w)[anchor]; x0, y0 = max(x, 0), max(y, 0); x1, y1 = min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0: return
    m = m[y0 - y:y1 - y, x0 - x:x1 - x]; im[y0:y1, x0:x1] = im[y0:y1, x0:x1] * (1 - m) + np.float32(col) * m


def line(im, p, q, col, w=2, a=1., grow=1.):
    if a <= 0 or grow <= 0: return
    q = (p[0] + (q[0] - p[0]) * grow, p[1] + (q[1] - p[1]) * grow)
    ok, p2, q2 = cv2.clipLine((-2000, -2000, 6000, 5000), tuple(int(np.clip(v, -1e6, 1e6)) for v in p), tuple(int(np.clip(v, -1e6, 1e6)) for v in q))
    if not ok: return
    if max(map(abs, (*p, *q))) < 5000: p2, q2 = p, q
    P, Q = (tuple(int(round(v * K * 16)) for v in z) for z in (p2, q2)); c = tuple(float(v) for v in col)
    if a >= .99: cv2.line(im, P, Q, c, max(1, round(w * K)), cv2.LINE_AA, 4); return
    o = im.copy(); cv2.line(o, P, Q, c, max(1, round(w * K)), cv2.LINE_AA, 4); im[:] = im * (1 - a) + o * a


def dot(im, p, r, col, a=1.):
    if a <= 0 or max(map(abs, p)) > 5000: return
    o = im if a >= .99 else im.copy(); cv2.circle(o, tuple(int(round(v * K * 16)) for v in p), int(round(r * K * 16)), tuple(float(v) for v in col), -1, cv2.LINE_AA, 4)
    if a < .99: im[:] = im * (1 - a) + o * a


def rect(im, x, y, w, h, col, t=2, a=1.):
    for p, q in (((x, y), (x + w, y)), ((x + w, y), (x + w, y + h)), ((x + w, y + h), (x, y + h)), ((x, y + h), (x, y))): line(im, p, q, col, t, a)


def paste(im, src, x, y, w, h, a=1.):
    """src (float RGB) covers the box: scaled, centre-cropped"""
    x0, y0, w, h = round(x * K), round(y * K), round(w * K), round(h * K); s = max(w / src.shape[1], h / src.shape[0])
    if w < 2 or h < 2: return
    q = cv2.resize(src, (max(w, round(src.shape[1] * s)), max(h, round(src.shape[0] * s))), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    cy, cx = (q.shape[0] - h) // 2, (q.shape[1] - w) // 2; q = np.clip(q[cy:cy + h, cx:cx + w], 0, 255)
    xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
    if xb <= xa or yb <= ya: return
    q = q[ya - y0:yb - y0, xa - x0:xb - x0]; im[ya:yb, xa:xb] = im[ya:yb, xa:xb] * (1 - a) + q * a


def wipe(a, b, x, bar=WH):
    """left of canvas x: b, right of it: a, with a bright bar"""
    c = round(clamp(x, 0, 1280) * K); o = a.copy(); o[:, :c] = b[:, :c]
    if 0 < c < W: line(o, (x, PY - 8), (x, PY + PH + 8), bar, 2)
    return o


# ---------- material ----------
@lru_cache(24)
def film(f): return np.asarray(Image.open(HT / f"frames/{int(clamp(round(f), 1, 312)):05d}.png").convert("RGB"), np.float32)


@lru_cache(16)
def vid(path, h=580, crop="", t0=0, dur=0):
    """whole video as (frames, fps); crop = ffmpeg crop expression"""
    path = str(path); p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height,r_frame_rate", "-of", "csv=p=0", path], capture_output=True, text=True, check=True).stdout.strip().split(",")
    w0, h0 = int(p[0]), int(p[1]); n, d = p[2].split("/")
    if crop: w0, h0 = (int(v) for v in crop.split(":")[:2])
    hh = round(h * K / 2) * 2; ww = round(w0 * hh / h0 / 2) * 2; vf = (f"crop={crop}," if crop else "") + f"scale={ww}:{hh}:flags=lanczos"
    b = subprocess.run(["ffmpeg", "-v", "error", "-threads", "2", *(["-ss", str(t0), "-t", str(dur)] if dur else []), "-i", path, "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(b, np.uint8).reshape(-1, hh, ww, 3), int(n) / int(d)


def at(v, t): return v[0][int(clamp(t * v[1], 0, len(v[0]) - 1))].astype(np.float32)


@lru_cache(8)
def cams(s): return json.loads((R3 / s / "cams.json").read_text())


@lru_cache(24)
def _r3(s, i): return np.asarray(Image.open(R3 / s / f"{i:04d}.png").convert("RGBA").resize((W, H)) if K != 1 else Image.open(R3 / s / f"{i:04d}.png").convert("RGBA"), np.float32)


def r3(s, t):
    """(rgb, alpha, camera record) of a 3D shot at time t"""
    c = cams(s); i = int(clamp(round(t * c["fps"]), 0, len(c["frames"]) - 1)); q = _r3(s, i)
    return q[..., :3], q[..., 3:] / 255, c["frames"][str(i)]


def over(im, s, t, a=1.):
    rgb, al, c = r3(s, t); im[:] = im * (1 - al * a) + rgb * al * a; return c


def proj(P, X):
    X = np.atleast_2d(np.asarray(X, float)); q = np.c_[X, np.ones(len(X))] @ np.array(P).T; w = q[:, 3:]
    return np.c_[(q[:, 0] / w[:, 0] + 1) / 2 * 1280, (1 - q[:, 1] / w[:, 0]) / 2 * 720], w[:, 0]


def seg3(im, P, a, b, col, w=2, al=1., grow=1.):
    """3D segment, cut at the camera plane"""
    a, b = np.array(a, float), np.array(b, float); b = a + (b - a) * grow; (_, wa), (_, wb) = proj(P, a), proj(P, b); wa, wb = wa[0], wb[0]; e = .15
    if wa < e and wb < e or al <= 0: return
    if wa < e: a = a + (b - a) * (e - wa) / (wb - wa)
    elif wb < e: b = b + (a - b) * (e - wb) / (wa - wb)
    p, _ = proj(P, [a, b]); line(im, p[0], p[1], col, w, al)


def frustum(M, d):
    """camera centre and the corners of the film picture at distance d"""
    M = np.array(M); x, y = 406 / 2104.06 * d, 360 / 2104.06 * d
    return M[:3, 3], [(M @ [u, v, -d, 1])[:3] for u, v in ((-x, y), (x, y), (x, -y), (-x, -y))]


def draw_frustum(im, P, M, d, col, a=1., picture=None, pa=1.):
    C, Q = frustum(M, d); p, w = proj(P, Q)
    if picture is not None and (w > .2).all() and abs(p).max() < 6000 and pa > 0:
        h, ww = picture.shape[:2]; T = cv2.getPerspectiveTransform(np.float32([[0, 0], [ww, 0], [ww, h], [0, h]]), np.float32(p * K))
        q = cv2.warpPerspective(picture, T, (W, H), flags=cv2.INTER_AREA); m = cv2.warpPerspective(np.ones((h, ww), np.float32), T, (W, H))[..., None] * pa; im[:] = im * (1 - m) + np.clip(q, 0, 255) * m
    for i in range(4): seg3(im, P, Q[i], Q[(i + 1) % 4], col, 2, a); seg3(im, P, C, Q[i], col, 1.5, a * .8)
    c, w = proj(P, C)
    if w[0] > .5: dot(im, c[0], 6, col, a)


a_, b_, s_, g_ = 5.485, 11.885, 6.4, 4.115
COURT = [((-a_, -b_), (a_, -b_)), ((-a_, -b_), (-a_, b_)), ((-g_, -b_), (-g_, b_)), ((-g_, -s_), (g_, -s_)), ((0, -s_), (0, s_)), ((g_, -b_), (g_, b_)), ((a_, -b_), (a_, b_)), ((-g_, s_), (g_, s_)), ((-a_, b_), (a_, b_))]


@lru_cache(1)
def tracks(): return json.loads((R3 / "tracks.json").read_text())


def bones(im, P, f, grow=1., a=1., col=CY):
    T = tracks(); J = T["frames"][str(int(clamp(round(f), 150, 312)))]["j"]; par = T["parents"]; dep = {}
    for n in J: dep[n] = 0 if not par[n] else dep[par[n]] + 1
    m = max(dep.values())
    for n in J:
        g = clamp(grow * (m + 1) - dep[n])
        if par[n] and g > 0: seg3(im, P, J[par[n]], J[n], col, 4, a, g)
    for n in J:
        if grow * (m + 1) >= dep[n] + (1 if par[n] else 0): dot(im, proj(P, J[n])[0][0], 5, WH, a)


def src_P(f):
    c = cams("src")["frames"]; return min(c.values(), key=lambda r: abs(r["f"] - f))["P"]


def filmpanel(im, f, a=1., dim=1.): paste(im, film(f) * dim, PX, PY, PW, PH, a)


STEP = ["WATCH", "MEASURE", "BUILD", "GENERATE"]      # MOVE (scene 9) is cut


def bar(im, k, a=1.):
    k = min(k, 3); y = round(630 * K); g = np.linspace(0, .8 * a, H - y, dtype=np.float32)[:, None, None]; im[y:] = im[y:] * (1 - g) + BG * g
    for i, s in enumerate(STEP):
        x = 640 + (i - 1.5) * 170; on = i == k
        line(im, (x - 72, 668), (x + 72, 668), WH if on else (52, 58, 68), 4 if on else 2, a); text(im, s, x, 679, 17, WH if on else GR, a, "c")


def title(im, s, t, T, a0=0., col=WH): text(im, s, 44, 36, 34, col, ramp(t, a0, a0 + .5) * (1 - ramp(t, T - .4, T)))


def legend(im, a=1., first="MEASURED"):
    for i, (c, s) in enumerate(((CY, first), (OR, "GUESSED"))): dot(im, (1110, 52 + i * 30), 7, c, a); text(im, s, 1128, 42 + i * 30, 19, WH, a)


# ---------- scenes: (seconds, function of time) ----------
def s1(t, T):
    im = canvas()
    if t < 5.6: filmpanel(im, F0 + t * SRC_FPS); title(im, "ONE VIDEO", t, 5.6)
    else:
        w = max(0, t - 6.2); paste(im, at(vid(GEN / "orbit90__clay_inv__s43/video.mp4"), w), PX, PY, PW, PH); title(im, "ANY CAMERA", t, T, 6.2, CY)
        rect(im, PX, PY, PW, PH, CY, 3, 1 - ramp(t, 6, 7.2)); text(im, "GENERATED", PX + 12, PY + PH - 34, 20, WH, ramp(t, 7, 7.6))
    return im


def s2(t, T):
    f = F0 + 2.3 * SRC_FPS; w = 2.3
    def L(k):
        im = canvas()
        if k == 0: paste(im, at(vid(GEN / "source__clay_inv__s43/video.mp4"), w), PX, PY, PW, PH)
        if k == 1: q = canvas(); over(q, "src", w); im[round(PY * K):round((PY + PH) * K), round(PX * K):round((PX + PW) * K)] = q[round(PY * K):round((PY + PH) * K), round(PX * K):round((PX + PW) * K)]
        if k == 2:
            P = src_P(f)
            for p, q in COURT: seg3(im, P, (*p, 0), (*q, 0), WH, 2)
            bones(im, P, f); m = np.zeros((H, W, 1), np.float32); m[round(PY * K):round((PY + PH) * K), round(PX * K):round((PX + PW) * K)] = 1; im = im * m + BG * (1 - m); rect(im, PX, PY, PW, PH, GR, 1)
        if k == 3: filmpanel(im, f)
        return im
    if t < 2.2: im = canvas(); paste(im, at(vid(GEN / "orbit90__clay_inv__s43/video.mp4"), 5.1 * (1 - ramp(t, .2, 2.2))), PX, PY, PW, PH)
    else:
        k = min(2, int((t - 2.2) / 1.6)); u = ramp((t - 2.2) - k * 1.6, .3, 1.3) if t < 7 else 1; im = wipe(L(k), L(k + 1), PX - 10 + (PW + 20) * u) if u < 1 else L(k + 1)
    title(im, "HOW?", t, T, .3); bar(im, 0, ramp(t, 6.8, 7.8)); return im


FIND = [("stands", (120, 110, 235), -1.0), ("people", (0, 205, 190), -.55), ("net", (90, 200, 255), -.25), ("racket", (235, 70, 110), .9), ("player", (255, 176, 0), .75), ("ball", (215, 255, 60), 1.15)]


@lru_cache(1)
def find_masks():
    k = 120; m = np.load(HT / "masks.npz")["masks"][k]; p = np.load(HT / "props_masks.npz")["masks"][k]; b = np.load(HT / "recut/ball_masks.npz")["masks"][k]
    d = dict(player=(m == 4) & (p != 2), racket=p == 2, ball=b > 0, net=m == 1, people=np.isin(m, (5, 6, 7, 8, 9)) | (m == 2), stands=m == 3); return {n: v.astype(np.float32) for n, v in d.items()}


def s3(t, T):
    im = canvas(); M = find_masks(); fr = film(121); order = ["player", "racket", "ball", "net", "people", "stands"]; out = ramp(t, 7.6, 9.6) * (1 - 0 * t)
    paste(im, fr * (1 - .82 * out) + BG * .82 * out, PX, PY, PW, PH)
    for n, col, z in FIND:
        k = order.index(n); u = ramp(t, .8 + k * 1.05, 1.5 + k * 1.05)
        if u <= 0: continue
        s = PH / 720 * (1 + .10 * z * out); tx = PX + PW / 2 + 150 * z * out - 406 * s; ty = PY + PH / 2 - 24 * z * out - 360 * s; F = np.float32([[s * K, 0, tx * K], [0, s * K, ty * K]])
        m = cv2.warpAffine(cv2.GaussianBlur(M[n], (0, 0), .8), F, (W, H), flags=cv2.INTER_LINEAR)[..., None]; q = cv2.warpAffine(fr, F, (W, H), flags=cv2.INTER_LINEAR)
        c = q * (1 - .55 * u) + np.float32(col) * .55 * u; im = im * (1 - m * u) + c * m * u
        ys, xs = np.nonzero(M[n]); x, y = (np.median(xs), ys.min()) if n not in ("stands", "net") else (np.median(xs), np.median(ys))
        flash = u * (1 - ramp(t, 2.0 + k * 1.05, 2.5 + k * 1.05)) * (1 - out); text(im, n, tx + x * s, ty + y * s - (30 if n not in ("stands", "net") else 10), 22, WH, flash, "c")
    title(im, "FIND", t, T); bar(im, 1); return im


def s4(t, T):
    im = canvas(); P = cams("cam")["frames"]["0"]["P"]
    if t < 7:
        filmpanel(im, F0, 1, 1 - .62 * ramp(t, .6, 1.6)); near = [0, 2, 3, 1]
        for j, i in enumerate(near): seg3(im, P, (*COURT[i][0], 0), (*COURT[i][1], 0), CY, 3, 1, ramp(t, 1.2 + j * .45, 2.2 + j * .45))
        u = ramp(t, 4.4, 6.2); a = ramp(t, 3.2, 3.9)       # the regulation court, from above, flies onto the lines
        for p, q in COURT:
            X = np.linspace(np.r_[p, 0], np.r_[q, 0], 24); s, w = proj(P, X); flat = np.c_[1125 + X[:, 0] * 14, 330 - X[:, 1] * 14]; ok = w > .5; z = flat * (1 - u) + np.clip(s, -3000, 4000) * u
            for c in range(23):
                if ok[c] and ok[c + 1] or u < .02: line(im, z[c], z[c + 1], WH, 2, a)
    else:
        c = over(im, "cam", t - 7, 1); e = ramp(t, 7, 8); P = c["P"]
        if e < 1: q = canvas(); filmpanel(q, F0, 1, .38); im = q * (1 - e) + im * e
        for p, q in COURT: seg3(im, P, (*p, 0), (*q, 0), CY, 2, 1 - .5 * ramp(t, 9, 11))
        draw_frustum(im, P, c["src"], 7, WH, ramp(t, 8.2, 9.5), film(F0), ramp(t, 8.2, 9.5)); C = proj(P, frustum(c["src"], 7)[0])[0][0]
        text(im, "CAMERA ", C[0], C[1] + 14, 22, WH, ramp(t, 12.6, 13.4), "c")
    title(im, "CAMERA", t, T) if t < 12 else None; bar(im, 1); return im


def s5(t, T):
    im = canvas(); f = F0 + 28 * clamp(t / 6)
    if t < 6.6:
        P = src_P(f); filmpanel(im, f, 1 - ramp(t, 5.4, 6.4), 1 - .6 * ramp(t, .5, 1.5)); u = ramp(t, 3.4, 5.0)
        if t >= 6: over(im, "body3d", 0, ramp(t, 6, 6.6))
        q = im.copy(); over(q, "body", (f - F0) / SRC_FPS); y = round((PY + 40 + (PH - 40) * u) * K)      # the body fills in from the head down
        if u > 0: im[:y] = q[:y]
        bones(im, P, f, ramp(t, .9, 3.0), 1 - ramp(t, 4.8, 5.8))
        if 0 < u < 1: line(im, (520, y / K), (760, y / K), CY, 2)
    else: over(im, "body3d", t - 6)
    title(im, "BODY", t, T); bar(im, 1 if t < 6 else 2); return im


@lru_cache(1)
def racket_masks(): return np.load(HT / "props_masks.npz")["masks"][157:200] == 2


@lru_cache(1)
def ball_seen():
    b = np.load(HT / "recut/ball_masks.npz")["masks"]; T = tracks()["frames"]; r = {}
    for f in range(158, 313):
        ys, xs = np.nonzero(b[f - 1])
        if len(xs): p = proj(src_P(f), T[str(f)]["ball"])[0][0]; q = (PX + xs.mean() * PH / 720, PY + ys.mean() * PH / 720); r[f] = np.hypot(*(p - q)) < 25
    return r


def s6(t, T):
    im = canvas()
    if t < 6:
        f = round(F0 + 12 + 14 * clamp(t / 6)); m = racket_masks()[f - 158]; q = canvas(); filmpanel(q, f, 1, 1 - .45 * ramp(t, .4, 1.2)); u = ramp(t, 2.6, 4.4)
        M3 = q.copy(); over(M3, "body", (f - F0) / SRC_FPS); ys, xs = np.nonzero(m)
        z = 1 + 1.3 * ramp(t, 0, 1.6); cen = np.mean([[np.mean(np.nonzero(racket_masks()[g - 158])[1]), np.mean(np.nonzero(racket_masks()[g - 158])[0])] for g in range(170, 185) if racket_masks()[g - 158].any()], 0)
        cx, cy = PX + cen[0] * PH / 720, PY + cen[1] * PH / 720; q = q * (1 - u) + M3 * u
        if len(xs):
            S = PH / 720; cs, _ = cv2.findContours(cv2.resize(m.astype(np.uint8), None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            for c in cs: cv2.polylines(q, [np.int32(((c[:, 0] + .5) / 4 * S + [PX, PY]) * K * 16)], True, tuple(map(float, CY)), max(1, round(1.5 * K)), cv2.LINE_AA, 4)
        e = (z - 1) / 1.3; tx = e * max(640 - cx * 2.3, 1280 - (PX + PW) * 2.3); ty = e * (330 - cy * 2.3)
        im = np.clip(cv2.warpAffine(q, np.float32([[z, 0, tx * K], [0, z, ty * K]]), (W, H), flags=cv2.INTER_LINEAR, borderValue=tuple(map(float, BG))), 0, 255)
        im[round(640 * K):] = BG
    else:
        c = over(im, "ball", t - 6); P, f = c["P"], c["f"]; X = tracks()["frames"]; seen = ball_seen(); pts = {g: proj(P, X[str(g)]["ball"])[0][0] for g in range(203, int(f) + 1)}
        for g in range(204, int(f) + 1):
            if not seen.get(g) and g % 2: line(im, pts[g - 1], pts[g], OR, 2.5)
        for g in pts:
            if seen.get(g): dot(im, pts[g], 5, CY)
        b0, b1 = (np.array(X[str(min(g, 312))]["ball"]) for g in (int(f), int(f) + 1)); dot(im, proj(P, b0 + (b1 - b0) * (f - int(f)))[0][0], 6, (215, 255, 60)); legend(im, ramp(t, 6.5, 7.2))
    title(im, "RACKET", t, 6) if t < 6 else title(im, "BALL", t, T, 6); bar(im, 1 if t < 6 else 2); return im


def s7(t, T):
    im = canvas(); f = F0 + .3 * max(0, t - 2) * SRC_FPS
    if t < 5:
        filmpanel(im, f, 1 - ramp(t, 3.0, 4.6)); rect(im, PX, PY, PW, PH, CY, 2, ramp(t, .4, 1.2) * (1 - ramp(t, 3, 3.2)))
    if t > 2:
        q = im.copy(); c = over(q, "venue", t - 2); r = ramp(t, 2, 3.4)       # the space outside the picture opens up
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32) / K; d = np.maximum(np.abs(xx - 640) - PW / 2, np.abs(yy - 330) - PH / 2); m = (d < r * 340) & (d > 0) if t < 3.0 else (d < r * 340) & ((d > 0) | (t > 4.6)); m = m.astype(np.float32)
        if 3.0 <= t <= 4.6: m = np.maximum(m, ramp(t, 3.0, 4.6))
        im = im * (1 - m[..., None]) + q * m[..., None]; draw_frustum(im, c["P"], c["src"], 9, CY, ramp(t, 3.2, 4) * (1 - .3 * ramp(t, 16, 20)), film(f), .9 * (1 - ramp(t, 3, 4.6)) if t > 4.6 else 0)
    title(im, "BEYOND", t, T, .3); text(im, "THE FRAME", 44, 74, 34, WH, ramp(t, .3, .8) * (1 - ramp(t, T - .4, T))); legend(im, ramp(t, 5, 6), "IN THE VIDEO"); bar(im, 2); return im


def s8(t, T):
    w = t * 5.17 / T; f = F0 + w * SRC_FPS; a = canvas(); filmpanel(a, f); b = canvas(); over(b, "src", w); x = PX + PW * (.5 - .46 * np.cos(t * 2 * np.pi / T * 1.5)); im = b.copy(); c = round(x * K); x0 = round(PX * K)
    im[:, :x0] = b[:, :x0] * .45 + BG * .55; im[:, round((PX + PW) * K):] = b[:, round((PX + PW) * K):] * .45 + BG * .55; im[:round(PY * K)] = BG; im[round((PY + PH) * K):] = BG
    im[round(PY * K):round((PY + PH) * K), x0:c] = a[round(PY * K):round((PY + PH) * K), x0:c]; line(im, (x, PY - 8), (x, PY + PH + 8), WH, 3); dot(im, (x, 330), 9, WH)
    text(im, "VIDEO", PX + 12, PY + PH - 34, 20, WH); text(im, "3D", PX + PW - 12, PY + PH - 34, 20, WH, 1, "r"); title(im, "CHECK", t, T); bar(im, 2); return im


def s9(t, T):
    im = canvas(); u = clamp(t - .8, 0, 10.3); c = over(im, "move", u); P = c["P"]; F = cams("move")["frames"]; now = [r for r in F.values() if r["f"] <= c["f"] + 1e-6]
    al = [proj(P, np.array(r["v"])[:3, 3])[0][0] for r in F.values()]
    for p, q in list(zip(al, al[1:]))[::2]: line(im, p, q, GR, 2)
    pt = al[:len(now)]
    for p, q in zip(pt, pt[1:]): line(im, p, q, CY, 4)
    draw_frustum(im, P, c["src"], 3.2, GR, .7); draw_frustum(im, P, c["v"], 3.6, CY, 1)
    paste(im, at(vid(CTL / "controls_orbit90+dolly-60/control_clay.mp4", 330), u / 2), 40, 306, 372, 327); rect(im, 40, 306, 372, 327, CY, 3); title(im, "MOVE", t, T); bar(im, 3); return im


@lru_cache(1)
def refs(): return [np.asarray(Image.open(f"runs/tennis/refs/{n}.png").convert("RGB"), np.float32) for n in ("player_full", "player_serve", "player_upper", "venue_stands")]


def s10(t, T):
    im = canvas(); clay = vid(CTL / "controls_orbit90+dolly-60/control_clay.mp4"); gen = vid(GEN / "orbit90__clay_inv__s43/video.mp4")
    if t < 5:
        e = ramp(t, 3.4, 4.9); a = ramp(t, .2, .9); x, w = 70 * (1 - e) + PX * e, 500 * (1 - e) + PW * e; y, h = 100 * (1 - e) + PY * e, 443 * (1 - e) + PH * e
        for i, q in enumerate(refs()):
            u = ramp(t, 1 + i * .35, 1.6 + i * .35); X = 700 + (i % 2) * 262; Y = 100 + (i // 2) * 228; s = 1 - e; paste(im, q, X * s + 560 * e + 60 * (1 - u), Y * s + 250 * e, 250 * s + 160 * e, 215 * s + 160 * e, u * (1 - ramp(t, 4.3, 4.9)))
        text(im, "+", 634, 285, 60, WH, ramp(t, 1.2, 1.8) * (1 - ramp(t, 3.2, 3.6)), "c"); paste(im, at(clay, 0), x, y, w, h, a); text(im, "3D", 70, 552, 20, WH, a * (1 - ramp(t, 3.2, 3.6))); text(im, "LOOK", 700, 552, 20, WH, ramp(t, 1.2, 1.8) * (1 - ramp(t, 3.2, 3.6)))
    else:
        u = t - 5; w = u / 1.05 if u < 5.43 else (u - 5.43) / 1.05; a, b = canvas(), canvas(); paste(a, at(clay, w), PX, PY, PW, PH); paste(b, at(gen, w), PX, PY, PW, PH); x = PX + PW * ramp(u, .8, 4.6); im = wipe(a, b, x, CY) if u < 4.6 else b
        text(im, "GENERATED", PX + 12, PY + PH - 34, 20, WH, ramp(u, 2, 3))
    title(im, "GENERATE", t, T); bar(im, 4); return im


def s11(t, T):
    im = canvas(); h = T / 2; k = int(t >= h); u = (t - k * h); w = min(5.15, u * .78); a = ramp(u, 0, .4); c, g = (("controls_orbit90+dolly-60", "orbit90"), ("controls_dolly-100+crane4", "dolly"))[k]
    L = [film(F0 + w * SRC_FPS), at(vid(CTL / c / "control_clay.mp4", 360), w), at(vid(GEN / f"{g}__clay_inv__s43/video.mp4", 360), w)]
    for i, (q, s) in enumerate(zip(L, ("SOURCE", "3D", "RESULT"))): x = 30 + i * 412; paste(im, q, x, 148, 396, 351, a if i else 1); text(im, s, x + 198, 512, 24, CY if i == 2 else WH, 1, "c")
    bar(im, 4); return im


# name, first frame of the timeline, seconds shown; film and 3D pictures by more_all.sh and more_film.sh, 24 a second
MORE = [("F062", 5, 7), ("F076", 48, 6), ("F012", 84, 5), ("S056", 96, 4)]


@lru_cache(4)
def pic(p): return np.asarray(Image.open(p).convert("RGB"), np.float32)


def more(i, u, ours):
    n, f, _ = MORE[i]; return pic(MO / (n if ours else n + "_film") / f"f{f + int(u * 24 + .01):04d}.jpg")


def s12(t, T):
    im = canvas(); i = 0; u = t
    while i < len(MORE) - 1 and u >= MORE[i][2]: u -= MORE[i][2]; i += 1
    d = MORE[i][2]; A_, B_ = more(i, u, 0), more(i, u, 1); ar = A_.shape[1] / A_.shape[0]; split = ramp(u, d * .52, d * .52 + .6); w1 = min(1180, 560 * ar); w2 = 612; w = w1 * (1 - split) + w2 * split; h = w / ar; y = 335 - h / 2
    x = 640 - w1 / 2; xa = x * (1 - split) + 20 * split; xb = x * (1 - split) + 648 * split; c = ramp(u, d * .12, d * .45)
    paste(im, A_, xa, y, w, h)
    if split > 0: paste(im, B_, xb, y, w, h)
    else: q = im.copy(); paste(q, B_, xa, y, w, h); n = round((xa + w * c) * K); im[:, :n] = q[:, :n]; line(im, (xa + w * c, y - 6), (xa + w * c, y + h + 6), WH, 3) if 0 < c < 1 else None
    s = ramp(u, d * .52 + .3, d * .52 + .7); text(im, "FILM", xa + w / 2, y + h + 12, 22, WH, s, "c"); text(im, "3D", xb + w / 2, y + h + 12, 22, WH, s if split else ramp(c, .5, .9), "c")
    text(im, "MORE SCENES", 44, 24, 30, WH, 1 - ramp(t, 3, 3.6)); return im


def s13(t, T):
    im = canvas(); e = ramp(t, 2.6, 4.2); cells = [(20 + c * 415, 20 + r * 232) for r in range(3) for c in range(3) if (r, c) != (1, 1)]
    src = [lambda i=i: more(i, min(t, 4.2), 1) for i in range(4)]; film_ = lambda: film(F0 + min(t, 4.2) * SRC_FPS); clay = lambda: at(vid(CTL / "controls_orbit90+dolly-60/control_clay.mp4", 360), min(t, 4.2)); order = [src[0], film_, src[1], lambda: at(vid(GEN / "source__clay_inv__s43/video.mp4", 360), t), lambda: at(vid(GEN / "dolly__clay_inv__s43/video.mp4", 360), t), src[2], clay, src[3]]
    for (x, y), g in zip(cells, order): paste(im, g(), x, y, 407, 224, (1 - e) * ramp(t, 0, .4))
    x, y, w, h = 435, 252, 407, 224; paste(im, at(vid(GEN / "orbit90__clay_inv__s43/video.mp4"), min(t, 2.45)), x * (1 - e) + PX * e, y * (1 - e) + PY * e, w * (1 - e) + PW * e, h * (1 - e) + PH * e)
    text(im, "ONE VIDEO. ANY CAMERA.", 640, 645, 36, WH, ramp(t, 4, 4.8), "c"); return im * (1 - ramp(t, 5.6, 6)) + BG * ramp(t, 5.6, 6)


P5 = Path("runs/p5/tennis"); BARE = Path("runs/p1/drafts/tennis/r1/workspace/output/reconstruction.mp4"); HOLD, HL = 3.12, 2.4      # the follow-through, shown still


def s14(t, T):
    """the same video given to Claude alone (Blender through MCP, nothing measured) against the whole pipeline (its best result, runs/tennis/main). 3D: the same camera move; generated: Claude alone exists with a 45 degree turn only, which the caption says"""
    im = canvas(); A1, B1 = 7., 8.4
    if t < A1:
        w = min(5.1, t * .74); a = ramp(t, 0, .5); q = 1 - ramp(t, A1 - .4, A1)
        for i, (s, n, c) in enumerate(((film(F0 + w * SRC_FPS), "VIDEO", WH), (at(vid(BARE, 480, t0=(F0 - 1) / SRC_FPS, dur=5.3), w), "CLAUDE ALONE", OR))):
            x = 92 + i * 562; paste(im, s, x, 122, 534, 473, a * q); text(im, n, x + 267, 604, 24, c, a * q, "c")
        cap = "Claude gets only the video and Blender. Nothing is measured: every pose is guessed by eye."
    else:
        k = int(t >= A1 + B1); u = t - A1 - k * B1; hold = HOLD / .88; w = min(5.12, u * .88 if u < hold else HOLD if u < hold + HL else (u - HL) * .88); a = ramp(u, 0, .4); g = ramp(u, hold, hold + .35) * (1 - ramp(u, hold + HL, hold + HL + .3))
        O = "orbit90+dolly-60"; bare, ours = (P5 / "out/s1_bare_orbit45__s43/video.mp4", GEN / "orbit90__clay_inv__s43/video.mp4") if k else (P5 / f"bare_{O}/control_clay_lit.mp4", CTL / f"controls_{O}/control_clay.mp4")
        for i, (s, n, c) in enumerate(((film(F0 + w * SRC_FPS), "VIDEO", WH), (at(vid(bare, 420), w), "CLAUDE ALONE", OR), (at(vid(ours, 420), w), "OUR PIPELINE", CY))):
            x = 26 + i * 414; paste(im, s, x, 150, 400, 350, a if i else 1); text(im, n, x + 200, 512, 23, c, 1, "c"); rect(im, x, 150, 400, 350, c, 4, g)
        text(im, "AFTER THE HIT", 640, 556, 26, WH, g, "c"); text(im, ("The real player lunges forward. Claude alone leans only a little. Our pipeline keeps the lunge.", "In the final video the lunge is gone for Claude alone. Our pipeline keeps it.")[k], 640, 590, 21, (200, 208, 216), g, "c")
        cap = ("The two 3D scenes, same new camera. Claude alone leaves the unseen side empty.", "The videos generated from them. Claude alone: camera turns 45°. Ours: 90°.")[k]; text(im, cap, 44, 78, 22, (200, 208, 216), ramp(u, .1, .6) * (1 - ramp(u, B1 - .4, B1)))
    text(im, "VS CLAUDE ALONE", 44, 30, 34, WH, ramp(t, 0, .5) * (1 - ramp(t, T - .4, T)))
    if t < A1: text(im, cap, 44, 78, 22, (200, 208, 216), ramp(t, .3, .9) * (1 - ramp(t, A1 - .4, A1)))
    return im


WITH = [("MEASURE", [("SAM 3.1", "cuts out player, racket, ball"), ("4RC", "rough depth"), ("OpenCV", "court lines to camera"), ("GVHMR + SMPL-X", "body motion")]),
        ("BUILD", [("Claude Opus 5.5", "plans the stadium"), ("GPT Image 2.5", "sketches the unseen parts"), ("NumPy", "fits racket and ball"), ("Blender 5.2", "builds and renders in Python")]),
        ("GENERATE", [("MiniMax-H3", "video from 3D and pictures"), ("ComfyUI", "runs the model"), ("RunPod", "rented GPU"), ("FFmpeg", "reads and writes video")])]


def s15(t, T):
    im = canvas(); text(im, "MADE WITH", 640, 60, 38, WH, ramp(t, 0, .5), "c")
    for c, (h, L) in enumerate(WITH):
        x = 100 + c * 375; a = ramp(t, .4 + c * .5, .9 + c * .5); text(im, h, x, 150, 22, CY, a); line(im, (x, 186), (x + 320, 186), CY, 2, a, a)
        for i, (n, u) in enumerate(L): a = ramp(t, .7 + c * .5 + i * .18, 1.2 + c * .5 + i * .18); text(im, n, x, 210 + i * 96, 28, WH, a); text(im, u, x, 246 + i * 96, 20, (165, 178, 192), a)
    return im


SC = [(12, s1), (8, s2), (12, s3), (16, s4), (14, s5), (16, s6), (24, s7), (12, s8), (12, s9), (13, lambda t, T: s10(t + 3, T + 3)), (14, s11), (22, s12), (6, s13), (23.8, s14), (10, s15)]

# finished video. Earlier ones are kept: making_of.mp4 (all 13), _v2 (without 5, 6), _v2_short (without 5, 6, 11, 12), _v3 (1:52, tool names only), _v4 (scene 14 with the half-way version of ours)

CUTS = {"making_of_v6_ja.mp4" if A.lang == "ja" else "making_of_v5.mp4": (1, 2, 3, 4, 7, 8, 10, 14, 15)}
# scene: what happens, [(tool, what it was used for)]; checked against the scripts (docs/MAKING_OF_DRAFT_PLAN.md)
NOTES = {
    1: [(0, 5.4, "One 10-second clip, filmed from one spot."), (6.4, 12, "The same serve, from a camera that was never there.")],
    2: [(.5, 8, "Rebuild the video as a 3D scene. Then film that scene again from anywhere.")],
    3: [(.4, 7.6, "Every object is cut out of the video, frame by frame."), (9.2, 12, "Each one becomes its own layer.", 470)],
    4: [(.4, 16, "Every tennis court has the same size. Matching its white lines shows where the camera stood.")],
    7: [(1, 24, "The video shows only a small part. The rest of the stadium is planned and built.")],
    8: [(.4, 12, "The 3D is laid over the video to check position, pose and racket.")],
    10: [(1.9, 13, "The grey 3D video sets motion and camera. Pictures from the clip set the look.")]}
USED = {
    3: (1.2, 100, [("SAM 3.1", "finds and tracks each thing from a text prompt such as \"tennis racket\""), ("OpenCV", "zooms in on the hand so that the small ball is found")]),
    4: (10., 100, [("OpenCV", "white lines to camera position, angle and lens"), ("4RC", "rough depth for every frame")]),
    7: (5.5, 130, [("Claude Opus 5.5", "reads the frame and writes the stadium plan"), ("GPT Image 2.5", "sketches what may be outside the frame"), ("Blender + Python", "builds stands, walls and court in metres")]),
    8: (1.0, 100, [("GVHMR", "body motion from the video"), ("SMPL-X", "turns it into a 3D body"), ("NumPy", "turns the racket until it matches its cut-out"), ("Blender", "renders the same camera")]),
    10: (2.2, 100, [("Blender", "new camera path, grey 3D video"), ("MiniMax-H3", "makes the final video from the 3D and the pictures"), ("ComfyUI", "runs it on a rented GPU")])}


def wrap(s, n, w):
    L = [""]
    if A.lang == "ja":
        from words_ja import JA
        for q in JA[s].split("|"):
            if font_ja(n).getlength(L[-1] + q) / K > w and L[-1]: L.append(q)
            else: L[-1] += q
        return L
    for q in s.split():
        z = (L[-1] + " " + q).strip()
        if font(n).getlength(z) / K > w and L[-1]: L.append(q)
        else: L[-1] = z
    return L


def shade(im, right, a):
    """dark edge under the text, so that it reads over a 3D picture"""
    if a <= 0: return
    x = np.arange(W, dtype=np.float32) / K; x = 1280 - x if right else x; m = np.clip((345 - x) / 75, 0, 1); m = (m * m * (3 - 2 * m) * .84 * a)[None, :, None]; im[:] = im * (1 - m) + BG * m


def notes(im, n, t, T):
    out = 1 - ramp(t, T - .4, T); y = 126 if n == 7 else 86
    if n in (4, 7, 8): shade(im, 0, 1); title(im, dict([(4, "CAMERA"), (7, "BEYOND"), (8, "CHECK")])[n], t, T, .3 if n == 7 else 0)
    if n == 7: text(im, "THE FRAME", 44, 74, 34, WH, ramp(t, .3, .8) * out)
    for a, b, s, *low in NOTES.get(n, []):
        y0 = low[0] if low else y; v = ramp(t, a, a + .6) * (1 - ramp(t, b - .4, b))
        for i, q in enumerate(wrap(s, 21, 250)): text(im, q, 44, y0 + i * 28, 21, (205, 212, 220), v)
    if n in USED:
        t0, y, L = USED[n]; v = ramp(t, t0, t0 + .6) * out
        if n in (4, 7, 8): shade(im, 1, v)
        if n == 7: legend(im, ramp(t, 5, 6) * out, "IN THE VIDEO")
        for k, (h, u) in enumerate(L):
            v = ramp(t, t0 + k * .5, t0 + k * .5 + .6) * out; text(im, h, 992, y, 23, CY, v); y += 30
            for q in wrap(u, 18, 262): text(im, q, 992, y, 18, (205, 212, 220), v); y += 23
            y += 20


def run(n):
    T, f0 = SC[n - 1]

    def fn(t, T):
        im = f0(t, T); notes(im, n, t, T)
        if n == list(CUTS.values())[0][-1]: a = ramp(t, T - .8, T - .1); im = im * (1 - a) + BG * a      # the end of the video
        return im
    if A.still:
        ts = [T * v for v in (.06, .24, .42, .60, .78, .95)]; return n, [cv2.resize(np.clip(fn(t, T), 0, 255).astype(np.uint8), (426, 240), interpolation=cv2.INTER_AREA) for t in ts]
    p = OUT / f"{PARTS}/{n:02d}.mp4"; p.parent.mkdir(parents=True, exist_ok=True)
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-threads", "2", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", str(p)], stdin=subprocess.PIPE)
    for i in range(round(T * FPS)): ff.stdin.write(np.clip(fn(i / FPS, T), 0, 255).astype(np.uint8).tobytes())
    ff.stdin.close(); assert ff.wait() == 0; return n, None


if __name__ == "__main__":
    cv2.setNumThreads(2); ids = [int(v) for v in A.only.split(",") if v] or list(range(1, len(SC) + 1)); res = {}
    with ProcessPoolExecutor(4) as ex:
        for n, r in ex.map(run, sorted(ids, key=lambda n: -SC[n - 1][0])): res[n] = r; print("scene", n, flush=True)
    if A.still:
        S = np.zeros((len(ids) * 244, 6 * 430, 3), np.uint8)
        for j, n in enumerate(sorted(ids)):
            for c, q in enumerate(res[n]): S[j * 244:j * 244 + 240, c * 430:c * 430 + 426] = q
        Image.fromarray(S).save(OUT / f"stills_{A.lang}.jpg", quality=88)
    for name, ids in CUTS.items():
        if A.still or not all((OUT / f"{PARTS}/{n:02d}.mp4").exists() for n in ids): continue
        (OUT / PARTS / "list.txt").write_text("".join(f"file '{n:02d}.mp4'\n" for n in ids))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-i", str(OUT / PARTS / "list.txt"), "-c", "copy", "-movflags", "+faststart", str(OUT / name)], check=True); print("joined", name)
