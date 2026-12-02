"""S3: is the person GVHMR tracked in cut A the same person as in cut B? (needed before placing a cut by people)

  python scripts/multicut_identity.py SHOT_PREFIX GVHMR_PREFIX A B

For each cut: the mask label that contains most of GVHMR's projected joints over the frames is the tracked person;
its pixels give a colour histogram (HSV, 16 hue x 8 saturation x 4 value bins, normalised). The two cuts are
compared by Bhattacharyya distance (0 = same colours, 1 = disjoint). Also reports the same distance from the
tracked person of A to every other person label in B, so the answer is relative: is the tracked person of B the
closest match? Prints JSON.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vrecon.control.core import read_video_rgb  # noqa: E402


def hist(pix):
    hsv = cv2.cvtColor(pix.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2HSV)
    h = cv2.calcHist([hsv], [0, 1, 2], None, [16, 8, 4], [0, 180, 0, 256, 0, 256])
    return cv2.normalize(h, h).flatten()


def cut_people(prefix, gprefix, c):
    v = read_video_rgb(f"{prefix}{c:02d}.mp4")
    m = np.load(f"{prefix}{c:02d}.masks.npz")["masks"]
    g = np.load(f"{gprefix}{c:02d}/gvhmr_skeleton.npz", allow_pickle=True)
    H, W = m.shape[1:]
    sx, sy = W / float(g["width"]), H / float(g["height"])
    votes = {}
    for t in range(0, min(len(m), len(g["joints_cam"])), max(1, len(m) // 20)):
        J, K = g["joints_cam"][t], g["K"][t]
        u = np.round((K[0, 0] * J[:, 0] / J[:, 2] + K[0, 2]) * sx).astype(int)
        vv = np.round((K[1, 1] * J[:, 1] / J[:, 2] + K[1, 2]) * sy).astype(int)
        ok = (u >= 0) & (u < W) & (vv >= 0) & (vv < H)
        for lab in m[t][vv[ok], u[ok]]:
            if lab:
                votes[int(lab)] = votes.get(int(lab), 0) + 1
    tracked = max(votes, key=votes.get) if votes else None
    labels = [int(x) for x in np.unique(m) if x]
    hs = {}
    for lab in labels:
        pix = []
        for t in range(0, len(m), max(1, len(m) // 10)):
            vt = cv2.resize(v[min(t, len(v) - 1)], (W, H))
            pix.append(vt[m[t] == lab])
        pix = np.concatenate(pix)
        if len(pix) > 200:
            hs[lab] = hist(pix)
    return tracked, hs


SAME_PERSON = 0.35  # DINOv2 cosine: same person across cuts 0.43-0.71, different people 0.16-0.28 (scenes A, B)


def tracked_label(prefix, gprefix, c):
    """Mask label holding most of GVHMR's projected joints (the person GVHMR followed), or None."""
    return cut_people(prefix, gprefix, c)[0]


def choose_anchor(prefix, gprefix, moved, candidates):
    """Which candidate cut shows the same person GVHMR follows in `moved`? Uses appearance embeddings
    ({prefix}NN.emb.npz from gpu/identity/embed_people.py). The anchor's tracked person must be the best match
    over every person label of every candidate cut and at least SAME_PERSON similar. Returns (cut or None, report)."""
    try:
        em = {c: np.load(f"{prefix}{c:02d}.emb.npz") for c in [moved, *candidates]}
    except FileNotFoundError as e:
        return None, {"why": f"no appearance embedding ({e.filename})"}
    tm = tracked_label(prefix, gprefix, moved)
    lm = list(em[moved]["labels"])
    if tm not in lm:
        return None, {"why": "tracked person of the moved cut has no embedding"}
    q = em[moved]["emb"][lm.index(tm)]
    sims = {f"{c}.{int(l)}": float(e @ q) for c in candidates for l, e in zip(em[c]["labels"], em[c]["emb"])}
    best = max(sims, key=sims.get)
    rep = {"moved_tracked": int(tm), "best_match": best, "similarity": round(sims[best], 3),
           "all": {k: round(v, 3) for k, v in sorted(sims.items(), key=lambda kv: -kv[1])[:6]}}
    bc, bl = (int(x) for x in best.split("."))
    if sims[best] < SAME_PERSON:
        rep["why"] = "no candidate shows a person similar enough"
        return None, rep
    if tracked_label(prefix, gprefix, bc) != bl:
        rep["why"] = "the best match is not the person GVHMR follows in that cut"
        return None, rep
    return bc, rep


def main() -> int:
    prefix, gprefix, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    ta, ha = cut_people(prefix, gprefix, a)
    tb, hb = cut_people(prefix, gprefix, b)
    if ta not in ha or tb not in hb:
        print(json.dumps({"same": None, "why": "tracked person not found in the masks"}))
        return 0
    d = {lab: round(float(cv2.compareHist(ha[ta], h, cv2.HISTCMP_BHATTACHARYYA)), 3) for lab, h in hb.items()}
    best = min(d, key=d.get)
    print(json.dumps({"tracked_a": ta, "tracked_b": tb, "distance_tracked": d[tb], "distance_to_each_b_label": d,
                      "closest_b_label": best, "same": best == tb}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
