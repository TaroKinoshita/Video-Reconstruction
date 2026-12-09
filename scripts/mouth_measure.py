"""How open each person's mouth is in every frame of the film (singing, talking), without a face model.

  python scripts/mouth_measure.py FILM.mp4 BODY_DIR OUT.json [--labels obs_1 obs_2]

BODY_DIR holds SAM 3D Body's f<frame>_<label>.json (keypoints_2d: 0 nose, 1/2 eyes, film pixels). Per frame the face is
cut out at the eyes' scale; the mouth is the dark inside between nose and chin: pixels much darker than the face's own
skin there. Faces turned away (eyes closer than half their usual distance) or too small are skipped and filled in from
neighbouring frames. Output per label: frames, openness 0..1 (1 = the widest of the clip, 0 = closed), and which frames
were measured. Writes OUT.png: face crops with the measured mouth box, for looking.
"""
import argparse
import glob
import json
import os
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vrecon.control.core import read_video_rgb  # noqa: E402


def openness(img, k):
    nose, le, re = k[0][:2], k[1][:2], k[2][:2]
    e = float(np.linalg.norm(le - re))
    if e < 6:
        return None, e, None
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(float)
    x0, x1 = int(nose[0] - .55 * e), int(nose[0] + .55 * e)
    y0, y1 = int(nose[1] + .3 * e), int(nose[1] + 1.25 * e)
    H, W = g.shape
    if x0 < 0 or y0 < 0 or x1 >= W or y1 >= H:
        return None, e, None
    box = g[y0:y1, x0:x1]
    sx0, sx1 = int(nose[0] - 1.0 * e), int(nose[0] + 1.0 * e)  # skin reference: cheeks beside the nose
    cheeks = np.r_[g[int(nose[1] - .1 * e):int(nose[1] + .3 * e), max(0, sx0):int(nose[0] - .5 * e)].ravel(),
                   g[int(nose[1] - .1 * e):int(nose[1] + .3 * e), int(nose[0] + .5 * e):min(W, sx1)].ravel()]
    if cheeks.size < 10:
        return None, e, None
    skin = np.median(cheeks)
    dark = box < .5 * skin
    return float(dark.sum()) / (e * e), e, (x0, y0, x1, y1)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("film"); ap.add_argument("body"); ap.add_argument("out")
    ap.add_argument("--labels", nargs="*", default=None)
    a = ap.parse_args()
    v = read_video_rgb(a.film)
    labels = a.labels or sorted({os.path.basename(p).split("_", 1)[1][:-5] for p in glob.glob(os.path.join(a.body, "f*_obs_*.json"))
                                 if not p.endswith("_0.json")})
    res, strips = {}, []
    for lab in labels:
        fs = sorted(glob.glob(os.path.join(a.body, f"f*_{lab}.json")))
        rows = []
        for p in fs:
            fr = int(os.path.basename(p)[1:5])
            ppl = json.load(open(p, encoding="utf-8"))["metadata"]["people"]
            if not ppl or fr >= len(v):
                continue
            k = np.array(ppl[0]["keypoints_2d"])
            o, e, box = openness(v[fr], k)
            rows.append((fr, o, e, box))
        es = np.array([r[2] for r in rows])
        usual = np.median(es) if len(es) else 0
        fr_all = np.array([r[0] for r in rows])
        val = np.array([r[1] if (r[1] is not None and r[2] > .5 * usual) else np.nan for r in rows], float)
        ok = ~np.isnan(val)
        if ok.sum() < 3:
            continue
        val = np.interp(fr_all, fr_all[ok], val[ok])
        val = np.convolve(np.pad(val, 1, mode="edge"), [.25, .5, .25], "valid")  # one-frame jitter off
        top = np.percentile(val, 97)
        val = np.clip(val / top, 0, 1) if top > 1e-4 else val * 0
        res[lab] = {"frames": fr_all.tolist(), "open": [round(float(x), 3) for x in val], "measured": ok.tolist()}
        crops = []
        for (fr, o, e, box), x in list(zip(rows, val))[::max(1, len(rows) // 10)][:10]:
            k = e * 1.6
            img = v[fr].copy()
            if box:
                cv2.rectangle(img, box[:2], box[2:], (0, 255, 0), 1)
                cx, cy = (box[0] + box[2]) // 2, box[1]
                c = img[max(0, int(cy - 1.5 * k)):int(cy + 1.2 * k), max(0, int(cx - 1.3 * k)):int(cx + 1.3 * k)]
            else:
                c = np.zeros((10, 10, 3), np.uint8)
            c = cv2.resize(c, (120, 120)) if c.size else np.zeros((120, 120, 3), np.uint8)
            cv2.putText(c, f"{fr} {x:.2f}", (3, 14), cv2.FONT_HERSHEY_SIMPLEX, .45, (255, 255, 0), 1)
            crops.append(c)
        strips.append(np.hstack(crops))
    Path(a.out).write_text(json.dumps(res), "utf-8")
    if strips:
        w = max(s.shape[1] for s in strips)
        cv2.imencode(".png", np.vstack([np.pad(s, ((0, 0), (0, w - s.shape[1]), (0, 0))) for s in strips])[:, :, ::-1])[1].tofile(
            str(Path(a.out).with_suffix(".png")))
    for lab, r in res.items():
        print(lab, "measured", sum(r["measured"]), "of", len(r["frames"]), "frames; open > 0.4 in", sum(x > .4 for x in r["open"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
