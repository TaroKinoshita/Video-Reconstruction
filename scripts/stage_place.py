"""Where each cut sits in one common space, measured: frames of all cuts go through DA3 together, and each cut's own
cameras (scripts/stage_shots.py) are laid on the joint ones.

  python scripts/stage_place.py DIR TAG SHOTS.npz OUT.json [--cuts 0 1 ..] [--ref K] [--per 3] [--compare PLACE.json]

Reads DIR/rc_TAGNN/frames. Every cut is measured several times, with other frames. A cut counts as placed when
more than half of the answers agree (turn within 10 degrees, position within 1 m or 10 % of the distance) and the floors stay level (within
8 degrees); else "measured": false and it has to be placed by hand. Cut world -> common: turn about z, scale, shift.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CV = np.diag([1.0, -1.0, -1.0])


def joint(d: Path, tag: str, cuts: list, N: dict, per: int, shift: float) -> dict:
    """{cut: [(frame, c2w, K, depth map)]} of one DA3 run."""
    tmp = Path(tempfile.mkdtemp(prefix="vrecon_place_"))
    (tmp / "f").mkdir()
    want = []
    for c in cuts:
        for t in sorted({int(round(x)) for x in np.clip((np.arange(per) + shift) / per, 0, 1) * (N[c] - 1)}):
            shutil.copy(d / f"rc_{tag}{c:02d}" / "frames" / f"{t + 1:05d}.png", tmp / "f" / f"{len(want):04d}.png")
            want.append((c, t))
    py = Path(os.environ["LOCALAPPDATA"]) / "vrecon" / "envs" / "da3" / "Scripts" / "python.exe"
    r = subprocess.run([str(py), str(ROOT / "gpu/observe/run_da3.py"), str(tmp / "f"), str(tmp / "o.npz")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=dict(os.environ, PYTHONUTF8="1"))
    if r.returncode:
        raise RuntimeError(r.stderr[-1500:])
    z = np.load(tmp / "o.npz")
    out = {c: [] for c in cuts}
    for i, (c, t) in enumerate(want):
        M = z[f"pred_{i}_extrinsic"].astype(float)
        p = z[f"pred_{i}_pts"][0].astype(float)
        out[c].append((t, M, z[f"pred_{i}_intrinsic"].astype(float), (p - M[:3, 3]) @ M[:3, 2]))
    z.close()
    shutil.rmtree(tmp)
    return out


def unit_size(C, pts, obs, lens35: float) -> float:
    """Metres per joint unit, from the depths of the cut's still points."""
    q = []
    for t, _, K, z in obs:
        x = (pts - C[t, :3, 3]) @ C[t, :3, :3] @ CV
        h, w = z.shape
        f = lens35 / 36 * w
        x = x[x[:, 2] > 0.2]
        u, v = (f * x[:, 0] / x[:, 2] + w / 2).astype(int), (f * x[:, 1] / x[:, 2] + h / 2).astype(int)
        ok = (u >= 0) & (u < w) & (v >= 0) & (v < h)
        near = np.full((h, w), np.inf)  # the nearest point per pixel block: what the picture shows
        np.minimum.at(near, (v[ok] // 6 * 6, u[ok] // 6 * 6), x[ok, 2])
        g = np.isfinite(near)
        if g.sum() > 50:
            q.append(np.median(near[g] / z[g]))
    return float(np.median(q)) if q else np.nan


def mean_rot(Rs) -> np.ndarray:
    U, _, Vt = np.linalg.svd(np.sum(Rs, 0))
    return U @ np.diag([1, 1, np.linalg.det(U @ Vt)]) @ Vt


def steadiest(S, runs: list) -> int:
    """The reference: the cut whose turn to the others comes out most alike in every run."""
    cuts = list(runs[0])
    Y = []
    for J in runs:
        R = [mean_rot([M[:3, :3] @ CV @ S[f"s{c}_cam"][t, :3, :3].T for t, M, *_ in J[c]]) for c in cuts]
        Y.append([[np.arctan2((a.T @ b)[1, 0] - (a.T @ b)[0, 1], (a.T @ b)[0, 0] + (a.T @ b)[1, 1]) for b in R] for a in R])
    Y = np.exp(1j * np.array(Y))  # run, from, to
    return cuts[int(np.abs(Y.mean(0)).mean(1).argmax())]


SPREAD_MAX = 0.25  # people's sizes in one cut may disagree by this much and still set its metres


def solve(S, info, J, ref: int, body: bool = False) -> dict:
    size = {c: J[c][0][2] for c in J}
    if body:  # each cut is already in metres by its people (stage_shots.py): keep that, DA3 only turns and shifts
        size = {c: float(np.median([z for _, _, z in J[c]])) for c in J}
    m = float(np.median(list(size.values())))  # one size for all: a single cut can be off by a third
    G = {c: mean_rot([M[:3, :3] @ CV @ S[f"s{c}_cam"][t, :3, :3].T for t, M, _ in J[c]]) for c in J}
    B = G[ref].T
    org = np.median([m * B @ M[:3, 3] - m / size[ref] * S[f"s{ref}_cam"][t, :3, 3] for t, M, _ in J[ref]], 0)
    # cuts whose metres from people are not sure (no people measured, or their sizes disagree by more than a quarter)
    # take their size from the joint DA3 run, relative to the sure cuts; a silent 1.0 put R224_d's first cut 4x off
    sure = [c for c in J if (info[c].get("scale_spread") is not None and info[c]["scale_spread"] <= SPREAD_MAX)]
    k_sure = float(np.median([m / size[c] for c in sure])) if sure else None
    out = {}
    for c in J:
        R = B @ G[c]
        yaw = np.arctan2(R[1, 0] - R[0, 1], R[0, 0] + R[1, 1])
        Rz = np.array([[np.cos(yaw), -np.sin(yaw), 0], [np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]])
        s = 1.0 if body else m / size[c]
        from_da3 = body and c not in sure and k_sure is not None
        if from_da3:
            s = (m / size[c]) / k_sure
        p = np.median([m * B @ M[:3, 3] - org - s * Rz @ S[f"s{c}_cam"][t, :3, 3] for t, M, _ in J[c]], 0)
        eye = np.median([m * B @ M[:3, 3] - org for _, M, _ in J[c]], 0)
        out[c] = {"yaw": np.degrees(yaw), "xy": p[:2], "z": p[2], "scale": s, "eye": eye, "size_from": "DA3" if from_da3 else "people" if body else "DA3",
                  "tilt": np.degrees(np.arccos(np.clip(R[2, 2], -1, 1)))}
    return out


def turn(a: float) -> float:
    return (a + 180) % 360 - 180


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", type=Path)
    ap.add_argument("tag")
    ap.add_argument("shots")
    ap.add_argument("out", type=Path)
    ap.add_argument("--cuts", type=int, nargs="*")
    ap.add_argument("--ref", type=int)
    ap.add_argument("--per", type=int, default=3)
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--compare", type=Path)
    ap.add_argument("--body", action="store_true", help="keep each cut's own metres (from its people); DA3 gives turn and shift")
    a = ap.parse_args()
    S = np.load(a.shots, allow_pickle=True)
    S = {k: S[k] for k in S.files}
    info = json.loads(str(S["info"]))["shots"]
    cuts = a.cuts or list(range(len(info)))
    N = {c: info[c]["frames"] for c in cuts}
    runs = []
    for i in range(a.runs):  # kept in DIR: the GPU part is done once
        f = a.dir / f"place_run{i}_{a.per}.json"
        if f.exists():
            J = {int(c): [(t, np.array(M), z) for t, M, z in q] for c, q in json.loads(f.read_text("utf-8")).items()}
        else:
            got = joint(a.dir, a.tag, cuts, N, a.per, (i + 0.5) / a.runs)
            J = {c: [(t, M, unit_size(S[f"s{c}_cam"], S[f"s{c}_pts"], q, info[c]["lens_35mm"])) for t, M, _, _ in q]
                 for c, q in got.items()}
            f.write_text(json.dumps({c: [(t, M.tolist(), z) for t, M, z in q] for c, q in J.items()}), encoding="utf-8")
        runs.append(J)
    ref = a.ref if a.ref is not None else steadiest(S, runs)
    runs = [solve(S, info, J, ref, a.body) for J in runs]
    hand = json.loads(a.compare.read_text("utf-8"))["cuts"] if a.compare else {}
    res = {}
    for c in cuts:
        q = [r[c] for r in runs]
        med = np.angle(np.mean(np.exp(1j * np.radians([x["yaw"] for x in q]))), deg=True)
        for _ in range(5):  # a run in which DA3 turned a cut around does not count
            near = sorted(q, key=lambda x: abs(turn(x["yaw"] - med)))[: max(2, (len(q) + 2) // 2)]
            med = np.angle(np.mean(np.exp(1j * np.radians([x["yaw"] for x in near]))), deg=True)
        q = near
        ys = np.array([turn(x["yaw"] - med) for x in q])
        eyes = np.stack([x["eye"] for x in q])
        far = np.linalg.norm(np.median(eyes, 0) - np.median([r[ref]["eye"] for r in runs], 0))
        sp = float(np.median(np.linalg.norm(eyes - np.median(eyes, 0), axis=1)))
        tilt = float(np.median([x["tilt"] for x in q]))
        ok = bool(np.ptp(ys) < 10 and sp < max(1.0, 0.1 * far) and tilt < 8)
        res[str(c)] = {"yaw_deg": round(float(med), 1), "xy": [round(float(v), 2) for v in np.median([x["xy"] for x in q], 0)],
                       "scale": round(float(np.median([x["scale"] for x in q])), 3), "size_from": q[0]["size_from"], "measured": ok,
                       "why": f"joint DA3 run: turn spread {np.ptp(ys):.0f} deg, position spread {sp:.1f} m, floor tilt {tilt:.0f} deg"}
        line = f"cut {c}: {res[str(c)]}"
        if str(c) in hand and "xy" in hand[str(c)] and "xy" in hand.get(str(ref), {}):
            h, r = hand[str(c)], hand[str(ref)]
            t = np.radians(-r["yaw_deg"])
            rel = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]) @ (np.array(h["xy"]) - r["xy"]) / r.get("scale", 1)
            line += f" | by hand: yaw {turn(h['yaw_deg'] - r['yaw_deg']):.0f} xy {np.round(rel, 1).tolist()} scale {h.get('scale', 1) / r.get('scale', 1):.2f}"
        print(line, flush=True)
    a.out.write_text(json.dumps({"ref": ref, "cuts": res}, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
