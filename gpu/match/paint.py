"""The film's own colours for every part of the set (env %LOCALAPPDATA%/vrecon/envs/match, torch).

  python gpu/match/paint.py WORK      reads WORK/dump.npz (scene/stage_skin.py) and WORK/film.npz (rgb [N,H,W,3], ok [N,H,W])

Every spot of a part is looked up in all film frames that see it (not behind something, not next to an edge of something
nearer, no people there). The sharpest views count most, and what differs from most views (passers-by, flashes, smoke) does
not count. In a film of several cuts every cut keeps its own light: it has its own picture where it saw the part. Spots no frame sees take their neighbours' colours. What lies behind everything becomes the sky. WORK/skins.json.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import torch
import torch.nn.functional as F

work = Path(sys.argv[1])
d, v = np.load(work / "dump.npz"), np.load(work / "film.npz")
G = "cuda"
N, H, W = v["rgb"].shape[:3]
rgb = torch.tensor(v["rgb"]).permute(0, 3, 1, 2)  # uint8, on the CPU until needed
ok = torch.tensor(v["ok"])
f = torch.tensor(d["f"] * W / d["z"].shape[2], dtype=torch.float32, device=G)
cam = torch.tensor(d["cam"], dtype=torch.float32, device=G)


def layers(z, ok, r, gap):
    """A spot counts when nothing clearly nearer is within r px of it (1280 wide): set and film are a few px apart."""
    z = F.interpolate(torch.tensor(np.where(z > 1e8, 1e8, z))[:, None], (H, W), mode="nearest")
    r = max(1, round(r * W / 1280))
    near = -F.max_pool2d(-z, 2 * r + 1, 1, r)
    ok = ok[:, None] & ~(near < (1 - gap) * z - gap)
    return torch.cat([rgb.float() / 255, ok.float(), torch.clamp(1 / z, max=100)], 1).half().to(G)


place = layers(d["z"], ok, 6, 0.1)
folk = layers(d["zp"], torch.tensor(v["folk"]), 2, 0.05) if "zp" in d.files else None
del rgb


cut = torch.tensor(d["where"][:, 0], device=G)
cuts = sorted(set(d["where"][:, 0].tolist()))
cuts = cuts if len(cuts) > 1 else []


def colours(P, n=None, far=False, at=None, K=0):
    """P [K,3] points (or directions, far=True), n normals -> colours [K,3] and how well seen [K]."""
    S, C = [], []
    stack = place if at is None else folk
    for i in range(N):
        if at is not None:  # a person: the spot is somewhere else in every frame
            P, n = at(i)
            if P is None:
                S.append(torch.zeros(K, device=G)), C.append(torch.zeros(K, 3, device=G))
                continue
        K = len(P)
        q = (P if far else P - cam[i, :3, 3]) @ cam[i, :3, :3]
        dz = -q[:, 2]
        uv = torch.stack([q[:, 0], -q[:, 1]], 1) / dz.clamp(min=1e-4)[:, None] * f[i] + torch.tensor([W / 2, H / 2], device=G)
        g = torch.stack([uv[:, 0] / W, uv[:, 1] / H], 1) * 2 - 1
        s = F.grid_sample(stack[i:i + 1].float(), g[None, None], align_corners=False, mode="bilinear")[0, :, 0].T
        see = (dz > 0.05) & (g.abs() < 1).all(1) & (s[:, 3] > 0.98)
        if far:
            see &= s[:, 4] < 1e-6
            w = torch.ones_like(dz)
        else:
            tol = 0.05 if at is None else 0.01 + 0.03 / dz.clamp(min=0.3)
            see &= (s[:, 4] * dz > 1 - tol) & (s[:, 4] * dz < 1 + tol)
            dist = q.norm(dim=1).clamp(min=0.05)
            face = ((cam[i, :3, 3] - P) * n).sum(1) / dist
            if at is not None:
                see &= face > 0.15
            w = f[i] / dist * face.abs()
        rim = (1 - g.abs()).min(1).values  # towards the rim of a picture it counts less, so that no border shows
        S.append(w * see * (0.4 + 0.6 * (rim / 0.25).clamp(0, 1)))
        C.append(s[:, :3])
    S, C = torch.nan_to_num(torch.stack(S)), torch.nan_to_num(torch.stack(C))
    own = [mix(S[cut == c], C[cut == c], 5) for c in cuts] if at is None else []
    return *mix(S, C, 5 if at is None else 9), own


def mix(S, C, sharp):
    top = S.max(0).values
    S = S / top.clamp(min=1e-6)
    any_ = torch.where(S[..., None] > 0.15, C, torch.nan)
    m = torch.nan_to_num(any_.nanmedian(0).values)
    w = S**sharp * torch.exp(-0.5 * ((C - m[None]) ** 2).sum(-1) / 0.12**2) + 1e-6 * S
    return (w[..., None] * C).sum(0) / w.sum(0).clamp(min=1e-9)[:, None], top


def spread(img, seen):
    """Fill what nobody saw from its surroundings, coarser the farther away."""
    if seen.all():
        return img
    a, w = [img * seen[None]], [seen.float()[None]]
    while min(a[-1].shape[1:]) > 2:
        a.append(F.avg_pool2d(a[-1][None], 2, ceil_mode=True)[0])
        w.append(F.avg_pool2d(w[-1][None], 2, ceil_mode=True)[0])
    out = a[-1] / w[-1].clamp(min=1e-6)
    for x, y in zip(a[-2::-1], w[-2::-1]):
        up = F.interpolate(out[None], x.shape[1:], mode="bilinear", align_corners=False)[0]
        k = y.clamp(max=1)
        out = torch.where(k > 1e-4, x / y.clamp(min=1e-6) * k + up * (1 - k), up)
    return torch.where(seen[None], img, out)


def grow(img, have, n=6):
    """Every piece of the map goes on a few pixels past its border, so that no seam shows."""
    for _ in range(n):
        w = F.avg_pool2d(have.float()[None, None], 3, 1, 1)[0]
        x = F.avg_pool2d((img * have)[None], 3, 1, 1)[0] / w.clamp(min=1e-6)
        img = torch.where(have[None], img, torch.where(w > 0, x, img))
        have = have | (w[0] > 0)
    return img, have


def over(all_, img, seen, map_, r=None):
    """One cut's own picture on the common one, with a soft border."""
    img, have = grow(img, seen)
    r = r or max(2, img.shape[1] // 100)
    a, m = seen.float()[None, None], map_.float()[None, None]
    hole = F.max_pool2d(((map_ & ~seen).float())[None, None], 3, 1, 1)  # inside the map only
    a = 1 - F.avg_pool2d(F.max_pool2d(hole, 2 * r + 1, 1, r), 2 * r + 1, 1, r)[0]
    return torch.where(have[None], img * a + all_ * (1 - a), all_)


def save(img, name, seen=None, map_=None):
    if seen is not None:  # small gaps are filled, large unseen areas fade out; only the map's own pixels have a say
        k = max(2, img.shape[1] // 128)
        a, m = seen.float()[None, None], map_.float()[None, None]
        big = F.max_pool2d(a, 2 * k + 1, 1, k)
        soft = -F.max_pool2d(-torch.where(m > 0, big, torch.ones_like(big)), 2 * k + 1, 1, k)
        soft = F.avg_pool2d(soft * m, 5, 1, 2) / F.avg_pool2d(m, 5, 1, 2).clamp(min=1e-6)
        soft = grow(soft[0] * map_, map_)[0]
        img = torch.cat([img[[2, 1, 0]], soft])
        (work / name).write_bytes(cv2.imencode(".png", (img.clamp(0, 1) * 255).round().byte().permute(1, 2, 0).cpu().numpy(), [cv2.IMWRITE_PNG_COMPRESSION, 1])[1].tobytes())
        return name
    a = (img.clamp(0, 1) * 255).round().byte().permute(1, 2, 0).cpu().numpy()[:, :, ::-1]
    (work / name).write_bytes(cv2.imencode(".png", a)[1].tobytes())
    return name


eyes, parts = cam[:, :3, 3].cpu().numpy(), {}
for k, name in enumerate(d["names"]):
    P, U = d[f"P{k}"], d[f"U{k}"]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    area = np.linalg.norm(n, axis=1) / 2
    e1, e2 = U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]
    ua = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2
    if area.sum() <= 0 or ua.sum() <= 0:
        continue
    mid = P.mean(1)[np.argsort(-area)[:400]]
    dist = np.linalg.norm(mid[:, None] - eyes[None], axis=2).min(1)
    if f"V{k}" in d.files:  # sharp enough for the nearest fifth of the frames
        c = np.median(d[f"V{k}"], 1)
        c = np.linalg.norm(c - eyes, axis=1)
        dist = c[np.isfinite(c)] if np.isfinite(c).any() else dist
    per_m = np.sqrt(area.sum() / ua.sum())  # metres across the whole map
    T = int(2 ** np.clip(np.ceil(np.log2(per_m * float(f.max()) / np.percentile(dist, 20))), 6, 11 if cuts else 12))
    idx = np.full((T, T), -1, np.int32)
    q = np.round(np.c_[U[..., 0].ravel() * T - 0.5, (1 - U[..., 1].ravel()) * T - 0.5] * 16).astype(np.int32).reshape(-1, 3, 2)
    for i, t in enumerate(q):
        cv2.fillConvexPoly(idx, t, i, lineType=8, shift=4)
    y, x = np.nonzero(idx >= 0)
    t = idx[y, x]
    uv = np.c_[(x + 0.5) / T, 1 - (y + 0.5) / T] - U[t, 0]
    det = e1[t, 0] * e2[t, 1] - e1[t, 1] * e2[t, 0]
    det = np.where(np.abs(det) < 1e-14, 1e-14, det)
    b1 = np.clip((uv[:, 0] * e2[t, 1] - uv[:, 1] * e2[t, 0]) / det, 0, 1)
    b2 = np.clip((e1[t, 0] * uv[:, 1] - e1[t, 1] * uv[:, 0]) / det, 0, 1)
    s = np.maximum(b1 + b2, 1)
    b1, b2 = b1 / s, b2 / s
    X = P[t, 0] + b1[:, None] * (P[t, 1] - P[t, 0]) + b2[:, None] * (P[t, 2] - P[t, 0])
    live = f"V{k}" in d.files
    if live:
        shape, tri = torch.tensor(d[f"V{k}"], device=G), torch.tensor(d[f"I{k}"][t], device=G)
        if not torch.isfinite(shape[:, 0, 0]).any():
            continue
        bc = torch.tensor(np.stack([1 - b1 - b2, b1, b2], 1), dtype=torch.float32, device=G)

        def where(i, a, b):
            if not torch.isfinite(shape[i, 0, 0]):
                return None, None
            c = shape[i][tri[a:b]]
            m = torch.linalg.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0])
            return (c * bc[a:b, :, None]).sum(1), m / m.norm(dim=1, keepdim=True).clamp(min=1e-12)
    nn = (n / np.maximum(2 * area, 1e-12)[:, None])[t]
    img, seen = torch.zeros(3, T, T, device=G), torch.zeros(T, T, dtype=torch.bool, device=G)
    step = 24_000_000 // N
    many = cuts if not live else []
    im_, se_ = torch.zeros(len(many), 3, T, T, device=G, dtype=torch.half), torch.zeros(len(many), T, T, dtype=torch.bool, device=G)
    for i in range(0, len(X), step):
        if live:
            c, top, own = colours(None, at=lambda j: where(j, i, i + step), K=len(X[i:i + step]))
        else:
            c, top, own = colours(torch.tensor(X[i:i + step], dtype=torch.float32, device=G), torch.tensor(nn[i:i + step], dtype=torch.float32, device=G))
        yy, xx = torch.tensor(y[i:i + step], device=G), torch.tensor(x[i:i + step], device=G)
        img[:, yy, xx], seen[yy, xx] = c.T, top > 0
        for j, (c, top) in enumerate(own):
            im_[j, :, yy, xx], se_[j, yy, xx] = c.T.half(), top > 0
    share = float(seen.sum()) / max(len(X), 1)
    map_ = torch.tensor(idx >= 0, device=G)
    if live and share > 0.1 or "whole" in d.files and d["whole"][k] and share > 0.01:  # what the film never shows of a person is like the nearest part it does show
        rest, at = torch.tensor(X, dtype=torch.float32, device=G), torch.tensor(np.c_[y, x], device=G)
        got = seen[at[:, 0], at[:, 1]]
        src = torch.nonzero(got)[:, 0]
        src = src[torch.randperm(len(src), device=G)[:12000]]
        cs = img[:, at[src, 0], at[src, 1]].T
        for part in torch.nonzero(~got)[:, 0].split(8000):
            dd, ii = torch.cdist(rest[part], rest[src]).topk(12, largest=False)
            ww = 1 / (dd + 0.01) ** 2
            img[:, at[part, 0], at[part, 1]] = ((cs[ii] * ww[..., None]).sum(1) / ww.sum(1, keepdim=True)).T
        seen[at[:, 0], at[:, 1]] = True
    if share < (1e-4 if "solid" in d.files and d["solid"][k] else 0.01):
        continue
    all_ = spread(*grow(img, seen))
    show = map_ if "solid" in d.files and d["solid"][k] else seen  # measured surfaces have no material of their own
    parts[str(name)] = save(all_, f"skin{k}_0001.png", show, map_)
    own = {}
    for j, c in enumerate(many):
        if se_[j].sum() > 0.003 * map_.sum():
            own[c] = save(over(all_, im_[j].float(), se_[j], map_), f"skin{k}_{len(own) + 2:04d}.png", show, map_)
    if own:
        parts[str(name)] = [f"skin{k}_0001.png", {str(c): i + 1 for i, c in enumerate(own)}]
    del im_, se_
    print(name, T, f"{100 * share:.0f} % seen", flush=True)
T = 1024 if cuts else 2048
lon, lat = np.meshgrid((np.arange(2 * T) + 0.5) / T * np.pi - np.pi, np.pi / 2 - (np.arange(T) + 0.5) / T * np.pi)
D = np.stack([np.cos(lat) * np.cos(lon), -np.cos(lat) * np.sin(lon), np.sin(lat)], -1).reshape(-1, 3)  # Blender's equirectangular axes
img, seen = torch.zeros(3, T * 2 * T, device=G), torch.zeros(2 * T * T, dtype=torch.bool, device=G)
step = 24_000_000 // N
im_, se_ = torch.zeros(len(cuts), 3, 2 * T * T, device=G, dtype=torch.half), torch.zeros(len(cuts), 2 * T * T, dtype=torch.bool, device=G)
for i in range(0, len(D), step):
    c, top, own = colours(torch.tensor(D[i:i + step], dtype=torch.float32, device=G), far=True)
    img[:, i:i + step], seen[i:i + step] = c.T, top > 0
    for j, (c, top) in enumerate(own):
        im_[j, :, i:i + step], se_[j, i:i + step] = c.T.half(), top > 0
img, seen = img.reshape(3, T, 2 * T), seen.reshape(T, 2 * T)
sky = None
if seen.float().mean() > 2e-5:
    k = T  # wrapped round, so that the seam does not show
    a, b = torch.cat([img[:, :, -k:], img, img[:, :, :k]], 2), torch.cat([seen[:, -k:], seen, seen[:, :k]], 1)
    all_ = spread(a, b)[:, :, k:-k]
    sky, own = save(all_, "sky_0001.png"), {}
    for j, c in enumerate(cuts):
        s = se_[j].reshape(T, 2 * T)
        if s.any():
            own[c] = save(over(all_, im_[j].reshape(3, T, 2 * T).float(), s, torch.ones_like(s)), f"sky_{len(own) + 2:04d}.png")
    if own:
        sky = [sky, {str(c): i + 1 for i, c in enumerate(own)}]
    print("sky", f"{100 * float(seen.float().mean()):.1f} % seen")
(work / "skins.json").write_text(json.dumps({"parts": parts, "sky": sky}), encoding="utf-8")
