"""Body motion for the dance, from a measurement on every frame (motion_measure.py): one fixed body per dancer, joint angles cleaned over time,
the picture kept, feet on the floor and not sliding while they stand. Processor only, env vrecon/envs/body.  motion.py [man_0|woman_0]  -> runs/dance/motion/fit_NAME.npz"""
import os, sys, time
from pathlib import Path
import numpy as np
os.environ["MOMENTUM_ENABLED"] = "0"; import torch
torch.set_num_threads(6); D = Path("runs/dance"); T = torch.tensor; WHO = {"man_0": "obs_1", "woman_0": "obs_2"}; N = 296; FOC = 2269.115478515625
mhr = torch.jit.load(os.environ["LOCALAPPDATA"] + "/vrecon/weights/sam-3d-body-dinov3/assets/mhr_model.pt", map_location="cpu"); ct = mhr.character_torch; lbs = ct.linear_blend_skinning
P0 = np.load(D / "people.npz"); CAM = T(P0["cam"]).float()
FLIP = torch.diag(T([1., -1., -1.]))


def load(l):
    q = [dict(np.load(D / f"motion/f{i:04d}_{l}.npz")) for i in range(N)]; return {k: np.stack([x[k] for x in q]).astype(np.float32) for k in ("v", "k3", "k2", "joints", "params", "shape", "t")}


def quat_mul(a, b): av, aw, bv, bw = a[..., :3], a[..., 3:], b[..., :3], b[..., 3:]; return torch.cat([aw * bv + bw * av + torch.cross(av.expand(torch.broadcast_shapes(av.shape, bv.shape)), bv.expand(torch.broadcast_shapes(av.shape, bv.shape)), dim=-1), aw * bw - (av * bv).sum(-1, keepdim=True)], -1)
def rot(q, v): u = q[..., :3].expand(v.shape); c = 2 * torch.cross(u, v, dim=-1); return v + q[..., 3:] * c + torch.cross(u, c, dim=-1)


class Body:
    """fast joints and a few skin points of one fixed body (metres, camera axes of the measurement, before the shift t)"""
    def __init__(s, shape, scales, ids):
        s.shape, s.scales = shape, scales; rest = ct.blend_shape(shape[None])[0]; vi, ji, w = lbs.vert_indices_flattened.long(), lbs.skin_indices_flattened.long(), lbs.skin_weights_flattened; full, ids = ids, torch.unique(ids); W = torch.zeros(len(ids), 127); look = torch.full((18439,), -1); look[ids] = torch.arange(len(ids)); k = look[vi]; m = k >= 0; W[k[m], ji[m]] = w[m]; W, ids = W[look[full]], full; s.W, s.rest, s.ib = W, rest[ids], lbs.inverse_bind_pose
        s.w, s.j = W.topk(8, dim=1); s.w = s.w / s.w.sum(1, keepdim=True); ib = s.ib[s.j]; s.local = rot(ib[..., 3:7], s.rest[:, None] * ib[..., 7:]) + ib[..., :3]          # point x its 8 joints
    def model(s, pose): return torch.cat([pose, s.scales.expand(len(pose), -1)], 1)
    def __call__(s, pose):
        j = ct.model_parameters_to_joint_parameters(torch.cat([s.model(pose), torch.zeros(len(pose), 45)], 1)); k = ct.joint_parameters_to_skeleton_state(j); q = k[:, s.j]; p = ((rot(q[..., 3:7], s.local[None] * q[..., 7:]) + q[..., :3]) * s.w[None, ..., None]).sum(2)
        return torch.cat([k[..., :3], p], 1) / 100 * T([1., -1., -1.])          # joints then points
    def full(s, pose): return torch.cat([mhr(s.shape.expand(len(q), -1), s.model(q), torch.zeros(len(q), 72))[0] for q in pose.split(24)]) / 100 * T([1., -1., -1.])


def world(x, t, S): R = CAM[:, :3, :3] @ FLIP; return torch.einsum("fij,fvj->fvi", R, S * (x + t[:, None])) + CAM[:, None, :3, 3]
def proj(x, t): y = x + t[:, None]; return y[..., :2] / y[..., 2:].clamp(min=.3) * FOC


def median3(a, k): q = np.pad(a, ((k, k),) + ((0, 0),) * (a.ndim - 1), mode="edge"); return np.median(np.stack([q[i:i + len(a)] for i in range(2 * k + 1)]), 0)


def fit(w):
    M = load(WHO[w]); par = M["params"]; pose0 = np.unwrap(par[:, :136], axis=0); shape = T(np.median(M["shape"], 0)); scales = T(np.median(par[:, 136:], 0)); t0 = time.time()
    # one wrong frame between two that agree is replaced
    med = median3(pose0, 1); far = np.abs(pose0 - med); wrong = far > .6; pose1 = np.where(wrong, med, pose0); print(w, "wrong single angles", int(wrong.sum()), "in", int(wrong.any(1).sum()), "frames", flush=True)
    vb = P0[w + "_body_v"][240]; low = np.where(vb[:, 2] < vb[:, 2].min() + .022)[0]; c = vb[low, 0]; ax = vb[low][:, :2]; m = ax - ax.mean(0); u = np.linalg.svd(m, full_matrices=False)[2][0]; side = m @ u; sole = []
    for sgn in (-1, 1):
        q = low[side * sgn > 0]; x = vb[q][:, :2]; d = np.linalg.svd(x - x.mean(0), full_matrices=False)[2][0]; a = (x - x.mean(0)) @ d; o = np.argsort(a); sole.append(np.concatenate([o[:12:3], o[len(o) // 2:len(o) // 2 + 2], o[-12::3]])); sole[-1] = q[sole[-1]]
    ns = len(sole[0]); body_pts = np.arange(0, 18439, 90); feet = np.where(vb[:, 2] < vb[:, 2].min() + .10)[0]; nf = len(feet[::12]); ids = T(np.concatenate(sole + [feet[::12], body_pts])); B = Body(shape, scales, ids); tgt2 = T(np.concatenate([M["joints"], M["v"][:, ids.numpy()]], 1)); tgt2 = tgt2[..., :2] / tgt2[..., 2:] * FOC
    pose = T(pose1.astype(np.float32)); pose[:, :3] = 0; base = pose.clone(); X = B(pose).detach(); t = T(M["t"]).clone()
    # distance: the shift that puts the fixed body on the measured picture
    def place(X, t):
        for _ in range(8):
            y = X + t[:, None]; z = y[..., 2:]; r = tgt2 - y[..., :2] / z * FOC; f = FOC / z[..., 0]; o = torch.zeros_like(f); J = torch.stack([torch.stack([f, o, -y[..., 0] / z[..., 0] * f], -1), torch.stack([o, f, -y[..., 1] / z[..., 0] * f], -1)], -2); ww = 1 / (1 + (r / 12).pow(2).sum(-1, keepdim=True)).sqrt()[..., None]; t = t + torch.linalg.solve((J.transpose(-1, -2) @ (J * ww)).sum(1), (J.transpose(-1, -2) @ (r[..., None] * ww)).sum(1))[..., 0]
        return t
    t = place(X, t); rel = torch.einsum("fij,fvj->fvi", CAM[:, :3, :3] @ FLIP, X + t[:, None])[..., 2]; S = (.018 - CAM[:, 2, 3]) / rel[:, 127:127 + 2 * ns].min(1).values; q = np.percentile(S.numpy(), [5, 25, 50, 75, 95]); print(w, "size that puts the lowest foot on the floor", np.round(q, 3), "depth", np.round(np.percentile(t[:, 2].numpy(), [0, 50, 100]), 2), flush=True)
    size = float(np.median(S.numpy())) if SIZE.get(w) is None else SIZE[w]; print(w, "size used", round(size, 3), flush=True)
    # weights: a joint angle counts less where the measurement jumps about (blurred limbs)
    trust = T((1 / (1 + (odd(pose1) / .06) ** 2)).astype(np.float32))[:, 3:]; q2 = tgt2.numpy(); dev = np.linalg.norm(odd(q2 - q2[:, :1]), axis=-1); inside = (np.abs(q2[..., 0]) < 630) & (np.abs(q2[..., 1]) < 457); trust2 = T((np.where(inside, 1., .15) / (1 + (dev / 8) ** 2)).astype(np.float32))
    g = lambda x, s: torch.sqrt(1 + (x / s) ** 2) - 1
    dp = torch.zeros(N, 133, requires_grad=True); dt = torch.zeros(N, 3, requires_grad=True); t = T(smooth(t.numpy(), 1.0)); opt = torch.optim.Adam([{"params": [dp], "lr": .01}, {"params": [dt], "lr": .004}]); near = lambda e: base.clone().index_add(1, torch.arange(3, 136), e); hold = None; ONE = torch.ones(N, tgt2.shape[1]); ONE[:, :127] *= .5; ONE = ONE * trust2; ONE[:, 127:127 + 2 * ns + nf] *= .4
    def stance(Y):                               # which end of which foot stands: low and nearly still
        f = Y[:, 127:127 + 2 * ns].reshape(N, 2, ns, 3); e = torch.stack([f[:, :, :4].mean(2), f[:, :, -4:].mean(2)], 2); z = e[..., 2]; e = T(smooth(e.numpy(), 1.)); v = torch.zeros(N, 2, 2); q = (e[1:, ..., :2] - e[:-1, ..., :2]).norm(dim=-1); v[1:] = q; v[:-1] = torch.minimum(torch.where(v[:-1] > 0, v[:-1], q), q); return ((z < .07) & (v < .03)).float()
    for it in range(ITER):
        if it % 100 == 0:
            with torch.no_grad(): st = stance(world(B(near(dp)), t + dt, size)); st = T(np.round(median3(st.numpy(), 2)))
        X = B(near(dp)); y = t + dt; Y = world(X, y, size); r = (proj(X, y) - tgt2).norm(dim=-1); sole_z = Y[:, 127:127 + 2 * ns + nf, 2]; f = Y[:, 127:127 + 2 * ns].reshape(N, 2, ns, 3); ends = torch.stack([f[:, :, :4].mean(2), f[:, :, -4:].mean(2)], 2); both = st[1:] * st[:-1]; acc = Y[2:, :127] - 2 * Y[1:-1, :127] + Y[:-2, :127]; ad = dp[2:] - 2 * dp[1:-1] + dp[:-2]; an = near(dp)[:, 3:]; aa = an[2:] - 2 * an[1:-1] + an[:-2]; ya = y[2:] - 2 * y[1:-1] + y[:-2]
        L = dict(film=(g(r, 8.) * ONE).sum(1).mean() / 100, angle=(g(dp, .08) * trust).sum(1).mean() / 60, ground=g((sole_z.min(1).values - SOLE).clamp(min=0), .03).mean() * GROUND, smooth=g(acc, .02).mean() * 1.6, turn=g(aa, .06).mean() * 1.6, root=g(ya, .006).mean() * 1.0, floor=((SOLE - sole_z).clamp(min=0) / .01).pow(2).mean() * 3, stand=((ends[..., 2] - SOLE - .004) * st / .012).pow(2).mean() * 1.0, slip=((ends[1:, ..., :2] - ends[:-1, ..., :2]).norm(dim=-1) * both / .005).pow(2).mean() * .5)
        l = sum(L.values()); opt.zero_grad(); l.backward(); opt.step()
        if it == ITER * 2 // 3: [q.update(lr=q["lr"] * .3) for q in opt.param_groups]
        if it % 100 == 0 or it == ITER - 1: print(w, it, {k: round(float(v), 3) for k, v in L.items()}, "picture px median/95", np.round(np.percentile(r.detach().numpy(), [50, 95]), 1), round(time.time() - t0), "s", flush=True)
    with torch.no_grad():
        pose = near(dp); V = world(B.full(pose), t + dt, size).numpy(); J = world(B(pose), t + dt, size)
    slip = (ends[1:, ..., :2] - ends[:-1, ..., :2]).norm(dim=-1)[both > 0].detach().numpy() * 1000; print(w, "standing foot moves mm per frame median/95", np.round(np.percentile(slip, [50, 95]), 1), "lowest point m", np.round(np.percentile(V[..., 2].min(1), [0, 50, 100]), 3), flush=True)
    np.savez(D / f"motion/fit_{w}.npz", v=V.astype(np.float32), joints=J[:, :127].numpy(), stand=st.numpy(), pose=pose.numpy(), size=size)


def smooth(a, s): k = np.arange(-int(3 * s + 1), int(3 * s + 1) + 1); q = np.exp(-.5 * (k / s) ** 2); q /= q.sum(); m = len(k) // 2; b = np.pad(a, ((m, m),) + ((0, 0),) * (a.ndim - 1), mode="edge"); return sum(q[i] * b[i:i + len(a)] for i in range(len(k))).astype(np.float32)


def odd(a):                                      # how far a value is from what its neighbours in time say (a fast but steady move is not odd)
    q = np.pad(a, ((3, 3),) + ((0, 0),) * (a.ndim - 1), mode="edge"); n = len(a); c = np.array([-2, 3, 6, 7, 6, 3, -2]) / 21; fit7 = sum(c[i] * q[i:i + n] for i in range(7)); return np.minimum(np.abs(a - fit7), np.abs(a - (q[2:2 + n] + q[4:4 + n]) / 2))


SIZE = {}; SOLE = .016; ITER = 400; GROUND = .25
if __name__ == "__main__":
    for w in (sys.argv[1:] or WHO): fit(w)
