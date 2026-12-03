"""Measured stage for a set built freely by an LLM: every placed cut's cameras, bodies and film points in ONE world.

  python scripts/stage_prep.py SHOTS.npz PLACE.json BODY_DIR_PREFIX VIDEO_PREFIX OUT.npz

SHOTS.npz   per-cut cameras (Blender axes, metres, floor at z = 0): s{c}_cam [N,4,4], s{c}_pts, s{c}_col, info.shots
PLACE.json  {"cuts": {"0": {"yaw_deg": .., "xy": [..], "why": ".."}}, "labels": {...}}: where each cut's own world sits in the
            common one (turn about z, then shift). Measured or assumed, "why" says which.
BODY_DIR_PREFIX + "00" ...: gpu/body/run_sam3dbody.py output (OpenGL camera axes).
Bodies are scaled about the camera so that the lowest point rests on the floor (the picture does not change), with
the scale smoothed over time; frames whose feet are outside the picture take their neighbours' scale.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vrecon.analysis import garment  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BLENDER = os.environ.get("VRECON_BLENDER", r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe")


def read_ply(p: Path):
    b = p.read_bytes()
    i = b.index(b"end_header\n") + 11
    head = b[:i].decode()
    nv, nf = (int(re.search(rf"element {k} (\d+)", head)[1]) for k in ("vertex", "face"))
    v = np.frombuffer(b, np.dtype([("p", "<f4", 3), ("c", "u1", 4)]), nv, i)["p"]
    f = np.frombuffer(b, np.dtype([("n", "u1"), ("i", "<i4", 3)]), nf, i + nv * 16)["i"]
    return v.astype(np.float64), f


def place(p: dict) -> np.ndarray:
    a = np.radians(p.get("yaw_deg", 0.0))
    M = np.eye(4)
    M[:2, :2] = [[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]
    M[:2, 3] = p.get("xy", [0, 0])
    M[2, 3] = p.get("z", 0.0)
    return M


def cloth(V, F, G, GF, ts, pin) -> np.ndarray:
    """Cloth simulation in Blender (cached by its inputs)."""
    h = hashlib.sha256(b"".join(np.ascontiguousarray(x).tobytes() for x in (V.astype(np.float32), G, GF, ts))
                       + (ROOT / "src/vrecon/scene/cloth_sim.py").read_bytes()).hexdigest()[:16]
    cache = Path(tempfile.gettempdir()) / f"vrecon_cloth_{h}.npz"
    if not cache.exists():
        src = cache.with_suffix(".in.npz")
        np.savez(src, body_v=V.astype(np.float32), body_f=F, cloth_v=G, cloth_f=GF, t=ts, pin=pin)
        r = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", str(ROOT / "src/vrecon/scene/cloth_sim.py"), "--",
                            str(src), str(cache)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        src.unlink()
        if not cache.exists():
            raise RuntimeError((r.stdout + r.stderr)[-1500:])
    return np.load(cache)["v"]


def main() -> int:
    shots, pl, bodies, out = np.load(sys.argv[1], allow_pickle=True), json.loads(Path(sys.argv[2]).read_text("utf-8")), \
        sys.argv[3], Path(sys.argv[5])
    info = json.loads(str(shots["info"]))["shots"]
    hold = {}
    data, meta = {}, {"cuts": {}, "people": pl["people"]}
    for key, p in pl["cuts"].items():
        c = int(key)
        P = place(p)
        C = P @ shots[f"s{c}_cam"]
        data[f"cam_{c}"] = C
        data[f"pts_{c}"] = (shots[f"s{c}_pts"] @ P[:3, :3].T + P[:3, 3]).astype(np.float32)
        data[f"col_{c}"] = shots[f"s{c}_col"]
        meta["cuts"][key] = {"frames": len(C), "lens_35mm": info[c]["lens_35mm"], "why": p.get("why", ""),
                             "person": p.get("person", f"person_{c}")}
        ts, Vs, ks, Ks = [], [], [], []
        for f in sorted(Path(f"{bodies}{c:02d}").glob("f*_0.ply")):
            t = int(f.name[1:5])
            v, F = read_ply(f)
            R, T = C[t, :3, :3], C[t, :3, 3]
            d = v @ R.T
            kp = json.loads((f.parent / (f.name[:-6] + ".json")).read_text("utf-8"))["metadata"]["people"][0]
            Ks.append(np.array(kp["keypoints_3d"]) * [1, -1, -1] @ R.T)
            low = np.percentile(d[:, 2], 0.5)
            lens = info[c]["lens_35mm"] / 36
            q = v[v[:, 1] < np.percentile(v[:, 1], 3)]  # lowest in the picture: are the feet inside the frame?
            inside = (np.abs(lens * q[:, 1] / q[:, 2]) < 0.5 * 534 / 1280).mean() > 0.5
            k = -T[2] / low if low < -0.05 and inside else np.nan
            ts.append(t)
            Vs.append((d, T))
            ks.append(k if 0.5 < k < 2.0 else np.nan)
        if not ts:
            continue
        k = np.array(ks)
        ok = np.isfinite(k)
        if ok.any():
            med = np.median(k[ok])
            k = np.interp(ts, np.array(ts)[ok], np.clip(k[ok], 0.8 * med, 1.25 * med))
            k = np.array([np.median(k[max(0, i - 3):i + 4]) for i in range(len(k))])
        else:
            k = np.ones(len(ts))
        data[f"body_{c}_t"] = np.array(ts)
        data[f"body_{c}_v"] = np.stack([T + s * d for s, (d, T) in zip(k, Vs)]).astype(np.float32)
        data[f"body_{c}_f"] = F
        w = pl["people"][meta["cuts"][key]["person"]]
        V, K = data[f"body_{c}_v"].astype(np.float64), np.stack([T + s * q for s, q, (_, T) in zip(k, Ks, Vs)])
        if p.get("planted"):  # the feet stay where they are: the rest is camera drift (slow) and depth noise (fast)
            cam = C[ts, :3, 3].copy()
            feet = (K[:, 13] + K[:, 14]) / 2
            anchor = np.median(feet[:max(3, len(feet) // 8)], 0)
            off = np.zeros_like(feet)
            off[:, :2] = anchor[:2] - feet[:, :2]
            g = np.exp(-0.5 * (np.arange(-12, 13) / 4.0) ** 2)
            pad = np.pad(off, ((12, 12), (0, 0)), mode="edge")
            off = np.stack([np.convolve(pad[:, i], g / g.sum(), "valid") for i in range(3)], 1)
            full = np.stack([np.interp(np.arange(len(C)), ts, off[:, i]) for i in range(3)], 1)
            C[:, :3, 3] += full
            cam, V, K = cam + off, V + off[:, None], K + off[:, None]
            d_ = (K[:, 13] + K[:, 14]) / 2 - cam
            s_ = ((anchor - cam)[:, :2] * d_[:, :2]).sum(1) / (d_[:, :2] ** 2).sum(1)
            s_ = np.clip(s_, 0.75, 1.3)[:, None, None]
            V, K = cam[:, None] + s_ * (V - cam[:, None]), cam[:, None] + s_ * (K - cam[:, None])
            lift = np.percentile(V[:, :, 2], 0.3, axis=1)  # and they stay on the floor
            V[:, :, 2] -= lift[:, None]
            K[:, :, 2] -= lift[:, None]
            data[f"body_{c}_v"], data[f"cam_{c}"] = V.astype(np.float32), C
            meta["cuts"][key]["planted_shift_m"] = round(float(np.abs(full).max()), 2)
        if len(V) > 2:  # light smoothing over the samples (one-frame estimates shake)
            V[1:-1], K[1:-1] = (0.2 * x[:-2] + 0.6 * x[1:-1] + 0.2 * x[2:] for x in (V.copy(), K.copy()))
            data[f"body_{c}_v"] = V.astype(np.float32)
        data[f"kp_{c}"] = K.astype(np.float32)
        hold[c] = (V, K, F, w, np.array(ts))
    best = max(((c, garment.label_pose(h[1])) for c, h in hold.items()),
               key=lambda q: min(np.linalg.norm(hold[q[0]][1][q[1]][i] - hold[q[0]][1][q[1]][j]) for i in (41, 62)
                                 for j in (0, 9, 10, 69, 11, 12)))
    lab = garment.part_labels(hold[best[0]][0][best[1]], hold[best[0]][1][best[1]])  # same topology in every cut
    for c, (V, K, F, w, ts) in hold.items():
        data[f"body_{c}_col"] = garment.colours(V[0], K[0], lab, w)
        if w.get("shirt"):
            data[f"suit_{c}"] = garment.suit_coords(V[0], K[0], lab)
        if not w.get("coat"):
            continue
        data[f"jacket_{c}_v"], data[f"jacket_{c}_f"] = garment.jacket(V, F, lab)
        G, GF = garment.skirt(V, K, w["coat"])
        data[f"skirt_{c}_v"], data[f"skirt_{c}_f"] = cloth(V, F, G, GF, ts, 56), GF
    for key, e in pl.get("closeups", {}).items():  # a close-up of a pose another cut shows: camera in front of the hand
        c, src = int(key), e["from"]
        V, K = hold[src][0][e.get("sample", -1)], hold[src][1][e.get("sample", -1)]
        hand, face = K[garment.KP[e["hand"]]], K[0]
        out_ = garment.unit(hand - face)
        eye = hand + e["dist"] * out_ + np.array([0, 0, e.get("raise", 0.0)])
        z = -garment.unit(hand + 0.15 * (face - hand) - eye)
        x = garment.unit(np.cross([0, 0, 1.0], z))
        M = np.eye(4)
        M[:3, :3], M[:3, 3] = np.stack([x, np.cross(z, x), z], 1), eye
        data[f"cam_{c}"] = np.repeat(M[None], e["frames"], 0)
        data[f"body_{c}_t"], data[f"body_{c}_v"], data[f"body_{c}_f"] = np.array([0]), V[None].astype(np.float32), hold[src][2]
        if f"suit_{src}" in data:
            data[f"suit_{c}"] = data[f"suit_{src}"]
        data[f"body_{c}_col"], data[f"kp_{c}"] = data[f"body_{src}_col"], K[None].astype(np.float32)
        meta["cuts"][key] = {"frames": e["frames"], "lens_35mm": e["lens_35mm"], "why": e["why"], "person": e["person"]}
    for e in pl.get("extras", []):  # a person another cut shows, standing in this cut on one pose, feet on the floor
        V, K, F, w, ts = hold[e["from"]]
        v = V[e.get("sample", -1)]
        v = v - [0, 0, v[:, 2].min()]
        n = f"extra{e['cut']}_{e['from']}"
        data[n + "_v"], data[n + "_f"], data[n + "_col"] = v[None].astype(np.float32), F, data[f"body_{e['from']}_col"]
        if f"suit_{e['from']}" in data:
            data[n + "_suit"] = data[f"suit_{e['from']}"]
    meta["extras"] = pl.get("extras", [])
    data["info"] = np.array(json.dumps(meta))
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, **data)
    print(json.dumps(meta, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
