"""Where is each spot of the film in our render? Dense matches with RoMa (env %LOCALAPPDATA%/vrecon/envs/match, which
borrows the observe env's torch; pip romatch; weights are fetched on first use). Not part of vrecon's .venv.

  python gpu/match/run_roma.py PAIRS.npz OUT.npz      PAIRS: a, b = uint8 images [N,H,W,3] (film, render)

OUT: m [N,K,4] (film x, y, render x, y in pixels of those images), c [N,K] certainty, on a regular grid of the film.
"""
import sys
import time
import warnings

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

warnings.filterwarnings("ignore")
from romatch import roma_outdoor  # noqa: E402

torch.set_float32_matmul_precision("highest")
d = np.load(sys.argv[1])
A, B = d["a"], d["b"]
n, H, W = A.shape[:3]
net = roma_outdoor(device="cuda", coarse_res=560, upsample_res=(560, 1008) if W > 1.3 * H else 840, use_custom_corr=False)
net.symmetric = False
gx, gy = np.meshgrid(np.arange(8, W - 4, 8), np.arange(8, H - 4, 8))
grid = torch.tensor(np.stack([2 * gx.ravel() / W - 1, 2 * gy.ravel() / H - 1], 1), dtype=torch.float32, device="cuda")[None, None]
M, C, t0 = [], [], time.time()
for a, b in zip(A, B):
    with torch.inference_mode():
        warp, cert = net.match(Image.fromarray(a), Image.fromarray(b), device="cuda")
        warp, cert = warp.reshape(*warp.shape[-3:]).float(), cert.reshape(*cert.shape[-2:]).float()
        w = F.grid_sample(warp[None, ..., 2:].permute(0, 3, 1, 2), grid, align_corners=False)[0, :, 0].T.cpu().numpy()
        c = F.grid_sample(cert[None, None], grid, align_corners=False)[0, 0, 0].cpu().numpy()
    M.append(np.c_[gx.ravel(), gy.ravel(), (w[:, 0] + 1) / 2 * W, (w[:, 1] + 1) / 2 * H].astype(np.float32))
    C.append(c.astype(np.float32))
np.savez_compressed(sys.argv[2], m=np.stack(M), c=np.stack(C), size=[W, H])
print("pairs", n, "seconds", round(time.time() - t0), "peak GB", round(torch.cuda.max_memory_allocated() / 1e9, 1))
