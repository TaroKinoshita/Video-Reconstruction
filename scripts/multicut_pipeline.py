"""S3 in one command: several cuts of one scene -> one joint 4RC run -> checks -> unconnected cuts placed -> scene.

  python scripts/multicut_pipeline.py OUT_DIR --cut PREFIX CUT [--cut ...] [--frames 30] [--exclude EXCL.masks.npz]

PREFIX + "%02d.mp4" / ".masks.npz" are each cut's video and people masks; GVHMR per cut is looked up at
dirname(PREFIX)/gvhmr_<basename(PREFIX)><CUT>/gvhmr_skeleton.npz (cuts without it can be checked but not placed by
people). Steps (each skipped when its output exists, so a stopped run resumes):
  1 frames   evenly spaced frames from every cut, share of the --frames budget by cut length (at least 3 per cut)
  2 4rc      joint 4RC run on all of them (env 4rc)
  3 check    multicut_check.py: agreement of every pair of cuts
  4 groups   cuts linked when both directions agree >= LINK_AGREE; the reference is the biggest group's longest cut with a GVHMR body
  5 people   multicut_people.py (scale and up per cut from the bodies)
  6 place    every cut outside the reference group that has GVHMR is placed by multicut_place.py (turn and position
             searched, both kept as assumptions in place.json), one after the other on the same run
  6b refine  multicut_rigidfit.py: each linked / placed cut re-placed as a whole when held-out frames agree better
  7 scene    multicut_scene.py --fuse: Blender scene + sheets next to the film
Writes OUT_DIR/pipeline.json with what was linked, what was placed and what could not be.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vrecon.control.core import read_video_rgb  # noqa: E402

LOCAL = Path(os.environ["LOCALAPPDATA"]) / "vrecon"
PY = sys.executable
LINK_AGREE = 0.5


def run(cmd, log: Path, cwd=None):
    with open(log, "w", encoding="utf-8") as fh:
        r = subprocess.run([str(c) for c in cmd], stdout=fh, stderr=subprocess.STDOUT, cwd=cwd,
                           env={**os.environ, "PYTHONUTF8": "1"})
    if r.returncode:
        raise SystemExit(f"failed: {cmd[1] if len(cmd) > 1 else cmd[0]} (see {log})")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--cut", nargs=2, action="append", required=True, metavar=("PREFIX", "CUT"))
    ap.add_argument("--frames", type=int, default=30)
    ap.add_argument("--exclude")
    ap.add_argument("--gvhmr", help="GVHMR prefix: PREFIX%%02d/gvhmr_skeleton.npz (default dirname/gvhmr_<name>)")
    a = ap.parse_args()
    if a.frames > 30:  # 4RC inference.py keeps at most 30 images (spaced evenly), which breaks the frame index
        sys.exit("--frames above 30: 4RC keeps only 30 images per joint run; use fewer cuts to give each more")
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    prefixes = {a.cut[0][0]}
    if len(prefixes) != 1:
        raise SystemExit("all --cut must share one PREFIX")
    prefix = a.cut[0][0]
    cuts = sorted(int(c) for _, c in a.cut)
    rc = out / "rc"
    rep = {"cuts": cuts}
    # 1 frames
    if not (rc / "frames.json").exists():
        vids = {c: read_video_rgb(f"{prefix}{c:02d}.mp4") for c in cuts}
        T = {c: len(v) for c, v in vids.items()}
        share = {c: max(3, int(round(a.frames * T[c] / sum(T.values())))) for c in cuts}
        (rc / "frames").mkdir(parents=True, exist_ok=True)
        fr = []
        for c in cuts:
            for t in sorted({int(round(x)) for x in np.linspace(0, T[c] - 1, share[c])}):
                ok, buf = cv2.imencode(".png", vids[c][t][:, :, ::-1])
                buf.tofile(str(rc / "frames" / f"{len(fr):05d}.png"))
                fr.append([c, t])
        (rc / "frames.json").write_text(json.dumps(fr), encoding="utf-8")
    # 2 4rc
    if not (rc / "4rc.npz").exists():
        run([LOCAL / "envs/4rc/Scripts/python.exe", "inference.py", "--input", rc / "frames", "--save", rc / "4rc.npz"],
            out / "4rc.log", cwd=LOCAL / "src" / "4RC")
    ex = [a.exclude] if a.exclude else []
    # 3 check
    if not (out / "check" / "pairs.json").exists():
        run([PY, ROOT / "scripts/multicut_check.py", rc, prefix, out / "check", *ex], out / "check.log")
    pairs = json.loads((out / "check" / "pairs.json").read_text(encoding="utf-8"))
    # 4 groups (union-find on mutual agreement)
    parent = {c: c for c in cuts}

    def find(c):
        while parent[c] != c:
            c = parent[c]
        return c
    for x in cuts:
        for y in cuts:
            if x < y and pairs[f"{x}->{y}"]["agree"] >= LINK_AGREE and pairs[f"{y}->{x}"]["agree"] >= LINK_AGREE:
                parent[find(y)] = find(x)
    groups = {}
    for c in cuts:
        groups.setdefault(find(c), []).append(c)
    fr = json.loads((rc / "frames.json").read_text(encoding="utf-8"))
    nfr = {c: sum(1 for cc, _ in fr if cc == c) for c in cuts}
    main_g = max(groups.values(), key=lambda g: (len(g), sum(nfr[c] for c in g)))
    gv = a.gvhmr or f"{Path(prefix).parent}/gvhmr_{Path(prefix).name}"
    has_g = {c: Path(f"{gv}{c:02d}/gvhmr_skeleton.npz").exists() for c in cuts}
    ref = max(main_g, key=lambda c: (has_g[c], nfr[c]))  # a body in the reference is needed to place other cuts
    rep.update({"groups": sorted(groups.values()), "reference": ref, "link_agree": LINK_AGREE})
    # 5 people
    if not (out / "people" / "people.json").exists():
        run([PY, ROOT / "scripts/multicut_people.py", rc, prefix, gv, out / "people"], out / "people.log")
    ppl = json.loads((out / "people" / "people.json").read_text(encoding="utf-8"))
    # 6 place every cut outside the reference group, one after the other
    cur = rc
    placed, unplaced = [], []
    for c in cuts:
        if c in main_g:
            continue
        if not (has_g[c] and has_g[ref] and str(c) in ppl["cuts"] and "scale_k" in ppl["cuts"][str(c)]
                and "scale_k" in ppl["cuts"].get(str(ref), {})):
            unplaced.append({"cut": c, "why": "no GVHMR body for this cut or the reference"})
            continue
        # the person the moved cut is placed by must be the same person in the anchor cut (appearance check)
        from multicut_identity import choose_anchor
        anchor, idrep = choose_anchor(prefix, gv, c, [g for g in main_g if has_g[g]])
        if anchor is None:
            unplaced.append({"cut": c, "why": "identity: " + idrep.get("why", ""), "identity": idrep})
            continue
        nxt = out / f"placed_{c}"
        if not (nxt / "place.json").exists():
            run([PY, ROOT / "scripts/multicut_place.py", cur, gv, nxt, "--ref", anchor, "--move", c, "--people",
                 out / "people" / "people.json", "--yaw-search", "--pos-search", "--masks", prefix],
                out / f"place_{c}.log")
        placed.append({"cut": c, "anchor": anchor, "identity": idrep, **{k: v for k, v in json.loads((nxt / "place.json").read_text(encoding="utf-8")).items()
                                    if k in ("measured", "assumed")}})
        cur = nxt
    # 6b re-place every linked or placed cut as a whole (6 DoF) against the others; kept per cut only when it
    # raises agreement on held-out frames (multicut_rigidfit.py, DESIGN_MULTICUT 10.3)
    inside = sorted(set(main_g) | {p["cut"] for p in placed})
    if len(inside) >= 2:
        ref_dir = out / "refined"
        if not (ref_dir / "rigidfit.json").exists():
            run([PY, ROOT / "scripts/multicut_rigidfit.py", cur, prefix, ref_dir, "--cuts", ",".join(map(str, inside)),
                 *(["--exclude", a.exclude] if a.exclude else [])], out / "refined.log")
        rep["refined"] = json.loads((ref_dir / "rigidfit.json").read_text(encoding="utf-8"))
        cur = ref_dir
    rep.update({"placed": placed, "not_placed": unplaced, "final_run": str(cur)})
    # 7 scene
    skip = ",".join(str(u["cut"]) for u in unplaced)
    rep["left_out_of_scene"] = [u["cut"] for u in unplaced]
    if not (out / "scene" / "multicut.blend").exists():
        run([PY, ROOT / "scripts/multicut_scene.py", cur, prefix, out / "scene", *ex, "--fuse",
             *(["--skip", skip] if skip else [])], out / "scene.log")
    (out / "pipeline.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
