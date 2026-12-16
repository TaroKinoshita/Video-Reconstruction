"""Per-cut cameras in metres with the floor at z = 0, from 4RC + people masks + SAM 3D Body (no WSL, no joint run).

  python scripts/stage_shots.py DIR TAG BODY_DIR_PREFIX OUT.npz

Reads DIR/shots_TAG.json, TAG_shotNN.mp4, TAG_shotNN.masks.npz, rc_TAGNN/4rc.npz; BODY_DIR_PREFIX + "00" ... (may be missing).
  up     the floor: the best plane below the camera whose normal is within 30 degrees of the camera's own up; then
         one up from that floor, the camera's up, upright walls and people standing straight (analysis/gravity.py)
         (no such plane with 10 % of the points: the first camera's up, floor under the first body's ankles, or 1.5 m
         below the camera without a body; info says "floor": null)
  scale  metres per 4RC unit: body depth / 4RC depth on that person's mask, median over frames
Writes the format scripts/stage_prep.py reads. Prints per cut the walls' direction (yaw, mod 90), to place cuts by.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from multishot_prep import CAM_CV_TO_BL, interp_c2w, sampled  # noqa: E402
from vrecon.analysis import gravity  # noqa: E402
from vrecon.analysis.from_4d import labels_at_model_pixels, load_4rc  # noqa: E402
from vrecon.control.core import read_video_rgb  # noqa: E402
from vrecon.video import frame_rate, probe  # noqa: E402


UP_MAX = 10.0  # degrees between the floor found and the people's up before the people win


def floor_plane(p: np.ndarray, up: np.ndarray, eye: np.ndarray, seed: int = 0):
    """(unit normal up, level along it, inlier share) of the plane below the eye with the most points."""
    rng = np.random.default_rng(seed)
    p = p[rng.permutation(len(p))[:40000]]
    q = p[(p - eye) @ up < 0]
    best = (up, None, 0.0)
    if len(q) < 500:
        return best
    tol = 0.01 * np.median(np.linalg.norm(p - eye, axis=1))
    for _ in range(1500):
        a, b, c = q[rng.choice(len(q), 3, replace=False)]
        n = np.cross(b - a, c - a)
        L = np.linalg.norm(n)
        if L < 1e-12:
            continue
        n = n / L * np.sign(n @ up)
        if n @ up < np.cos(np.radians(30)) or (eye - a) @ n <= 0:
            continue
        s = (np.abs((q - a) @ n) < tol).sum() / len(p)
        if s > best[2]:
            best = (n, float(a @ n), float(s))
    n, lev, s = best
    if lev is None:
        return best
    r = q[np.abs(q @ n - lev) < tol]
    n2 = np.linalg.svd(r - r.mean(0), full_matrices=False)[2][-1]
    n2 *= np.sign(n2 @ up)
    return n2, float(np.median(r @ n2)), s


def wall_yaw(p: np.ndarray) -> float:
    """Direction (degrees, mod 90) in which the points' plan view is sharpest."""
    q = p[(p[:, 2] > 0.3)][:, :2]
    if len(q) < 500:
        return float("nan")
    c = np.median(q, 0)
    r = np.percentile(np.abs(q - c), 90)
    best = []
    for a in np.arange(0, 90, 1.0):
        t = np.radians(a)
        h = [np.histogram((q - c) @ v, 200, (-r, r))[0] for v in (np.array([np.cos(t), np.sin(t)]), np.array([-np.sin(t), np.cos(t)]))]
        best.append(sum(float((x.astype(float) ** 2).sum()) for x in h))
    return float(np.argmax(best))


def main() -> int:
    d, tag, bodies, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3], Path(sys.argv[4])
    data, infos = {}, []
    for k in range(len(json.loads((d / f"shots_{tag}.json").read_text("utf-8"))["shots"])):
        rgb = read_video_rgb(d / f"{tag}_shot{k:02d}.mp4")
        n, H, W = rgb.shape[:3]
        fr = sampled(n)
        m = load_4rc(d / f"rc_{tag}{k:02d}" / "4rc.npz", W, H, fr)
        mp = d / f"{tag}_shot{k:02d}.masks.npz"
        z = np.load(mp) if mp.exists() else None
        masks = z["masks"] if z is not None else np.zeros((n, H, W), np.uint8)
        ids = {v: int(i) for i, v in json.loads(str(z["id_map"])).items()} if z is not None else {}
        if masks.shape[1:] != (H, W):
            masks = masks[:, np.arange(H) * masks.shape[1] // H][:, :, np.arange(W) * masks.shape[2] // W]
        lab = labels_at_model_pixels(m, masks)
        ratio, body_up, ankles, stand, straight = [], [], [], [], []
        for f in sorted(Path(f"{bodies}{k:02d}").glob("f*.json")):
            t, who = int(f.name[1:5]), f.stem[6:]
            i = int(np.argmin(np.abs(np.array(fr) - t)))
            sel = lab[i] == ids.get(who, -1)
            if abs(fr[i] - t) > 2 or sel.sum() < 60:
                continue
            w2c = np.linalg.inv(m.c2w[i])
            zc = np.median((m.pts[i][sel] @ w2c[:3, :3].T + w2c[:3, 3])[:, 2])
            zb = np.median(np.array(json.loads(f.read_text("utf-8"))["metadata"]["people"][0]["keypoints_3d"])[:, 2])
            ratio.append(zb / max(zc, 1e-6))
            person = json.loads(f.read_text("utf-8"))["metadata"]["people"][0]
            K3 = np.array(person["keypoints_3d"])
            v = K3[[5, 6]].mean(0) - K3[[13, 14]].mean(0)  # ankles -> shoulders, camera axes (OpenCV)
            if np.linalg.norm(v) > 1e-6:
                body_up.append(m.c2w[i, :3, :3] @ (v / np.linalg.norm(v)))
                nv = K3[69] - K3[[13, 14]].mean(0)  # ankles -> neck
                if gravity.standing(K3, person.get("keypoints_2d"), (W, H)) and np.linalg.norm(nv) > 1e-6:  # a clue to up
                    straight.append(m.c2w[i, :3, :3] @ (nv / np.linalg.norm(nv)))
                ankles.append((m.c2w[i, :3, :3] @ K3[[13, 14]].mean(0), m.c2w[i, :3, 3]))  # metres; camera place in model units
                stand.append((who, m.c2w[i, :3, :3] @ K3[[13, 14]].mean(0), m.c2w[i, :3, 3], m.c2w[i, :3, :3] @ (K3[6] - K3[5])))
        scale = float(np.median(ratio)) if ratio else 1.0
        P, C, PL = [], [], []
        pf = d / f"{tag}_shot{k:02d}.parts.npz"  # names of things on the same sampled frames, when already made
        parts = np.load(pf) if pf.exists() else None
        if parts is not None and len(parts["masks"]) != len(fr):
            parts = None
        kinds = {int(i): v.split(",")[0].strip() for i, v in json.loads(str(parts["id_map"])).items()} if parts is not None else {}
        for i, f in enumerate(fr):
            sel = (lab[i] == 0) & (m.conf[i] >= np.quantile(m.conf[i], 0.4))
            uv = np.rint(m.src_uv[sel]).astype(int)
            P.append(m.pts[i][sel] * scale)
            C.append(rgb[f][np.clip(uv[:, 1], 0, H - 1), np.clip(uv[:, 0], 0, W - 1)] / 255.0)
            if parts is not None:
                pm = parts["masks"][i]
                PL.append(pm[np.clip(uv[:, 1] * pm.shape[0] // H, 0, pm.shape[0] - 1), np.clip(uv[:, 0] * pm.shape[1] // W, 0, pm.shape[1] - 1)])
        P, C = np.concatenate(P), np.concatenate(C)
        PL = np.concatenate(PL) if PL else None
        named = lambda group: np.isin(PL, [j for j, v in kinds.items() if v in group])  # noqa: E731
        c2w = interp_c2w(fr, m.c2w, n)
        c2w[:, :3, 3] *= scale
        up = -c2w[:, :3, 1].mean(0)
        up /= np.linalg.norm(up)
        eye = c2w[0, :3, 3]
        nrm, lev, share = floor_plane(P, up, eye)
        found = lev is not None and share > 0.1 and eye @ nrm - lev > 0.25  # a camera does not lie in the floor
        how, up_people = ("floor" if found else None), None
        if found and len(body_up) >= 3:
            # a floor found in the points can be a wrong plane (plain floors measure warped): when it disagrees with
            # where the standing people point by more than UP_MAX, the people win (R224: 13-25 deg off, F062: under 8)
            bu = np.median(np.array(body_up), 0)
            bu /= np.linalg.norm(bu)
            if np.degrees(np.arccos(np.clip(bu @ nrm, -1, 1))) > UP_MAX:
                found, how = False, None
        if not found and len(body_up) >= 3:
            # no floor near the camera's up (a camera looking down or up, plain floors): standing people show where up
            # is, and their ankles where the floor is. Leaning people are outvoted by the median of all their frames.
            bu = np.median(np.array(body_up), 0)
            bu /= np.linalg.norm(bu)
            if np.degrees(np.arccos(np.clip(bu @ up, -1, 1))) < 60:
                up_people = bu
        if not found:
            up = up_people if up_people is not None else -c2w[0, :3, 1]  # people's up, else the first camera's (it may tilt away later)
            how = "people" if up_people is not None else "camera"
        if up_people is not None and ankles:
            nrm = up_people
            lev = float(np.median([(r + t * scale) @ nrm for r, t in ankles])) - 0.08
        elif not found:
            first = sorted(Path(f"{bodies}{k:02d}").glob("f*.json"))[:1]
            drop = 1.5
            if first:
                K = np.array(json.loads(first[0].read_text("utf-8"))["metadata"]["people"][0]["keypoints_3d"])
                drop = 0.08 + float(max(K[13, 1], K[14, 1]))  # OpenCV camera axes: y down
                drop = drop if drop > 0.25 else 1.5  # the person stands higher than the camera
            nrm, lev = up, float(eye @ up) - drop
        # one up from everything the film shows upright or level (analysis/gravity.py = MAVE's solve_gravity): the
        # cameras' up, people standing straight, the ground and the ceiling planes, upright walls (by their names when
        # stage_make has named the things; else the floor found and all the static points). A floor found stays the
        # floor (z = 0 is what the set and the people stand on; a street may slope): the joint up is then a note
        # ("slope_deg"). Without a floor, the joint up replaces the people's or the camera's alone, at the same point.
        foot = eye - (eye @ nrm - lev) * nrm
        tol = 0.01 * np.median(np.linalg.norm(P - eye, axis=1))
        Q = P[np.abs(P @ nrm - lev) < tol] if found else np.zeros((0, 3))
        cam_up, cam_right = -c2w[:, :3, 1].mean(0), c2w[:, :3, 0].mean(0)
        people_up = gravity.bodies_up(straight, cam_up, cam_right)
        guess = people_up if people_up is not None else gravity._unit(cam_up)
        if PL is not None:
            ground, ceiling, upright = P[named(gravity.GROUND_LABELS)], P[named(gravity.CEILING_LABELS)], P[named(gravity.UPRIGHT_LABELS)]
        else:
            ground, ceiling, upright = Q, np.zeros((0, 3)), P
        u, grav = gravity.solve(cam_up, people_up, gravity.level_up(ground, guess), gravity.level_up(ceiling, guess),
                                gravity.walls(upright, guess))
        grav["named"] = PL is not None
        grav["slope_deg"] = round(float(np.degrees(np.arccos(np.clip(u @ nrm, -1, 1)))), 2)
        if not found and grav["slope_deg"] < 15:  # never turn far from the people's or the camera's up
            nrm, lev, how = u, float(foot @ u), how + "+clues"
        y = c2w[0, :3, 2] - (c2w[0, :3, 2] @ nrm) * nrm  # first camera looks along +y
        y /= np.linalg.norm(y)
        R = np.stack([np.cross(y, nrm), y, nrm])
        org = eye - (eye @ nrm - lev) * nrm
        cam = np.tile(np.eye(4), (n, 1, 1))
        cam[:, :3, :3] = R @ c2w[:, :3, :3] @ CAM_CV_TO_BL
        cam[:, :3, 3] = (c2w[:, :3, 3] - org) @ R.T
        P = (P - org) @ R.T
        vox = np.median(np.linalg.norm(P - cam[0, :3, 3], axis=1)) / 250
        _, first = np.unique(np.floor(P / vox).astype(np.int64), axis=0, return_index=True)
        first = np.random.default_rng(0).permutation(first)[:250000]
        data[f"s{k}_cam"], data[f"s{k}_pts"], data[f"s{k}_col"] = cam, P[first], C[first]
        # where each tracked person stands (floor point) and which way the shoulders point, in the cut's own level
        # metres: the same person on both sides of a cut joins the two cuts (scripts/stage_place_people.py)
        ppl = []
        for w in sorted({x[0] for x in stand}):
            q = [(R @ (r + t * scale - org), R @ sv) for ww, r, t, sv in stand if ww == w]
            xy = np.median([g[:2] for g, _ in q], 0)
            sh = np.angle(np.mean([np.exp(1j * np.arctan2(v[1], v[0])) for _, v in q]), deg=True)
            ppl.append([xy[0], xy[1], sh, len(q)])
        data[f"s{k}_people"] = np.array(ppl).reshape(-1, 4)
        info = {"shot": k, "frames": n, "lens_35mm": 36 * float(np.median(m.K[:, 0, 0])) / W, "scale": scale,
                "scale_spread": float(np.std(ratio) / scale) if ratio else None, "floor": round(share, 3) if found else None, "up_from": how,
                "cam_height": round(float(cam[0, 2, 3]), 2), "gravity": grav, "standing_samples": len(straight), "wall_yaw": wall_yaw(P[first]),
                "travel_m": round(float(np.linalg.norm(np.diff(cam[:, :3, 3], axis=0), axis=1).sum()), 2)}
        infos.append(info)
        print(json.dumps(info), flush=True)
    data["W"], data["H"], data["fps"] = W, H, float(frame_rate(probe(d / f"{tag}.mp4")))
    data["info"] = np.array(json.dumps({"shots": infos}))
    np.savez_compressed(out, **data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
