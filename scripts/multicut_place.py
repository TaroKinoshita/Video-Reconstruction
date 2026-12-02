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


BODY_M = 1.7  # body height used as the search bound, metres (GVHMR is metric; times k gives 4RC units)


def in_front(X, cams, ww, hh):
    """Number of (point, other camera) pairs where the point lies in front of what that camera sees."""
    bad = 0
    for w2c, Kj, dep in cams:
        c = X @ w2c[:3, :3].T + w2c[:3, 3]
        ok = c[:, 2] > 0.05
        u = np.round(Kj[0, 0] * c[ok, 0] / c[ok, 2] + Kj[0, 2]).astype(int)
        v = np.round(Kj[1, 1] * c[ok, 1] / c[ok, 2] + Kj[1, 2]).astype(int)
        ins = (u >= 0) & (u < ww) & (v >= 0) & (v < hh)
        bad += int((c[ok, 2][ins] < 0.9 * dep[v[ins], u[ins]]).sum())
    return bad


FLOOR_OK = 0.3  # share of a cut's static points on the RANSAC floor below which no floor is taken as seen


def facing_world(z, fr, gprefix, cut):
    """Mean body facing (pelvis: left hip -> right hip crossed with spine) in the 4RC world."""
    g = np.load(f"{gprefix}{cut:02d}/gvhmr_skeleton.npz", allow_pickle=True)
    nm = [str(s) for s in g["joint_names"]]
    lh, rh, sp = nm.index("left_hip"), nm.index("right_hip"), nm.index("spine1")
    F = []
    for i, (c, t) in enumerate(fr):
        if c != cut or t >= len(g["joints_cam"]):
            continue
        J = g["joints_cam"][t].astype(np.float64)
        f = np.cross(J[sp] - J[0], J[lh] - J[rh])
        m = z[f"pred_{i}_extrinsic"].reshape(4, 4).astype(np.float64)
        F.append(m[:3, :3] @ (f / np.linalg.norm(f)))
    f = np.mean(F, 0)
    return f / np.linalg.norm(f)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run", type=Path)
    ap.add_argument("gprefix")
    ap.add_argument("out", type=Path)
    ap.add_argument("--ref", type=int, required=True)
    ap.add_argument("--move", type=int, required=True)
    ap.add_argument("--yaw-from-body", action="store_true", help="ASSUMED: same facing of the person in both cuts")
    ap.add_argument("--yaw-search", action="store_true",
                    help="turn = the one that hides this cut from the other cuts' cameras best (after --yaw-from-body)")
    ap.add_argument("--pos-search", action="store_true", help="with --yaw-search: also shift on the floor, "
                    "within one body height of the assumed spot")
    ap.add_argument("--yaw-deg", type=float, help="turn around up given from outside (instead of --yaw-search)")
    ap.add_argument("--masks", help="SHOT_PREFIX of the people masks (for --yaw-search)")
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

    def floor(cut):
        idx = [i for i in range(len(fr)) if fr[i][0] == cut]
        P = np.concatenate([z[f"pred_{i}_pts"][0].reshape(-1, 3) for i in idx]).astype(np.float64)
        P = P[rng.choice(len(P), min(len(P), 30000), replace=False)]
        down = np.mean([z[f"pred_{i}_extrinsic"].reshape(4, 4)[:3, 1] for i in idx], 0)
        pl = ransac_plane(P, down / np.linalg.norm(down), rng)
        return (pl[0], pl[2]) if pl else (None, 0.0)

    # up: a floor normal only when a floor is really seen in both cuts; else the people's up (GVHMR gravity),
    # which is opposite to the floor normal (normal points down, along camera y)
    (n_mv, sh_mv), (n_ref, sh_ref) = floor(a.move), floor(a.ref)
    if min(sh_mv, sh_ref) >= FLOOR_OK:
        R, up_src = rot_between(n_mv, n_ref), "floor"
        up_ref = -n_ref
    else:
        u_mv, u_ref = np.array(ppl[str(a.move)]["up"]), np.array(ppl[str(a.ref)]["up"])
        R, up_src = rot_between(u_mv, u_ref), "people"
        up_ref = u_ref / np.linalg.norm(u_ref)
    p_mv = pelvis_world(z, fr, a.gprefix, a.move, k_mv)
    p_ref = pelvis_world(z, fr, a.gprefix, a.ref, k_ref)
    yaw = 0.0
    if a.yaw_from_body:  # ASSUMED: the person faces the same way in both cuts
        f_mv = R @ facing_world(z, fr, a.gprefix, a.move)
        f_ref = facing_world(z, fr, a.gprefix, a.ref)
        f_mv -= (f_mv @ up_ref) * up_ref
        f_ref -= (f_ref @ up_ref) * up_ref
        yaw = float(np.arctan2(np.cross(f_mv, f_ref) @ up_ref, f_mv @ f_ref))
        K_ = np.array([[0, -up_ref[2], up_ref[1]], [up_ref[2], 0, -up_ref[0]], [-up_ref[1], up_ref[0], 0]])
        R = (np.eye(3) + np.sin(yaw) * K_ + (1 - np.cos(yaw)) * K_ @ K_) @ R
    search = None
    if a.yaw_search:  # turn around up through the reference pelvis; keep the turn that puts the fewest of this cut's
        # points in front of what the other cuts' cameras see (a surface no other camera shows cannot be there)
        mv_idx = [i for i in range(len(fr)) if fr[i][0] == a.move]
        oth = [j for j in range(len(fr)) if fr[j][0] != a.move]
        Pm = []
        for i in mv_idx:
            cf = z[f"pred_{i}_conf"][0]
            keep = cf > np.percentile(cf, 30)
            if a.masks:  # people left out: the person is put on the reference person on purpose
                import cv2
                mk = np.load(f"{a.masks}{a.move:02d}.masks.npz")["masks"]
                pm = cv2.resize((mk[min(fr[i][1], len(mk) - 1)] > 0).astype(np.uint8), cf.shape[::-1],
                                interpolation=cv2.INTER_NEAREST)
                keep &= ~(cv2.dilate(pm, np.ones((9, 9), np.uint8)) > 0)
            Pm.append(z[f"pred_{i}_pts"][0][keep][::4].astype(np.float64))
        Pm = np.concatenate(Pm)
        hh, ww = z["pred_0_pts"].shape[1:3]
        cams = []
        for j in oth:
            m = z[f"pred_{j}_extrinsic"].reshape(4, 4).astype(np.float64)
            w2c = np.linalg.inv(m)
            dep = (z[f"pred_{j}_pts"][0].astype(np.float64) @ w2c[:3, :3].T + w2c[:3, 3])[..., 2]
            cams.append((w2c, z[f"pred_{j}_intrinsic"].astype(np.float64), dep))
        K_ = np.array([[0, -up_ref[2], up_ref[1]], [up_ref[2], 0, -up_ref[0]], [-up_ref[1], up_ref[0], 0]])
        curve = []
        for deg in range(0, 360, 5):
            y = np.radians(deg)
            Ry = np.eye(3) + np.sin(y) * K_ + (1 - np.cos(y)) * K_ @ K_
            Rt = Ry @ R
            curve.append((deg, in_front((Pm - p_mv) @ (s * Rt).T + p_ref, cams, ww, hh)))
        best = min(curve, key=lambda x: x[1])
        y = np.radians(best[0])
        R = (np.eye(3) + np.sin(y) * K_ + (1 - np.cos(y)) * K_ @ K_) @ R
        free = [d for d, b in curve if b <= best[1] + max(10, 0.02 * len(Pm))]
        search = {"best_turn_deg": best[0], "points_in_front_at_best": best[1], "points_tested": int(len(Pm)),
                  "turns_as_good": free, "curve": curve}
        if a.pos_search:  # shift on the floor around the assumed spot, kept within one body height of it (the person
            # must stay by the reference person: without that bound, "seen by nobody" would push the cut far away)
            e1 = np.cross(up_ref, [1.0, 0, 0] if abs(up_ref[0]) < 0.9 else [0, 1.0, 0])
            e1 /= np.linalg.norm(e1)
            e2 = np.cross(up_ref, e1)
            r = BODY_M * k_ref
            Xb = (Pm - p_mv) @ (s * R).T + p_ref
            grid = []
            for a1 in np.linspace(-r, r, 9):
                for a2 in np.linspace(-r, r, 9):
                    if a1 * a1 + a2 * a2 <= r * r + 1e-12:
                        grid.append((in_front(Xb + a1 * e1 + a2 * e2, cams, ww, hh), float(np.hypot(a1, a2)), a1, a2))
            grid.sort(key=lambda g: (g[0], g[1]))
            b = grid[0]
            shift = b[2] * e1 + b[3] * e2
            p_ref = p_ref + shift
            search["position"] = {"bound_radius": round(r, 4), "points_in_front_at_assumed": int(in_front(Xb, cams, ww, hh)),
                                  "points_in_front_at_best": b[0], "shift_share_of_bound": round(b[1] / r, 3),
                                  "on_bound": bool(b[1] > 0.95 * r)}
    if a.yaw_deg is not None:  # chosen from outside (a person or an LLM looking at the pictures): an assumption
        y = np.radians(a.yaw_deg)
        K_ = np.array([[0, -up_ref[2], up_ref[1]], [up_ref[2], 0, -up_ref[0]], [-up_ref[1], up_ref[0], 0]])
        R = (np.eye(3) + np.sin(y) * K_ + (1 - np.cos(y)) * K_ @ K_) @ R
        search = {"given_turn_deg": a.yaw_deg}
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
           "measured": {"scale": round(s, 4), "up_from": up_src,
                        "total_turn_deg": round(float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)))), 2)},
           "assumed": {"position": "person's mean pelvis = same person's mean pelvis in the reference cut",
                       "turn_around_up": (f"person faces the same way in both cuts: {np.degrees(yaw):.1f} deg"
                                          if a.yaw_from_body else f"given: {a.yaw_deg} deg" if a.yaw_deg is not None
                                          else "searched: fewest points in front of the other cameras' surfaces"
                                          if a.yaw_search else "kept from 4RC (not measured)")},
           "translation": np.round(t, 4).tolist(), "yaw_search": search}
    (a.out / "place.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
