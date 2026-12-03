"""The four checks of MAVE section 3.3, against the evidence (evidence.py), as issues with stable ids.

video      primitives in front of observed surfaces (and, added: in front of a visible person, or on sky): phi (eq. 12) = share of the primitive's pixels, over the
           keyframes, where it lies in front of the observed depth by more than tau(d) = 0.1 m + 5 % of d
coverage   static points of the support / vertical / ceiling classes not within reach of any surface of the scene
           (primitives, and the kept system meshes); reported as clusters
human      per person: height outside 1.45-2.05 m, feet floating or sunk, body inside primitives
complete   floating, duplicated or buried primitives, and the camera inside a primitive (the orbit pictures are
           inspected by the agent itself)
"""
from __future__ import annotations

from collections import defaultdict, deque

import numpy as np

from vrecon.agent import prims
from vrecon.agent.evidence import CLASSES

TAU0, TAU1 = 0.1, 0.05
NEAR_WIN = 3  # observed depth taken as the nearest within this window: 4RC smooths thin structures into what is behind
PHI_FLAG, PHI_MIN_PX = 0.15, 20
# a primitive in front of what the film shows on more than this share of its pixels is in the wrong place: it has to
# be moved, shrunk or removed, not explained (exp3: runs justified walls at 67 % and stayed at the no-agent score)
PHI_HARD = 0.5
HEIGHT_OK = (1.45, 2.05)
FOOT_UP, FOOT_DOWN, FOOT_MIN_FRAMES = 0.15, -0.12, 4
INSIDE_JUSTIFIABLE = 0.15  # a body more than this far inside a primitive is a scene error, not a pose


def rays(ev: dict, frame: int, us: np.ndarray, vs: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Rays through pixel centres (us, vs) at the evidence depth resolution; t along them = camera depth."""
    W, H = ev["size"]
    step = int(ev["step"])
    w, h, fs = W // step, H // step, float(ev["f"]) / step
    x = (us + 0.5 - w / 2) / fs
    y = (vs + 0.5 - h / 2) / fs
    d = np.stack([x, y, np.ones_like(x)], 1) @ ev["cam_R"][frame].T
    return ev["cam_T"][frame], d


def project_box(ev: dict, frame: int, p: dict) -> tuple[int, int, int, int] | None:
    W, H = ev["size"]
    step = int(ev["step"])
    w, h, fs = W // step, H // step, float(ev["f"]) / step
    c = (prims.corners(p) - ev["cam_T"][frame]) @ ev["cam_R"][frame]
    if (c[:, 2] <= 0.05).all():
        return None
    if (c[:, 2] <= 0.05).any():  # crosses the camera plane: whole picture
        return 0, 0, w, h
    u, v = fs * c[:, 0] / c[:, 2] + w / 2, fs * c[:, 1] / c[:, 2] + h / 2
    u0, u1 = int(max(np.floor(u.min()), 0)), int(min(np.ceil(u.max()) + 1, w))
    v0, v1 = int(max(np.floor(v.min()), 0)), int(min(np.ceil(v.max()) + 1, h))
    if u0 >= u1 or v0 >= v1:
        return None
    return u0, v0, u1, v1


def near_depth(ev: dict) -> np.ndarray:
    """Observed depth min-filtered over NEAR_WIN pixels (inf kept where nothing was observed nearby)."""
    if "_near" not in ev:
        import cv2
        k = np.ones((NEAR_WIN, NEAR_WIN), np.uint8)
        d = np.where(np.isfinite(ev["depth"]), ev["depth"], 1e6).astype(np.float32)
        m = np.stack([cv2.erode(x, k) for x in d])
        ev["_near"] = np.where(m >= 1e6, np.inf, m)
    return ev["_near"]


def body_depth(ev: dict, people: dict, j: int) -> np.ndarray:
    """Nearest body depth per pixel at keyframe j (vertices splatted at the evidence resolution, 3x3)."""
    import cv2
    W, H = ev["size"]
    step = int(ev["step"])
    w, h, fs = W // step, H // step, float(ev["f"]) / step
    f = int(ev["kf"][j])
    zb = np.full(h * w, np.inf, np.float32)
    for P in people.values():
        hit = np.where(P["t"] == f)[0]
        if not len(hit):
            continue
        c = (P["v"][hit[0]].astype(np.float64) - ev["cam_T"][f]) @ ev["cam_R"][f]
        ok = c[:, 2] > 0.05
        u = (fs * c[ok, 0] / c[ok, 2] + w / 2).astype(int)
        v = (fs * c[ok, 1] / c[ok, 2] + h / 2).astype(int)
        inside = (u >= 0) & (u < w) & (v >= 0) & (v < h)
        np.minimum.at(zb, v[inside] * w + u[inside], c[ok, 2][inside].astype(np.float32))
    zb = zb.reshape(h, w)
    return -cv2.dilate(-np.where(np.isfinite(zb), zb, 1e6).astype(np.float32), np.ones((3, 3), np.uint8))


def people_hidden(ev: dict, scene: dict, people: dict) -> list[dict]:
    """Primitives in front of a person the film shows at that pixel (not in MAVE's checks, which compare with
    static surfaces only; a set piece that hides a visible actor is never right)."""
    if "person_px" not in ev or not people:
        return []
    depths = [body_depth(ev, people, j) for j in range(len(ev["kf"]))]
    issues = []
    for p in scene["primitives"]:
        n_hid, worst = 0, (0, None)
        for j, f in enumerate(ev["kf"]):
            box = project_box(ev, int(f), p)
            if box is None:
                continue
            u0, v0, u1, v1 = box
            vs, us = np.mgrid[v0:v1, u0:u1]
            us, vs = us.ravel(), vs.ravel()
            sel = ev["person_px"][j, vs, us] & (depths[j][vs, us] < 1e5)
            if not sel.any():
                continue
            o, d = rays(ev, int(f), us[sel].astype(float), vs[sel].astype(float))
            t = prims.intersect(p, o, d)
            k = int((t < depths[j][vs[sel], us[sel]] - 0.15).sum())
            n_hid += k
            if k > worst[0]:
                worst = (k, int(f))
        if n_hid >= PHI_MIN_PX:
            issues.append({"id": f"video:hides_person:{p['name']}", "check": "video", "primitive": p["name"],
                           "pixels": n_hid, "worst_frame": worst[1], "justifiable": False,
                           "text": f"{p['name']} stands in front of a person the film shows, on {n_hid} pixels over "
                                   f"the keyframes (worst frame {worst[1]}): move, shrink or remove it."})
    return issues


SKY_FLAG = 0.15  # share (>=) of a primitive's pixels on labelled sky that makes it an error (and >= PHI_MIN_PX px)


def in_sky(ev: dict, scene: dict) -> list[dict]:
    """Primitives drawn where the film shows sky (not in MAVE: the video check compares with observed depth only,
    and sky has none, so a wall in the sky passed). Nothing stands in front of the sky."""
    if "sky_px" not in ev:
        return []
    issues = []
    for p in scene["primitives"]:
        on = tot = 0
        worst = (0.0, None)
        for j, f in enumerate(ev["kf"]):
            box = project_box(ev, int(f), p)
            if box is None:
                continue
            u0, v0, u1, v1 = box
            vs, us = np.mgrid[v0:v1, u0:u1]
            us, vs = us.ravel(), vs.ravel()
            o, d = rays(ev, int(f), us.astype(float), vs.astype(float))
            hit = np.isfinite(prims.intersect(p, o, d))
            n = int(hit.sum())
            if not n:
                continue
            k = int(ev["sky_px"][j, vs[hit], us[hit]].sum())
            on += k
            tot += n
            if n >= PHI_MIN_PX and k / n > worst[0]:
                worst = (k / n, int(f))
        if tot and on >= PHI_MIN_PX and on / tot >= SKY_FLAG:
            issues.append({"id": f"video:in_sky:{p['name']}", "check": "video", "primitive": p["name"],
                           "sky_share": round(on / tot, 3), "worst_frame": worst[1], "justifiable": False,
                           "text": f"{p['name']} covers sky on {on / tot:.0%} of its {tot} pixels over the keyframes "
                                   f"(worst frame {worst[1]}): the film shows open sky there, so shrink, move or "
                                   f"remove it."})
    return issues


def video_consistency(ev: dict, scene: dict) -> list[dict]:
    issues = []
    near = near_depth(ev)
    for p in scene["primitives"]:
        viol = over = viol_raw = 0
        worst = (0, None)
        worst_share = (0.0, None)
        for j, f in enumerate(ev["kf"]):
            box = project_box(ev, int(f), p)
            if box is None:
                continue
            u0, v0, u1, v1 = box
            vs, us = np.mgrid[v0:v1, u0:u1]
            us, vs = us.ravel(), vs.ravel()
            obs = near[j, vs, us]
            ok = np.isfinite(obs)
            if not ok.any():
                continue
            o, d = rays(ev, int(f), us[ok].astype(float), vs[ok].astype(float))
            t = prims.intersect(p, o, d)
            hit = np.isfinite(t)
            n_over = int(hit.sum())
            if not n_over:
                continue
            ob = obs[ok][hit]
            n_viol = int((t[hit] < ob - (TAU0 + TAU1 * ob)).sum())
            raw = ev["depth"][j, vs, us][ok][hit]
            fin = np.isfinite(raw)  # unobserved raw pixels (inf) are left out, without inf - inf
            viol_raw += int((t[hit][fin] < raw[fin] - (TAU0 + TAU1 * raw[fin])).sum())
            if n_over >= PHI_MIN_PX and n_viol / n_over > worst_share[0]:
                worst_share = (n_viol / n_over, int(f))
            viol += n_viol
            over += n_over
            if n_viol > worst[0]:
                worst = (n_viol, int(f))
        one_view = worst_share[0] > 0.5  # a strong violation in one view is not diluted by the others
        if over and ((viol >= PHI_MIN_PX and viol / over > PHI_FLAG) or one_view):
            issues.append({"id": f"video:{p['name']}", "check": "video", "primitive": p["name"],
                           "justifiable": viol / over <= PHI_HARD,
                           "phi": round(viol / over, 3), "phi_raw_depth": round(viol_raw / over, 3),
                           "worst_view_share": round(worst_share[0], 3), "pixels_in_front": viol,
                           "pixels_overlapping": over,
                           "worst_frame": worst[1],
                           "text": f"{p['name']} lies in front of the observed surface on {viol / over:.0%} of its "
                                   f"{over} pixels over the keyframes (worst frame {worst[1]})."})
    return issues


VOX = 0.4


def vox_keys(k: np.ndarray) -> np.ndarray:
    """One int64 per integer voxel coordinate triple."""
    k = k + (1 << 20)
    return (k[:, 0] << 42) | (k[:, 1] << 21) | k[:, 2]


def mesh_voxels(V: np.ndarray) -> np.ndarray:
    return np.unique(vox_keys(np.floor(np.asarray(V, np.float64) / VOX).astype(np.int64)))


def _voxel_index(X: np.ndarray, size: float) -> dict:
    keys = np.floor(X / size).astype(np.int64)
    idx = defaultdict(list)
    for i, k in enumerate(map(tuple, keys)):
        idx[k].append(i)
    return idx


def covered(ev: dict, scene: dict, X: np.ndarray, tol: np.ndarray, mesh_vox: set | None) -> np.ndarray:
    """True where a point X lies within tol of (or inside) a scene surface."""
    cov = np.zeros(len(X), bool)
    fx = scene.get("fixed", {})
    if fx.get("ground", False):
        cov |= np.abs(X[:, 2] - ev["ground"](X[:, 0], X[:, 1])) < tol
    if mesh_vox is not None:  # sorted voxel keys (vox_keys) of the kept system meshes
        k = np.floor(X / VOX).astype(np.int64)
        near = np.zeros(len(X), bool)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    near |= np.isin(vox_keys(k + [dx, dy, dz]), mesh_vox, assume_unique=False)
        cov |= near
    order = np.argsort(X[:, 0])
    xs = X[order, 0]
    for p in scene["primitives"]:
        lo, hi = prims.aabb(p)
        a, b = np.searchsorted(xs, lo[0] - 1.5), np.searchsorted(xs, hi[0] + 1.5)
        if a >= b:
            continue
        cand = order[a:b]
        cand = cand[~cov[cand]]
        Y = X[cand]
        m = ((Y[:, 1] > lo[1] - 1.5) & (Y[:, 1] < hi[1] + 1.5) & (Y[:, 2] > lo[2] - 1.5) & (Y[:, 2] < hi[2] + 1.5))
        cand = cand[m]
        if len(cand):
            cov[cand] |= prims.sdf(p, X[cand]) < tol[cand]
    return cov


def clusters(X: np.ndarray, size: float = 0.6, min_pts: int = 150) -> list[np.ndarray]:
    """Connected groups of points (26-neighbour voxels), largest first."""
    vox = _voxel_index(X, size)
    seen, out = set(), []
    for k in vox:
        if k in seen:
            continue
        comp, q = [], deque([k])
        seen.add(k)
        while q:
            c = q.popleft()
            comp.extend(vox[c])
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        nb = (c[0] + dx, c[1] + dy, c[2] + dz)
                        if nb in vox and nb not in seen:
                            seen.add(nb)
                            q.append(nb)
        if len(comp) >= min_pts:
            out.append(np.array(comp))
    return sorted(out, key=len, reverse=True)


def describe_cluster(ev: dict, X: np.ndarray, cls: str, idx: np.ndarray) -> dict:
    P = X[idx]
    lo, hi = np.percentile(P, 5, 0), np.percentile(P, 95, 0)
    c = np.median(P, 0)
    dist = float(np.median(np.linalg.norm(P - ev["cam_T"][ev["kf"][0]], axis=1)))
    return {"class": cls, "points": int(len(idx)), "center": [round(float(v), 2) for v in c],
            "extent_min": [round(float(v), 2) for v in lo], "extent_max": [round(float(v), 2) for v in hi],
            "distance_from_first_camera": round(dist, 1),
            "keyframes_seen": sorted({int(ev["kf"][k]) for k in ev["Q_kf"][idx]})[:12]}


NEAR_M = 15.0  # uncovered structure this close to the camera path is in the action area
HIDES_IF_BUILT_VIEWS = 2  # or keyframes on which the structure's own points stand in front of a person
HIDES_IF_BUILT_PX = 300  # person pixels (summed over keyframes) the structure's own points stand in front of


def hides_if_built(ev: dict, X: np.ndarray, people: dict | None, depths: list | None,
                   detail: bool = False):
    """Person pixels at which the structure's own observed points X lie in front of the body of a person the film
    shows (seen through each keyframe's camera). A surface through those points hides that person, so the two
    non-justifiable rules (build near structure / never hide a visible person) cannot both hold for those points.
    detail=True returns (pixels, per-point bool "stands in front of a person", keyframes where it happens)."""
    front_pt = np.zeros(len(X), bool)
    if not people or depths is None or "person_px" not in ev or not len(X):
        return (0, front_pt, 0) if detail else 0
    W, H = ev["size"]
    step = int(ev["step"])
    w, h, fs = W // step, H // step, float(ev["f"]) / step
    n = views = 0
    for j, f in enumerate(ev["kf"]):
        c = (X - ev["cam_T"][int(f)]) @ ev["cam_R"][int(f)]
        ok = np.where(c[:, 2] > 0.05)[0]
        u = (fs * c[ok, 0] / c[ok, 2] + w / 2).astype(int)
        v = (fs * c[ok, 1] / c[ok, 2] + h / 2).astype(int)
        z = c[ok, 2]
        ins = (u >= 0) & (u < w) & (v >= 0) & (v < h)
        ok, u, v, z = ok[ins], u[ins], v[ins], z[ins]
        bd = depths[j][v, u]
        front = ev["person_px"][j, v, u] & (bd < 1e5) & (z < bd - 0.15)
        k = len(np.unique(v[front] * w + u[front]))
        n += k
        views += k > 0
        front_pt[ok[front]] = True
    return (n, front_pt, views) if detail else n


TRANSIENT_SHARE = 0.5  # share of a structure's points that other keyframes see through: then it is not a solid


def seen_through(ev: dict, X: np.ndarray) -> float:
    """Share of the points that, on some keyframe, lie clearly in front of the surface that keyframe observes at
    their pixel (the camera sees past them): a solid there would be in front of the film, so they are a passing
    artefact (depth at a moving person, blur), not structure. Any primitive covering them fails the video check."""
    if not len(X):
        return 0.0
    near = near_depth(ev)
    W, H = ev["size"]
    step = int(ev["step"])
    w, h, fs = W // step, H // step, float(ev["f"]) / step
    thru = np.zeros(len(X), bool)
    for j, f in enumerate(ev["kf"]):
        c = (X - ev["cam_T"][int(f)]) @ ev["cam_R"][int(f)]
        ok = np.where(c[:, 2] > 0.05)[0]
        u = (fs * c[ok, 0] / c[ok, 2] + w / 2).astype(int)
        v = (fs * c[ok, 1] / c[ok, 2] + h / 2).astype(int)
        ins = (u >= 0) & (u < w) & (v >= 0) & (v < h)
        ok, u, v, z = ok[ins], u[ins], v[ins], c[ok, 2][ins]
        ob = near[j, v, u]
        fin = np.isfinite(ob)
        thru[ok[fin][z[fin] < ob[fin] - (TAU0 + TAU1 * ob[fin])]] = True
    return float(thru.mean())


def on_a_body(ev: dict, X: np.ndarray, depths: list) -> np.ndarray:
    """Observed points that are a person, not the set: on some keyframe the point falls on (or next to) a person the
    film shows, at that person's body depth. Depth at moving people and motion blur leaks into the static points;
    asking for a structure there asks to build the person, which the hide-a-person check then forbids."""
    import cv2
    hit = np.zeros(len(X), bool)
    if depths is None or "person_px" not in ev or not len(X):
        return hit
    W, H = ev["size"]
    step = int(ev["step"])
    w, h, fs = W // step, H // step, float(ev["f"]) / step
    for j, f in enumerate(ev["kf"]):
        near = cv2.dilate(ev["person_px"][j].astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        c = (X - ev["cam_T"][int(f)]) @ ev["cam_R"][int(f)]
        ok = np.where(c[:, 2] > 0.05)[0]
        u = (fs * c[ok, 0] / c[ok, 2] + w / 2).astype(int)
        v = (fs * c[ok, 1] / c[ok, 2] + h / 2).astype(int)
        ins = (u >= 0) & (u < w) & (v >= 0) & (v < h)
        ok, u, v, z = ok[ins], u[ins], v[ins], c[ok, 2][ins]
        bd = depths[j][v, u]
        hit[ok[near[v, u] & (bd < 1e5) & (np.abs(z - bd) < 0.3 + 0.03 * z)]] = True
    return hit


BODY_VOXEL_M = 0.15


def in_body_space(people: dict, X: np.ndarray) -> np.ndarray:
    """Points inside the voxels (BODY_VOXEL_M) any person's body occupies on any frame."""
    if not people or not len(X):
        return np.zeros(len(X), bool)
    occ = set()
    for P in people.values():
        for V in P["v"]:
            occ.update(map(tuple, np.floor(np.asarray(V, np.float64)[::3] / BODY_VOXEL_M).astype(int).tolist()))
    keys = np.floor(X / BODY_VOXEL_M).astype(int)
    return np.array([tuple(k) in occ for k in keys.tolist()], bool)


def on_sky(ev: dict, X: np.ndarray, kf_idx: np.ndarray) -> np.ndarray:
    """Observed points that fall on (or next to) labelled sky in their own keyframe: depth noise at the sky edge.
    Building there would put a primitive on the sky, which the sky check forbids; so they are not structure."""
    import cv2
    hit = np.zeros(len(X), bool)
    if "sky_px" not in ev or not len(X):
        return hit
    W, H = ev["size"]
    step = int(ev["step"])
    w, h, fs = W // step, H // step, float(ev["f"]) / step
    for j, f in enumerate(ev["kf"]):
        sel = np.where(kf_idx == j)[0]
        if not len(sel) or not ev["sky_px"][j].any():
            continue
        near = cv2.dilate(ev["sky_px"][j].astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        c = (X[sel] - ev["cam_T"][int(f)]) @ ev["cam_R"][int(f)]
        ok = c[:, 2] > 0.05
        u = np.zeros(len(sel), int)
        v = np.zeros(len(sel), int)
        u[ok] = (fs * c[ok, 0] / c[ok, 2] + w / 2).astype(int)
        v[ok] = (fs * c[ok, 1] / c[ok, 2] + h / 2).astype(int)
        ins = ok & (u >= 0) & (u < w) & (v >= 0) & (v < h)
        hit[sel[ins]] = near[v[ins], u[ins]]
    return hit


def fit_box(P: np.ndarray, name: str = "_probe") -> dict:
    """The simplest box through points P: own (PCA) axes, 3-97 % extents, at least 2 cm thick (thicker sticks out in front of a floor seen at a grazing angle)."""
    P = np.asarray(P, np.float64)
    c0 = np.median(P, 0)
    _, _, Vt = np.linalg.svd(P - c0, full_matrices=False)
    R = Vt.T
    if np.linalg.det(R) < 0:
        R[:, 2] *= -1
    L = (P - c0) @ R
    lo, hi = np.percentile(L, 3, 0), np.percentile(L, 97, 0)
    c = c0 + ((lo + hi) / 2) @ R.T
    return {"name": name, "type": "box", "center": c.tolist(), "size": np.maximum(hi - lo, 0.02).tolist(),
            "rotation": prims.euler_from(R)}


def unbuildable(ev: dict, P: np.ndarray, people: dict | None, layer: bool = False) -> str | None:
    """Why the simplest box through a structure's own points would itself fail a hard (non-justifiable) check, or
    None. Then the two rules (build it / never in front of the film, a person or the sky) cannot both hold for that
    structure, and requiring it only deadlocks the run: explaining it is allowed instead."""
    if P is None or len(P) < 20:
        return None
    return box_fails(ev, fit_box(P), people, layer)


def box_fails(ev: dict, box: dict, people: dict | None, layer: bool = False) -> str | None:
    """Which hard check a box fails on its own (video above PHI_HARD, a visible person, sky), or None."""
    sc = {"primitives": [box]}
    for i in video_consistency(ev, sc):
        if not i["justifiable"]:
            return f"in front of the observed surface on {i['phi']:.0%} of its pixels"
    # a floor under a person is never the thing that hides them (sunk feet are the human check's matter)
    if people and not layer and people_hidden(ev, sc, people):
        return "in front of a person the film shows"
    if in_sky(ev, sc):
        return "on sky"
    return None


def coverage(ev: dict, scene: dict, mesh_vox: set | None, people: dict | None = None) -> tuple[list[dict], dict]:
    """Uncovered observed points, grouped as the structures tool groups them (support layers, columns such as
    trunks and posts, wider wall-like groups, masses), so each issue is one thing the agent can build."""
    from vrecon.agent.evidence import extract_structures
    X = ev["Q"].astype(np.float64)
    dist = np.linalg.norm(X - ev["cam_T"][ev["kf"][ev["Q_kf"]]], axis=1)
    tol = 0.2 + 0.02 * dist
    cov = covered(ev, scene, X, tol, mesh_vox)
    summary = {}
    for k, cls in enumerate(CLASSES[:3]):
        sel = ev["Q_cls"] == k
        if sel.any():
            summary[cls] = round(float(cov[sel].mean()), 3)
    un = ~cov & (ev["Q_cls"] <= 2)
    idx = np.where(un)[0]
    sky = on_sky(ev, X[idx], ev["Q_kf"][idx])
    un[idx[sky]] = False
    summary["uncovered_points_on_sky_ignored"] = int(sky.sum())
    depths = None
    if people and "person_px" in ev:
        depths = [body_depth(ev, people, j) for j in range(len(ev["kf"]))]
        idx = np.where(un)[0]
        body = on_a_body(ev, X[idx], depths)
        un[idx[body]] = False
        summary["uncovered_points_on_people_ignored"] = int(body.sum())
        # points inside the space a person's body passes through (any frame): a solid there would hold the person
        idx = np.where(un)[0]
        inside = in_body_space(people, X[idx])
        un[idx[inside]] = False
        summary["uncovered_points_in_body_space_ignored"] = int(inside.sum())
    sub = dict(ev, **{k: ev[k][un] for k in ("Q", "Q_cls", "Q_kf", "Q_n", "Q_sem") if k in ev})
    cams = ev["cam_T"]
    issues = []
    for st in extract_structures(sub, with_points=True):
        P_own = st.pop("_P", None)
        c = st.get("center") or [(a + b) / 2 for a, b in zip(st["extent_min"], st["extent_max"])]
        near = float(np.min(np.linalg.norm(cams[:, :2] - np.asarray(c[:2]), axis=1)))
        kind = st["kind"]
        if kind == "layer" and st["points"] < 300:
            continue
        # must be built: the ground layer near the action, and near structure a segmenter recognised (trunk,
        # wall, ceiling); geometry nobody recognised (foliage, blur, depth noise) may be explained instead
        must = near < NEAR_M and ((kind == "layer" and st["points"] >= 300)
                                  or (st.get("recognised") in ("wall", "ceiling") and st["points"] >= 80)
                                  or (st.get("recognised") == "trunk" and kind == "column" and st["points"] >= 80))
        hidden, views, rest_pts, rest_box = 0, 0, None, None
        if must and people and kind != "layer" and P_own is not None:  # the ground is always built
            if depths is None:
                depths = [body_depth(ev, people, j) for j in range(len(ev["kf"]))]
            hidden, front_pt, views = hides_if_built(ev, P_own.astype(np.float64), people, depths, detail=True)
            # a small structure hides few pixels; standing in front of a person on several keyframes counts too
            if hidden >= HIDES_IF_BUILT_PX or views >= HIDES_IF_BUILT_VIEWS:
                rest = P_own[~front_pt]
                rest_pts = int(len(rest))
                if rest_pts >= 80:  # the part clear of the person is still structure to build
                    rest_box = (np.percentile(rest, 3, 0).round(2).tolist(), np.percentile(rest, 97, 0).round(2).tolist())
                else:
                    must = False  # building any of it would hide a visible person: explaining it is allowed
        thru = 0.0
        if must and P_own is not None:  # layers too: a floor other keyframes see past is not a floor
            thru = seen_through(ev, P_own.astype(np.float64))
            if thru > TRANSIENT_SHARE:
                must = False  # other keyframes see past it: not a solid; explaining it is allowed
        why_not, hint = None, None
        if must and P_own is not None:
            Pb = P_own if rest_box is None else P_own[~front_pt]
            why_not = unbuildable(ev, Pb, people, layer=kind == "layer")
            if why_not:
                must = False
            elif len(Pb) >= 20:  # a shape known to pass the hard checks: the agent may start from it
                b = fit_box(Pb, "")
                if kind != "layer" and callable(ev.get("ground")):
                    # a box through a standing thing's visible points floats when only its top is seen: try the
                    # upright box from the ground to its top, and give that one when it also passes
                    lo, hi = np.percentile(Pb, 3, 0), np.percentile(Pb, 97, 0)
                    g = float(ev["ground"](np.array([(lo[0] + hi[0]) / 2]), np.array([(lo[1] + hi[1]) / 2]))[0])
                    if np.isfinite(g) and lo[2] > g + 0.1 and hi[2] > g:
                        up = {"name": "", "type": "box", "center": [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (g + hi[2]) / 2],
                              "size": [max(hi[0] - lo[0], 0.1), max(hi[1] - lo[1], 0.1), hi[2] - g], "rotation": [0.0, 0.0, 0.0]}
                        if box_fails(ev, up, people) is None:
                            b = up
                hint = {k: [round(float(v), 2) for v in b[k]] for k in ("center", "size", "rotation")}
        iid = f"coverage:{st['class']}:{kind}:({c[0]:.0f},{c[1]:.0f},{c[2]:.0f})"
        info = {k: v for k, v in st.items() if k not in ("height_grid_2_5m",)}
        if kind == "layer":
            info["height_grid_2_5m"] = st["height_grid_2_5m"][:30]
        issues.append({"id": iid, "check": "coverage", **info, "center": [round(float(v), 2) for v in c],
                       "distance_from_camera_path_m": round(near, 1), "justifiable": not must,
                       "person_px_hidden_if_built": hidden, "seen_through_share": round(thru, 3), "keyframes_hiding_a_person": views,
                       "text": (f"See it first: render source at a frame from keyframes_seen with mark_box "
                                f"[extent_min, extent_max]. " if st.get("keyframes_seen") else "")
                               + f"Observed {st['class']} {kind}"
                               + (f" recognised as {st['recognised']}" if st.get("recognised") else "")
                               + f" ({st['points']} points) around "
                               f"{[round(float(v), 1) for v in c]}, extent {st['extent_min']} to {st['extent_max']}, "
                               f"{near:.0f} m from the camera path, is not covered by the scene."
                               + ("" if not must else " It is in the action area: build it (cannot be justified).")
                               + (f" Part of it stands in front of a person the film shows ({hidden} pixels on {views} "
                                  f"keyframes): leave that part out, but build the rest ({rest_pts} points, extent "
                                  f"{rest_box[0]} to {rest_box[1]})." if rest_box is not None
                                  else f" Its own points stand in front of a person the film shows ({hidden} pixels on "
                                  f"{views} keyframes): building it would hide them, so it may be justified instead."
                                  if hidden >= HIDES_IF_BUILT_PX else "")
                               + (f" Other keyframes see past {thru:.0%} of its points: it is not a solid (a passing "
                                  f"artefact), so it may be justified." if thru > TRANSIENT_SHARE else "")
                               + (f" A box through its own points would be {why_not}, so it cannot be built as it "
                                  f"stands: build what fits, or justify it." if why_not else "")
                               + (f" A box through its points that passes the video, person and sky checks on its "
                                  f"own: center {hint['center']}, size {hint['size']}, rotation {hint['rotation']}."
                                  if hint else ""),
                       "unbuildable": why_not, "build_hint": hint})
    return issues, summary


def _segments(flags: np.ndarray, ts: np.ndarray, min_len: int) -> list[tuple[int, int]]:
    out, start = [], None
    for i, f in enumerate(list(flags) + [False]):
        if f and start is None:
            start = i
        if not f and start is not None:
            if i - start >= min_len:
                out.append((int(ts[start]), int(ts[i - 1])))
            start = None
    return out


def support_height(ev: dict, scene: dict, xy: np.ndarray, below: np.ndarray) -> np.ndarray:
    """Highest supporting surface under each xy that is not above below + 0.3 m (ground and primitive tops)."""
    best = np.full(len(xy), -np.inf)
    if scene.get("fixed", {}).get("ground", False):
        best = ev["ground"](xy[:, 0], xy[:, 1]).astype(float)
    for p in scene["primitives"]:
        if p.get("class") in ("foliage",):
            continue
        lo, hi = prims.aabb(p)
        m = (xy[:, 0] > lo[0]) & (xy[:, 0] < hi[0]) & (xy[:, 1] > lo[1]) & (xy[:, 1] < hi[1])
        if not m.any():
            continue
        top = prims.top_at(p, xy[m])
        ok = np.isfinite(top) & (top < below[m] + 0.3)
        b = best[m]
        b[ok] = np.maximum(b[ok], top[ok])
        best[m] = b
    return best


def human(ev: dict, scene: dict, people: dict) -> tuple[list[dict], dict]:
    issues, summary = [], {}
    for label, P in people.items():
        st = scene["people"].get(label, {})
        if st.get("track_removed"):
            continue
        ts, V = P["t"], P["v"]
        H_est = P["height"] * st.get("k", 1.0)
        low_i = np.argsort(V[:, :, 2], axis=1)[:, :30]
        low = np.take_along_axis(V, low_i[:, :, None], 1).mean(1)
        sup = support_height(ev, scene, low[:, :2], low[:, 2])
        gap = low[:, 2] - sup
        summary[label] = {"height_m": round(float(H_est), 2), "k": round(st.get("k", 1.0), 3),
                          "foot_gap_median_m": round(float(np.nanmedian(gap[np.isfinite(gap)])) if np.isfinite(gap).any()
                                                     else float("nan"), 3),
                          "frames": [int(ts[0]), int(ts[-1])], "removed_segments": st.get("removed", [])}
        if not HEIGHT_OK[0] <= H_est <= HEIGHT_OK[1]:
            issues.append({"id": f"human:height:{label}", "check": "human", "person": label,
                           "height_m": round(float(H_est), 2),
                           "text": f"{label} comes out {H_est:.2f} m tall (scale k {st.get('k', 1.0):.3f}); "
                                   f"adults are usually {HEIGHT_OK[0]}-{HEIGHT_OK[1]} m."})
        for a, b in _segments(~np.isfinite(gap), ts, FOOT_MIN_FRAMES):
            issues.append({"id": f"human:unsupported:{label}:{a}-{b}", "check": "human", "person": label,
                           "frames": [a, b], "text": f"Nothing under {label}'s feet on frames {a}-{b} "
                                                     f"(no ground or other support there)."})
        for kind, flags in (("floating", gap > FOOT_UP), ("sunk", gap < FOOT_DOWN)):
            for a, b in _segments(flags & np.isfinite(gap), ts, FOOT_MIN_FRAMES):
                sel = (ts >= a) & (ts <= b)
                g = float(np.median(gap[sel]))
                issues.append({"id": f"human:{kind}:{label}:{a}-{b}", "check": "human", "person": label,
                               "frames": [a, b], "median_gap_m": round(g, 3),
                               "text": f"{label}'s feet are {abs(g):.2f} m {'above' if g > 0 else 'below'} the "
                                       f"supporting surface on frames {a}-{b}."})
        # body inside primitives, every 3rd frame
        inside = defaultdict(list)
        for j in range(0, len(ts), 3):
            X = V[j]
            lo, hi = X.min(0), X.max(0)
            for p in scene["primitives"]:
                if p.get("class") == "foliage":
                    continue
                plo, phi = prims.aabb(p)
                if (plo > hi).any() or (phi < lo).any():
                    continue
                share = float((prims.sdf(p, X) < -0.05).mean())
                if share > 0.02:
                    inside[p["name"]].append((int(ts[j]), share))
        for name, hits in inside.items():
            fr = [h[0] for h in hits]
            share = max(h[1] for h in hits)
            issues.append({"id": f"human:inside:{label}:{name}", "check": "human", "person": label, "primitive": name,
                           "justifiable": share <= INSIDE_JUSTIFIABLE,
                           "frames": [min(fr), max(fr)], "max_share": round(max(h[1] for h in hits), 3),
                           "text": f"{label}'s body is inside {name} on {len(fr)} sampled frames between {min(fr)} "
                                   f"and {max(fr)} (up to {max(h[1] for h in hits):.0%} of the body)."})
    return issues, summary


def completeness(ev: dict, scene: dict) -> list[dict]:
    issues = []
    P = scene["primitives"]
    boxes = [prims.aabb(p) for p in P]
    cams = ev["cam_T"][:: max(1, len(ev["cam_T"]) // 60)]
    ground_kept = scene.get("fixed", {}).get("ground", False)
    for i, p in enumerate(P):
        lo, hi = boxes[i]
        if (prims.sdf(p, cams) < 0).any():
            issues.append({"id": f"complete:camera_inside:{p['name']}", "check": "complete", "primitive": p["name"],
                           "text": f"The camera passes inside {p['name']}; it would block the whole picture."})
        c = np.asarray(p["center"], float)
        g = float(ev["ground"](c[:1], c[1:2])[0]) if ground_kept else None
        if g is not None and hi[2] < g - 0.05:
            issues.append({"id": f"complete:buried:{p['name']}", "check": "complete", "primitive": p["name"],
                           "text": f"{p['name']} is entirely below the ground."})
            continue
        if g is not None and lo[2] > g + 0.3:
            touching = any(j != i and (boxes[j][0] <= hi + 0.05).all() and (boxes[j][1] >= lo - 0.05).all()
                           for j in range(len(P)))
            if not touching:
                issues.append({"id": f"complete:floating:{p['name']}", "check": "complete", "primitive": p["name"],
                               "gap_m": round(lo[2] - g, 2),
                               "text": f"{p['name']} floats {lo[2] - g:.2f} m above the ground and touches nothing."})
    by_cls = defaultdict(list)
    for i, p in enumerate(P):
        by_cls[(p.get("class"), p["type"])].append(i)
    for idx in by_cls.values():
        for a_i, i in enumerate(idx):
            for j in idx[a_i + 1:]:
                lo = np.maximum(boxes[i][0], boxes[j][0])
                hi = np.minimum(boxes[i][1], boxes[j][1])
                inter = np.prod(np.maximum(hi - lo, 0))
                if inter <= 0:
                    continue
                vi, vj = np.prod(boxes[i][1] - boxes[i][0]), np.prod(boxes[j][1] - boxes[j][0])
                if inter / min(vi, vj) > 0.6:
                    a, b = P[i]["name"], P[j]["name"]
                    issues.append({"id": f"complete:duplicate:{a}/{b}", "check": "complete", "primitives": [a, b],
                                   "text": f"{a} and {b} overlap by {inter / min(vi, vj):.0%} of the smaller one: "
                                           f"likely the same thing twice."})
    return issues


def verify(ev: dict, scene: dict, people: dict, mesh_vox: set | None) -> dict:
    iv = video_consistency(ev, scene) + people_hidden(ev, scene, people) + in_sky(ev, scene)
    ic, cov = coverage(ev, scene, mesh_vox, people)
    ih, hum = human(ev, scene, people)
    ik = completeness(ev, scene)
    issues = iv + ic + ih + ik
    just = scene.get("justified", {})
    for i in issues:
        if i["check"] == "complete":
            i["justifiable"] = False
        i.setdefault("justifiable", True)
        i["justified"] = just.get(i["id"]) if i["justifiable"] else None
    return {"issues": issues, "coverage_share": cov, "people": hum,
            "counts": {c: sum(1 for i in issues if i["check"] == c) for c in ("video", "coverage", "human", "complete")},
            "open": sum(1 for i in issues if not i["justified"])}
