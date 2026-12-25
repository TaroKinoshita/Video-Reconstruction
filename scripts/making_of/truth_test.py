"""Making-of: our boxes over the ground truth, before and after the repair. Masks (every 6th frame) into runs/making_of/test/truth_<clip>.npz."""
import sys, json, numpy as np, cv2; from pathlib import Path
from vrecon.optimize import render_silhouettes; import vrecon.schema as S
P = getattr(S, "Project"); O = Path("runs/making_of/test")
def ious(a, b): return np.mean([(a[k] & b[k]).sum()/max(1, (a[k] | b[k]).sum()) for k in range(len(a))])
for c in sys.argv[1:]:
    d = Path("evaluation/synthetic_v2")/c; gi = np.load(d/"gt_passes/index.npz")["index"]; mp = {int(k): v for k, v in json.loads((d/"gt_passes/id_map.json").read_text()).items()}; ob = [k for k, v in mp.items() if not any(w in v for w in ("floor", "wall"))]; F = list(range(0, len(gi), 6)); gt = np.isin(gi[F], ob); sn = sorted((Path("runs/rq1/S1")/c/"snapshots").glob("rev_*.json")); R = []
    for p in (sn[0], sn[-1]):
        pr = P.model_validate_json(p.read_text(encoding="utf-8")); ids = [o.id for o in pr.reconstruction.objects if not any(w in o.id for w in ("floor", "wall"))]; im = np.asarray(render_silhouettes(pr, "shot_001", F, ids, (gt.shape[2], gt.shape[1]))); im = im if im.ndim == 3 else im[0]; R.append(im > 0)
    print(c, len(sn), "union IoU", [round(float(ious(r, gt)), 3) for r in R], gt.shape, R[0].shape)
    np.savez_compressed(O/f"truth_{c}.npz", frames=F, gt=gt, start=R[0], end=R[1])
