"""Set the size of cuts the people could not size, from the things the cuts share: a table, a door, a cabinet has one
height above the floor, whichever cut sees it; so has the ceiling.

  python scripts/stage_place_things.py WORK TAG SHOTS.npz PLACE.json OUT.json

Needs WORK/TAG_shot{k}.parts.npz (names of things per frame, Mask2Former ADE20K, as stage_make.py makes them). Each
cut's points (s{k}_pts, the cut's own level metres, floor at 0) take the name most frames show at their place (only
points nearest the camera in their part of the picture vote). Per cut and name: the height of the thing's top (95 %
of its points' heights), only when the cut has a floor and the thing has enough points and its top is not cut off by
the picture's upper edge.
Things of one name are split into separate things (joined points seen from above). Sure cuts: size from the people
(PLACE.json size_from "people"). A cut sized another way (DA3): every pairing of one of its things with a same-named
thing of a sure cut proposes a size (height ratio); the proposal that puts most of its things within NEAR m of a
same-named sure thing (the ceiling needs no place) with heights within SPREAD wins, if at least MIN_SHARED agree; the
size is then the median of their ratios. Otherwise the cut keeps its size and the reason is written. Turn and position
are not changed. Last resort for a cut that shares nothing: the usual heights of what it sees (TYPICAL: a door 2.05 m,
a table 0.75 m, ...; no seats), used only when at least MIN_TYPICAL things agree within TYPICAL_SPREAD and they say the
size is more than TYPICAL_OFF off (rough: it only catches big errors). Test: scripts/things_bench.py.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from multishot_prep import sampled  # noqa: E402

SKIP = {"wall", "floor", "ceiling", "sky", "building", "person", "road", "grass", "sidewalk", "earth", "mountain",
        "house", "skyscraper", "field", "sand", "water", "sea", "rug", "path", "land", "fence", "column", "pillar",
        "railing", "stairs", "stairway", "step", "light"}
TYPICAL = {"door": 2.05, "table": 0.75, "desk": 0.75, "counter": 0.92, "kitchen island": 0.92, "coffee table": 0.45,
           "sink": 0.9, "refrigerator": 1.75, "stove": 0.9, "bathtub": 0.55, "wardrobe": 1.9, "washer": 0.9,
           "dishwasher": 0.85, "ceiling": 2.7}  # usual top heights (m), the last resort. Not seats: chairs, sofas and
# armchairs are often seen only to the seat, so their measured top is not their back (F062_b: 4 seats said 1.5x wrong)
MIN_TYPICAL, TYPICAL_SPREAD, TYPICAL_OFF = 3, 0.25, 0.3
MIN_PTS, MIN_SHARED, SPREAD, CELL, NEAR = 150, 2, 0.15, 8, 1.2


def name(v: str) -> str:
    return v.split(",")[0].strip()


def blobs(Q, cell=0.2, least=MIN_PTS):
    """Separate things of one name: points joined on a CELL grid seen from above."""
    k = np.floor(Q[:, :2] / cell).astype(int)
    keys = {tuple(x) for x in k}
    seen, out = set(), []
    for s0 in keys:
        if s0 in seen:
            continue
        stack, comp = [s0], set()
        while stack:
            x = stack.pop()
            if x in seen or x not in keys:
                continue
            seen.add(x)
            comp.add(x)
            stack += [(x[0] + i, x[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
        m = np.array([tuple(x) in comp for x in k])
        if m.sum() >= least:
            out.append(Q[m])
    return out


def labels(P, cams, lens35, W, H, masks):
    """Name id per point: votes over frames, only points nearest the camera in their CELL x CELL part of the picture."""
    n, (h, w) = len(P), masks.shape[1:]
    f = lens35 / 36 * W
    votes: dict[int, np.ndarray] = {}
    fr = range(len(cams)) if len(masks) == len(cams) else sampled(len(cams))  # stage_make names only sampled frames
    for i, C in enumerate(cams[list(fr)][: len(masks)]):
        w2c = np.linalg.inv(C)
        q = P @ w2c[:3, :3].T + w2c[:3, 3]
        z = -q[:, 2]
        ok = z > 0.1
        u = (f * q[:, 0] / np.maximum(z, 1e-6) + W / 2) * w / W
        v = (H / 2 - f * q[:, 1] / np.maximum(z, 1e-6)) * h / H
        ok &= (u >= 0) & (u < w) & (v >= 0) & (v < h)
        idx = np.where(ok)[0]
        if not len(idx):
            continue
        cell = (v[idx] // CELL).astype(int) * (w // CELL + 1) + (u[idx] // CELL).astype(int)
        near = np.full(cell.max() + 1, np.inf)
        np.minimum.at(near, cell, z[idx])
        front = z[idx] <= near[cell] * 1.08
        idx = idx[front]
        lab = masks[i][v[idx].astype(int), u[idx].astype(int)].astype(int)
        edge = v[idx] < 3  # the top row: things cut off by the picture
        for L in np.unique(lab):
            if L <= 0:
                continue
            m = lab == L
            votes.setdefault(int(L), np.zeros(n, np.int32))[idx[m]] += 1
            votes.setdefault(-int(L), np.zeros(n, np.int32))[idx[m & edge]] += 1
    keys = [k for k in votes if k > 0]
    if not keys:
        return np.zeros(n, int), {}
    V = np.stack([votes[k] for k in keys])
    best = np.where(V.max(0) > 0, np.array(keys)[V.argmax(0)], 0)
    cut_off = {k: int(((votes[-k] > 0) & (best == k)).sum()) for k in keys if -k in votes}  # its points at the top edge
    return best, cut_off


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("work", type=Path)
    ap.add_argument("tag")
    ap.add_argument("shots", type=Path)
    ap.add_argument("place", type=Path)
    ap.add_argument("out", type=Path)
    a = ap.parse_args()
    S = np.load(a.shots, allow_pickle=True)
    info = json.loads(str(S["info"]))["shots"]
    W, H = int(S["W"]), int(S["H"])
    place = json.loads(a.place.read_text("utf-8"))
    C = {int(k): v for k, v in place["cuts"].items()}
    things: dict[int, list] = {}  # per cut: (name, x, y, top height) in the cut's own level metres, one per separate thing
    for c in sorted(C):
        pf = a.work / f"{a.tag}_shot{c:02d}.parts.npz"
        if not pf.exists() or f"s{c}_pts" not in S.files:
            print(f"cut {c}: no names of things")
            continue
        p = np.load(pf)
        ids = {int(k): name(v) for k, v in json.loads(str(p["id_map"])).items()}
        P = S[f"s{c}_pts"]
        lab, cut_off = labels(P, S[f"s{c}_cam"], info[c]["lens_35mm"], W, H, p["masks"])
        floor = np.isin(lab, [k for k, v in ids.items() if v in ("floor", "rug")])
        if not (floor.sum() > 500 and abs(np.median(P[floor, 2])) < 0.1):
            print(f"cut {c}: no floor seen, heights unknown")
            continue
        things[c] = []
        ceil = np.isin(lab, [k for k, v in ids.items() if v == "ceiling"])
        if ceil.sum() > 500:  # one height for the whole room: needs no place
            things[c].append(("ceiling", np.nan, np.nan, float(np.median(P[ceil, 2]))))
        for L in np.unique(lab):
            nm = ids.get(int(L), "")
            m = lab == L
            if L <= 0 or nm in SKIP or m.sum() < MIN_PTS or cut_off.get(int(L), 0) > 0.1 * m.sum():
                continue  # (top running out of the picture: the height seen is not the thing's height)
            for q in blobs(P[m]):
                things[c].append((nm, float(q[:, 0].mean()), float(q[:, 1].mean()), float(np.percentile(q[:, 2], 95))))
        print(f"cut {c}: " + (", ".join(f"{t[0]} {t[3]:.2f}" for t in things[c]) or "no things"))

    def world(c, t, s):
        r = np.radians(C[c]["yaw_deg"])
        return s * np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]]) @ [t[1], t[2]] + np.array(C[c]["xy"])

    sure = [c for c in C if C[c].get("size_from") == "people" and things.get(c)]
    known = [(t[0], world(c, t, C[c].get("scale", 1.0)), t[3] * C[c].get("scale", 1.0)) for c in sure for t in things[c]]
    print(f"sure cuts (size from people): {sure}, {len(known)} things")
    for c in sorted(C):
        if c in sure or not things.get(c):
            continue
        s = C[c].get("scale", 1.0)
        best = (0, None, [])
        for t in things[c]:  # every pairing with a same-named sure thing proposes a size; count the things it puts in place
            for nm, _, h in known:
                if nm != t[0] or t[3] < 0.15:
                    continue
                r = h / (t[3] * s)
                ok = []
                for t2 in things[c]:
                    w = world(c, t2, s * r)
                    for nm2, w2, h2 in known:
                        if nm2 == t2[0] and (t2[0] == "ceiling" or np.linalg.norm(w - w2) < NEAR) and abs(h2 / (t2[3] * s * r) - 1) < SPREAD:
                            ok.append(h2 / (t2[3] * s))
                            break
                if len(ok) > best[0]:
                    best = (len(ok), r, ok)
        n, r, ok = best
        if n < MIN_SHARED:
            # nothing shared: the usual heights of what it sees, only when several agree and the size is far off
            r = np.array([TYPICAL[t[0]] / (t[3] * s) for t in things[c] if t[0] in TYPICAL and t[3] > 0.15])
            if len(r) >= MIN_TYPICAL:
                med = float(np.median(r))
                spread = float(np.median(np.abs(r / med - 1)))
                if spread < TYPICAL_SPREAD and abs(med - 1) > TYPICAL_OFF:
                    C[c].update({"scale": round(s * med, 3), "size_from": "usual sizes", "things": f"{len(r)} things of usual size, x{med:.2f}"})
                    print(f"cut {c}: size x{med:.2f} from the usual sizes of {len(r)} things (spread {spread:.0%})")
                    continue
            C[c]["things"] = f"{n} shared things in place: size kept"
            print(f"cut {c}: {n} shared things in place, size kept")
            continue
        med = float(np.median(ok))
        C[c].update({"scale": round(s * med, 3), "size_from": "things", "things": f"{n} shared things, x{med:.2f}"})
        print(f"cut {c}: size x{med:.2f} from {n} shared things")
    place["cuts"] = {str(k): v for k, v in C.items()}
    a.out.write_text(json.dumps(place, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
