"""Why does the skirt flap? The skirt alone on a short stretch of the dance with one thing changed at a time.
nedo python: dress_check.py NAME [key=value ...]   dress options (stiff, kick, flare, crisp, net, air, sub, iters ...) or cloth options with c_ (c_density=.35, c_tri_ke=40, c_damping=2); grabs=0; smooth=1 (waist and body carried on a smooth curve between frames)"""
import argparse, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); import torch, nedo_run as R, dress as DR
from common import *   # noqa
o = dict(q.split("=") for q in sys.argv[2:]); last = int(o.pop("last", 46)); grabs = int(o.pop("grabs", 1)); a = argparse.Namespace(alone=True, first=0, last=last, pre=10, sub=10, iters=20, kick=30., na=120, nr=27, length=.75, flare=3.6, puff=.42, stiff=16., net=15., air=1.5, crisp=3.); cl = {}
for k, v in o.items():
    if k.startswith("c_"): cl[k[2:]] = float(v)
    else: setattr(a, k, type(getattr(a, k))(float(v)))
P = np.load(PEOPLE); body = P["woman_0_body_v"]; BF = P["woman_0_body_f"]; z = np.load(D / "part_top_dress.npz"); v, F, q = z["v"], z["F"], z["waist"]; s = Skin(body, BF, DR.T.G, v); c = v[q] - v[q].mean(0); q = q if np.cross(c, np.roll(c, -1, 0))[:, 2].sum() > 0 else q[::-1]; ring = np.stack([s.at(f, np.clip(s.gap, .005, .02))[q] for f in range(last)])
if not grabs: DR.GRABS = []
solve = R.solve; t0 = time.time(); R.solve = lambda *x, **k: solve(*x, **{**k, **cl}); import dress_top; hands = dress_top.cut(P)[3]["hands"]
sk, pe, uv, nr2, na2 = DR.skirt(a, P, body, BF, ring, hands); S = sk.reshape(last, a.nr, a.na, 3); up = S[:, 0].mean(1)
rel = S - up[:, None, None]; sp = np.linalg.norm(np.diff(rel, axis=0), axis=-1) * 23.976; L = np.linalg.norm(np.diff(S, axis=1), axis=-1).sum(1) / a.length; ac = np.linalg.norm(np.diff(rel[:, -1], 2, axis=0), axis=-1) * 23.976 ** 2; g = np.linalg.norm(np.diff(ring.mean(1), 2, axis=0), axis=-1) * 23.976 ** 2
N = np.linalg.norm(np.diff(np.concatenate([S[:, -1], S[:, -1:, 0]], 1), axis=1), axis=-1).sum(1); ang = [np.ptp(np.linalg.norm(rel[f, -1, :, :2], axis=1)) for f in range(last)]
print("CHECK", sys.argv[1], sys.argv[2:], "| hem speed m/s median, 95%:", np.round(np.percentile(sp[:, -1], [50, 95]), 2), "| hem jolts /g median, 95%:", np.round(np.percentile(ac / 9.81, [50, 95]), 1), "waist", np.round(np.percentile(g / 9.81, [50, 95]), 1), "| cloth length / made length:", np.round(np.percentile(L, [50, 95, 100]), 2), "| hem height over waist-drop, frame mean:", np.round([-rel[:, -1, :, 2].mean(), -rel[:, -1, :, 2].min(0).mean()], 2), "| hem radius", round(float(np.linalg.norm(rel[:, -1, :, :2], axis=-1).mean()), 2), "|", round(time.time() - t0), "s")
np.savez(D / f"chk_{sys.argv[1]}.npz", woman_0_skirt_v=sk.astype(np.float32), woman_0_skirt_f=DR.T.grid(a.nr, a.na), woman_0_petticoat_v=pe.astype(np.float32), woman_0_petticoat_f=DR.T.grid(nr2, na2))
