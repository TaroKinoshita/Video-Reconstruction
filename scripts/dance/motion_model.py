import sys, torch, numpy as np, time, os
os.environ["MOMENTUM_ENABLED"] = "0"
m = torch.jit.load(os.environ["LOCALAPPDATA"] + "/vrecon/weights/sam-3d-body-dinov3/assets/mhr_model.pt", map_location="cpu")
def tree(m, d=0):
    for k, c in m.named_children(): print("  " * d + k, [(n, tuple(q.shape)) for n, q in list(c.named_parameters(recurse=False)) + list(c.named_buffers(recurse=False))][:9]); tree(c, d + 1)
tree(m); print(m.code[:3000]); print(m.character_torch._c._method_names() if hasattr(m.character_torch, "_c") else "")
z = np.load("runs/dance/motion_t/body/f0009_obs_1.npz"); p = torch.tensor(z["params"])[None]; s = torch.tensor(z["shape"])[None]; e = torch.zeros(1, 72)
t = time.time(); v, sk = m(s, p, e); print("one", time.time() - t, v.shape, sk.shape); w = (v[0] / 100).detach().numpy() * [1, -1, -1] + z["t"]; print("same as measured, mm", np.abs(w - z["v"]).max() * 1000)
P = p.repeat(37, 1).requires_grad_(); t = time.time(); v, sk = m(s.repeat(37, 1), P, e.repeat(37, 1)); t1 = time.time(); (sk.sum() + v.sum()).backward(); print("37 forward", t1 - t, "backward", time.time() - t1, torch.get_num_threads())
