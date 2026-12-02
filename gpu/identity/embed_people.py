"""Appearance embedding of every person label in a cut (runs in an env with torch, e.g. WSL gvhmr env).

  python embed_people.py VIDEO.mp4 MASKS.npz OUT.npz [--model dinov2_vitl14]

For each mask label: up to 12 frames where it is largest, crop its box (padded 10 %, background greyed out),
DINOv2 CLS embedding (L2-normalised), averaged and normalised again. Writes labels, emb [N, D], frames used.
"""
import argparse

import cv2
import numpy as np
import torch

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("masks")
ap.add_argument("out")
ap.add_argument("--model", default="dinov2_vitl14")
a = ap.parse_args()
cap = cv2.VideoCapture(a.video)
frames = []
while True:
    ok, f = cap.read()
    if not ok:
        break
    frames.append(f[..., ::-1])
m = np.load(a.masks)["masks"]
dev = "cuda" if torch.cuda.is_available() else "cpu"
net = torch.hub.load("facebookresearch/dinov2", a.model).to(dev).eval()
mean, std = np.array([0.485, 0.456, 0.406]), np.array([0.229, 0.224, 0.225])
labels, embs = [], []
for lab in [int(x) for x in np.unique(m) if x]:
    area = (m == lab).reshape(len(m), -1).sum(1)
    ts = [t for t in np.argsort(-area)[:12] if area[t] > 400]
    if not ts:
        continue
    crops = []
    for t in ts:
        f = frames[min(t, len(frames) - 1)]
        mk = cv2.resize((m[t] == lab).astype(np.uint8), (f.shape[1], f.shape[0]), interpolation=cv2.INTER_NEAREST)
        ys, xs = np.nonzero(mk)
        y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
        py, px = int(0.1 * (y1 - y0)), int(0.1 * (x1 - x0))
        y0, y1, x0, x1 = max(0, y0 - py), min(f.shape[0], y1 + py), max(0, x0 - px), min(f.shape[1], x1 + px)
        c = np.where(mk[y0:y1, x0:x1, None] > 0, f[y0:y1, x0:x1], 127).astype(np.float32) / 255
        c = cv2.resize(c, (224, 224))
        crops.append(((c - mean) / std).transpose(2, 0, 1))
    with torch.no_grad():
        e = net(torch.tensor(np.stack(crops), dtype=torch.float32, device=dev)).cpu().numpy()
    e /= np.linalg.norm(e, axis=1, keepdims=True)
    e = e.mean(0)
    labels.append(lab)
    embs.append(e / np.linalg.norm(e))
np.savez(a.out, labels=np.array(labels), emb=np.array(embs, np.float32))
print("ok", a.out, labels)
