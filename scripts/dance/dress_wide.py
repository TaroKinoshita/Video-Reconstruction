"""width and hem of the skirt in the picture: the film (pink and white cloth) against simulated skirts. Film_rebuild python: dress_wide.py LAST FILE.npz ...   (files in runs/dance)"""
import sys, numpy as np, cv2
from PIL import Image
D = "runs/dance/"; last = int(sys.argv[1]); P = np.load(D + "people2.npz"); cam, lens, sen, size = P["cam"], float(P["lens"]), float(P["sensor"]), P["size"]; W, H = 640, round(640 * size[1] / size[0]); k = lens / sen * W
def pix(X, f): q = (np.c_[X, np.ones(len(X))] @ np.linalg.inv(cam[f]).T)[:, :3]; return np.c_[W / 2 + k * q[:, 0] / -q[:, 2], H / 2 - k * q[:, 1] / -q[:, 2]]
def film(f, wx, wy):
    h = cv2.cvtColor(np.asarray(Image.open(D + f"film/{f + 1:04d}.jpg").convert("RGB")), cv2.COLOR_RGB2HSV); m = ((h[..., 0] > 140) & (h[..., 0] < 172) & (h[..., 1] > 45) & (h[..., 2] > 110)).astype(np.uint8); m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3))), cv2.MORPH_CLOSE, np.ones((9, 9))); n, l, s, _ = cv2.connectedComponentsWithStats(m); m = l == 1 + s[1:, 4].argmax(); m[:int(wy) + 4] = 0; return m
def shape(m): y, x = np.where(m); return (np.percentile(x, 99.5) - np.percentile(x, .5), np.percentile(y, 99.5), m.sum())
R = {"film": []}; S = {}
for n in sys.argv[2:]: z = np.load(D + n); S[n] = (z["woman_0_skirt_v"], z["woman_0_skirt_f"]); R[n] = []
for f in range(last):
    b = P["woman_0_skirt_v"][f].reshape(-1, 48, 3)[0]; c = pix(b, f).mean(0); m = film(f, *c); R["film"].append(shape(m))
    for n, (V, F) in S.items():
        q = np.zeros((H, W), np.uint8); [cv2.fillConvexPoly(q, t, 1) for t in pix(V[f], f)[F].round().astype(np.int32)]; q[:int(c[1]) + 4] = 0; R[n].append(shape(q))
for n, r in R.items(): r = np.array(r); d = np.abs(np.diff(r, axis=0)); print(f"WIDE {n:26s} width px median {np.median(r[:, 0]):5.0f} 90% {np.percentile(r[:, 0], 90):5.0f} | area median {np.median(r[:, 2]):6.0f} | change per frame: width {d[:, 0].mean():4.1f} area {100 * (d[:, 2] / r[1:, 2]).mean():4.1f} %")
