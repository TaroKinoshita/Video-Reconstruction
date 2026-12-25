"""SAM 3D Body on every frame for both dancers (env vrecon/envs/body), with the big network's blocks kept in main memory and
moved to the graphics card one at a time (about 1 GB instead of 3.6). motion_measure.py [--frames ...] [--kind body|full]
-> runs/dance/motion/fNNNN_LABEL.npz (v: camera space, OpenCV axes; k3, k2: 70 points; joints, params). Resumes."""
import argparse, json, os, sys, time, io, contextlib
from pathlib import Path
import cv2, numpy as np, torch
sys.path.insert(0, str(Path("gpu/body").resolve())); import run_sam3dbody as S
from vrecon.analysis.people_masks import own_track
p = argparse.ArgumentParser(); p.add_argument("--frames", type=int, nargs="*"); p.add_argument("--kind", default="body"); p.add_argument("--batch", type=int, default=6); p.add_argument("--out", default="runs/dance/motion"); p.add_argument("--focal", type=float, default=2269.115478515625); a = p.parse_args()
W0 = S.ROOT / "work/F062"; d = np.load(W0 / "F062_shot00.masks.npz"); M = d["masks"]; ids = json.loads(str(d["id_map"])); L = {n: l for n, l in ids.items() if l in ("obs_1", "obs_2")}; out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
w = S.ROOT / "weights/sam-3d-body-dinov3"
with contextlib.redirect_stdout(io.StringIO()): model, cfg = S.load_sam_3d_body(str(w / "model.ckpt"), device="cpu", mhr_path=str(w / "assets/mhr_model.pt"))
B = model.backbone.encoder.blocks; keep = {}
for b in B:
    for k, q in b.named_parameters(): keep[id(b), k] = q.data.pin_memory(); q.data = torch.empty(0)
if a.kind == "body": spare = {k: getattr(model, k) for k in ("head_pose_hand", "decoder_hand")}; [delattr(model, k) for k in spare]
model.to("cuda")
if a.kind == "body":
    for k, m in spare.items(): setattr(model, k, m)          # not used for the body pass: stays in main memory
def on(m, *_):
    for k, q in m.named_parameters(): q.data = keep[id(m), k].to("cuda", non_blocking=True)
def off(m, *_):
    for q in m.parameters(): q.data = torch.empty(0, device="cuda")
for b in B: b.register_forward_pre_hook(on); b.register_forward_hook(off)
sz = lambda m: sum(q.numel() * q.element_size() for q in list(m.parameters()) + list(m.buffers())) / 1e9
print("MEASURE sizes", {k: round(sz(c), 3) for k, c in model.named_children() if sz(c) > .02}, "on card", round(torch.cuda.memory_allocated() / 1e9, 2), flush=True)
est = S.SAM3DBodyEstimator(model, cfg); H, W = M.shape[1:]; K = torch.tensor([[[a.focal, 0, W / 2], [0, a.focal, H / 2], [0, 0, 1]]], dtype=torch.float32); np.save(out / "faces.npy", est.faces)
own = {l: own_track(M == int(n)) for n, l in L.items()}; cap = cv2.VideoCapture(str(W0 / "F062_shot00.mp4")); F = set(a.frames or range(len(M))); t0 = time.time(); n = 0; todo = []
from sam_3d_body.data.utils.prepare_batch import prepare_batch
from sam_3d_body.utils import recursive_to


@torch.no_grad()
def run(todo):                                   # several crops (of any frames: same camera) in one pass
    bs = [prepare_batch(im, est.transform, bx, mk[None, ..., None].astype(np.uint8), np.ones(1, np.float32)) for _, im, bx, mk in todo]; b = {k: torch.cat([q[k] for q in bs], 1) if torch.is_tensor(bs[0][k]) and bs[0][k].dim() > 1 and k != "cam_int" else bs[0][k] for k in bs[0]}
    b = recursive_to(b, "cuda"); model._initialize_batch(b); b["cam_int"] = K.to(b["img"]); r = recursive_to(recursive_to(model.run_inference(todo[0][1], b, inference_type="body", transform_hand=est.transform_hand, thresh_wrist_angle=est.thresh_wrist_angle)["mhr"], "cpu"), "numpy")
    for j, (o, _, bx, _) in enumerate(todo): c = r["pred_cam_t"][j]; np.savez(o, v=r["pred_vertices"][j] + c, k3=r["pred_keypoints_3d"][j] + c, k2=r["pred_keypoints_2d"][j], joints=r["pred_joint_coords"][j] + c, params=r["mhr_model_params"][j], shape=r["shape"][j], t=c, box=bx)


for i in range(max(F) + 1):
    ok, img = cap.read()
    for l in L.values() if i in F else ():
        o = out / f"f{i:04d}_{l}.npz"; m = own[l][i]
        if o.exists() or m.mean() < .002: continue
        ys, xs = np.nonzero(m); todo.append((o, cv2.cvtColor(img, cv2.COLOR_BGR2RGB), np.array([[xs.min(), ys.min(), xs.max() + 1, ys.max() + 1]], np.float32), m))
    if len(todo) >= a.batch or (i == max(F) and todo):
        run(todo); n += len(todo); todo = []
        if n % 48 < a.batch: print("MEASURE", i, round((time.time() - t0) / n, 2), "s each, peak GB", round(torch.cuda.max_memory_allocated() / 1e9, 2), flush=True)
print("MEASURE done", n, round(time.time() - t0), "s, peak GB", round(torch.cuda.max_memory_allocated() / 1e9, 2))
