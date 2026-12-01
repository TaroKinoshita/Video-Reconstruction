"""S3: place a cut that shares no background with the others, from the person seen in both (an assumption).

  python scripts/multicut_place.py RUN_DIR GVHMR_PREFIX OUT_RUN_DIR --ref 4 --move 0 --people people.json

Writes OUT_RUN_DIR/4rc.npz + frames.json with the moved cut transformed, and place.json saying what was measured
and what was assumed:
  scale    measured: ratio of the body scale k (multicut_people.py) of the reference and the moved cut.
  up       measured from background: the floor normal of each cut (RANSAC, as multicut_floor.py) is turned onto
           the reference's.
  position ASSUMED: the person's mean pelvis in the moved cut is put on the mean pelvis of the person in the
           reference cut (same person, same spot). The turn around up is kept as 4RC gave it (not measured).
These assumed fields belong to the scene as editable, not as observations.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import numpy as np


def rot_between(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), float(a @ b)
    if np.linalg.norm(v) < 1e-9:
        return np.eye(3)
    V = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + V + V @ V / (1 + c)


def pelvis_world(z, fr, gprefix, cut, k):
    g = np.load(f"{gprefix}{cut:02d}/gvhmr_skeleton.npz", allow_pickle=True)
    P = []
    for i, (c, t) in enumerate(fr):
        if c != cut or t >= len(g["joints_cam"]):
            continue
        m = z[f"pred_{i}_extrinsic"].reshape(4, 4).astype(np.float64)
        P.append(m[:3, :3] @ (k * g["joints_cam"][t][0].astype(np.float64)) + m[:3, 3])
    return np.mean(P, 0)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run", type=Path)
    ap.add_argument("gprefix")
    ap.add_argument("out", type=Path)
    ap.add_argument("--ref", type=int, required=True)
    ap.add_argument("--move", type=int, required=True)
    ap.add_argument("--people", type=Path, required=True, help="people.json from multicut_people.py")
    a = ap.parse_args()
    z = dict(np.load(a.run / "4rc.npz"))
    fr = json.loads((a.run / "frames.json").read_text(encoding="utf-8"))
    ppl = json.loads(a.people.read_text(encoding="utf-8"))["cuts"]
    k_ref = ppl[str(a.ref)]["scale_k"]
    between = json.loads(a.people.read_text(encoding="utf-8"))["between"]
    key = f"{min(a.ref, a.move)}-{max(a.ref, a.move)}"
    ratio = between[key]["k_ratio"]  # k_min / k_max
    k_mv = k_ref * ratio if a.move < a.ref else k_ref / ratio
    s = k_ref / k_mv
    # up from each cut's floor normal (floor.json does not store normals: refit with the same routine)
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    from multicut_floor import ransac_plane
    rng = np.random.default_rng(0)

    def floor_normal(cut):
        idx = [i for i in range(len(fr)) if fr[i][0] == cut]
        P = np.concatenate([z[f"pred_{i}_pts"][0].reshape(-1, 3) for i in idx]).astype(np.float64)
        P = P[rng.choice(len(P), min(len(P), 30000), replace=False)]
        down = np.mean([z[f"pred_{i}_extrinsic"].reshape(4, 4)[:3, 1] for i in idx], 0)
        return ransac_plane(P, down / np.linalg.norm(down), rng)[0]

    R = rot_between(floor_normal(a.move), floor_normal(a.ref))
    p_mv = pelvis_world(z, fr, a.gprefix, a.move, k_mv)
    p_ref = pelvis_world(z, fr, a.gprefix, a.ref, k_ref)
    t = p_ref - s * R @ p_mv
    for i, (c, _) in enumerate(fr):
        if c != a.move:
            continue
        z[f"pred_{i}_pts"] = (z[f"pred_{i}_pts"].astype(np.float64) @ (s * R).T + t).astype(np.float32)
        m = z[f"pred_{i}_extrinsic"].reshape(4, 4).astype(np.float64)
        m2 = np.eye(4)
        m2[:3, :3] = R @ m[:3, :3]
        m2[:3, 3] = s * R @ m[:3, 3] + t
        z[f"pred_{i}_extrinsic"] = m2.astype(np.float32).reshape(z[f"pred_{i}_extrinsic"].shape)
    a.out.mkdir(parents=True, exist_ok=True)
    np.savez(a.out / "4rc.npz", **z)
    shutil.copy(a.run / "frames.json", a.out / "frames.json")
    rep = {"moved_cut": a.move, "reference_cut": a.ref,
           "measured": {"scale": round(s, 4), "up_turn_deg": round(float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)))), 2)},
           "assumed": {"position": "person's mean pelvis = same person's mean pelvis in the reference cut",
                       "turn_around_up": "kept from 4RC (not measured)"},
           "translation": np.round(t, 4).tolist()}
    (a.out / "place.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
