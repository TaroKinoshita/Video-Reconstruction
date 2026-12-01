"""S3 check: does one 4RC run over frames of several cuts put the cuts' backgrounds in one consistent space?

  python scripts/multicut_check.py RUN_DIR SHOT_PREFIX OUT_DIR [EXCLUDE.masks.npz]

RUN_DIR holds 4rc.npz (pred_i_pts world points, pred_i_extrinsic camera-to-world, pred_i_intrinsic at the 4RC
size) and frames.json ([[cut, frame_in_cut], ...]). SHOT_PREFIX + "%02d.masks.npz" are the people masks per cut
(frame = frame in the cut). For each pair of cuts, the static points of cut A (people masked, wide margin, confident)
are projected into the frames of cut B; where B sees a surface at that pixel we compare depths:
  agree   |z_A - z_B| < 10 % of z_B
  through z_A < z_B by more than 10 % (A's point would hide what B sees: wrong place)
  behind  z_A > z_B (occluded in B; says nothing)
EXCLUDE (optional): masks over the run's own frames (frame i = 4RC frame i, e.g. SAM on the frames as a video);
every non-zero label except obs_* (people, already masked) is left out of the static points too (smoke, fog).
Writes pairs.json and, per cut, a sheet: film | depth of this cut | other cuts' points seen from this camera.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np


def main() -> int:
    run, prefix, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    z = np.load(run / "4rc.npz")
    fr = json.loads((run / "frames.json").read_text(encoding="utf-8"))
    n = len(fr)
    pts = [z[f"pred_{i}_pts"][0].astype(np.float64) for i in range(n)]
    conf = [z[f"pred_{i}_conf"][0] for i in range(n)]
    c2w = [z[f"pred_{i}_extrinsic"].reshape(4, 4).astype(np.float64) for i in range(n)]
    K = [z[f"pred_{i}_intrinsic"].astype(np.float64) for i in range(n)]
    imgs = [(np.transpose(z[f"view_{i}_img"][0], (1, 2, 0)) * 0.5 + 0.5).clip(0, 1) for i in range(n)]
    h, w = pts[0].shape[:2]
    masks = {}
    for c in sorted({a for a, _ in fr}):
        masks[c] = np.load(f"{prefix}{c:02d}.masks.npz")["masks"]
    excl = None
    if len(sys.argv) > 4:
        e = np.load(sys.argv[4])
        ids = json.loads(str(e["id_map"]))
        bad = [int(k) for k, v in ids.items() if not str(v).startswith("obs_")]
        excl = np.isin(e["masks"], bad)
    static = []
    for i, (c, t) in enumerate(fr):
        m = cv2.resize((masks[c][min(t, len(masks[c]) - 1)] > 0).astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
        m = cv2.dilate(m, np.ones((9, 9), np.uint8)) > 0
        if excl is not None:
            m |= cv2.dilate(cv2.resize(excl[i].astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST),
                            np.ones((5, 5), np.uint8)) > 0
        static.append(~m & (conf[i] > np.percentile(conf[i], 30)))
    depth = []
    for i in range(n):
        w2c = np.linalg.inv(c2w[i])
        depth.append((pts[i] @ w2c[:3, :3].T + w2c[:3, 3])[..., 2])

    def project(P, j):
        w2c = np.linalg.inv(c2w[j])
        c = P @ w2c[:3, :3].T + w2c[:3, 3]
        ok = c[:, 2] > 0.05
        u = np.full(len(P), -1)
        v = np.full(len(P), -1)
        u[ok] = np.round(K[j][0, 0] * c[ok, 0] / c[ok, 2] + K[j][0, 2]).astype(int)
        v[ok] = np.round(K[j][1, 1] * c[ok, 1] / c[ok, 2] + K[j][1, 2]).astype(int)
        ins = ok & (u >= 0) & (u < w) & (v >= 0) & (v < h)
        return ins, u, v, c[:, 2]

    cuts = sorted(masks)
    res = {}
    for a in cuts:
        PA = np.concatenate([pts[i][static[i]][::4] for i in range(n) if fr[i][0] == a])
        for b in cuts:
            if a == b:
                continue
            agree = through = behind = seen = 0
            for j in [j for j in range(n) if fr[j][0] == b]:
                ins, u, v, zz = project(PA, j)
                ok = ins.copy()
                ok[ins] &= static[j][v[ins], u[ins]]
                zb = depth[j][v[ok], u[ok]]
                za = zz[ok]
                seen += int(ok.sum())
                agree += int((np.abs(za - zb) < 0.1 * zb).sum())
                through += int((za < 0.9 * zb).sum())
                behind += int((za > 1.1 * zb).sum())
            res[f"{a}->{b}"] = {"points_A": int(len(PA)), "in_view_of_B": seen,
                                "agree": round(agree / max(seen, 1), 3), "through": round(through / max(seen, 1), 3),
                                "behind": round(behind / max(seen, 1), 3)}
    (out / "pairs.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    # sheets: for the middle frame of each cut, the film, its own depth, and the other cuts' static points drawn
    # from this camera (nearest first), coloured by their own film colour
    for b in cuts:
        idx = [j for j in range(n) if fr[j][0] == b]
        j = idx[len(idx) // 2]
        canvas = np.zeros((h, w, 3))
        zbuf = np.full((h, w), np.inf)
        for i in range(n):
            if fr[i][0] == b:
                continue
            P = pts[i][static[i]]
            col = imgs[i][static[i]]
            ins, u, v, zz = project(P, j)
            for uu, vv, z_, cc in zip(u[ins], v[ins], zz[ins], col[ins]):
                if z_ < zbuf[vv, uu]:
                    zbuf[vv, uu] = z_
                    canvas[vv, uu] = cc
        d = depth[j].copy()
        d = (d - np.percentile(d, 2)) / (np.percentile(d, 98) - np.percentile(d, 2) + 1e-9)
        dimg = cv2.applyColorMap((255 * (1 - d.clip(0, 1))).astype(np.uint8), cv2.COLORMAP_VIRIDIS)[..., ::-1] / 255
        film = imgs[j] * np.where(static[j][..., None], 1.0, 0.35)
        sheet = np.concatenate([film, dimg, canvas], 1)
        sheet = cv2.resize((sheet * 255).astype(np.uint8), None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
        cv2.putText(sheet, f"cut {b} frame {fr[j][1]}: film (people dimmed) | own depth | other cuts' points from this camera",
                    (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 0), 1)
        ok, buf = cv2.imencode(".jpg", sheet[..., ::-1])
        buf.tofile(str(out / f"cut{b}.jpg"))
    # top view of all cuts' static points, coloured by cut, with camera centres
    allP, allC = [], []
    pal = [(230, 60, 60), (60, 200, 60), (60, 120, 240), (240, 200, 40), (200, 60, 200), (40, 200, 200), (240, 120, 40), (150, 150, 150)]
    for i in range(n):
        P = pts[i][static[i]][::3]
        allP.append(P)
        allC.append(np.tile(pal[cuts.index(fr[i][0]) % len(pal)], (len(P), 1)))
    P = np.concatenate(allP)
    C = np.concatenate(allC)
    cams = np.array([m[:3, 3] for m in c2w])
    # up axis: OpenCV y down -> view from above along -y; plot x (right) and z (forward)
    lo = np.percentile(np.concatenate([P, cams])[:, [0, 2]], 1, 0)
    hi = np.percentile(np.concatenate([P, cams])[:, [0, 2]], 99, 0)
    S = 800
    sc = (S - 40) / max(hi - lo)
    top = np.zeros((S, S, 3), np.uint8)
    q = ((P[:, [0, 2]] - lo) * sc + 20).astype(int)
    ok = (q >= 0).all(1) & (q < S).all(1)
    top[S - 1 - q[ok, 1], q[ok, 0]] = C[ok]
    for i, cm in enumerate(cams):
        qq = ((cm[[0, 2]] - lo) * sc + 20).astype(int)
        cv2.circle(top, (int(qq[0]), int(S - 1 - qq[1])), 5, (255, 255, 255), -1)
        cv2.putText(top, str(fr[i][0]), (int(qq[0]) + 6, int(S - 1 - qq[1])), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
    ok, buf = cv2.imencode(".jpg", top[..., ::-1])
    buf.tofile(str(out / "top.jpg"))
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
