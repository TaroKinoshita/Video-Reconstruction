"""Colour of every object against the film: where the film's own label (Mask2Former ADE20K, the shot's parts.npz) says the
same kind of thing, compare the median colour of the film and of the render. Lists objects whose colour is off, worst first,
with a picture of film / render swatches.

  python scripts/color_check.py SCENE.blend FILM.mp4 PARTS.npz OUT_DIR [--frames 0,142,295]

Needs no truth: only the film, its labels and the scene. People are compared with the film's "person" pixels.
Thresholds: dE > 12 (CIE76 on Lab) or lightness off by > 10 is reported.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vrecon.control.core import read_video_rgb  # noqa: E402

BLENDER = os.environ.get("VRECON_BLENDER", r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
# scene name word -> film ADE classes that show the same kind of thing
KIND = {
    "wall": "wall column", "floor": "floor rug", "rug": "rug floor", "carpet": "rug floor", "ceiling": "ceiling",
    "curtain": "curtain blind", "drape": "curtain", "cabinet": "cabinet wardrobe chest of drawers buffet case",
    "secretary": "cabinet wardrobe chest of drawers", "wardrobe": "wardrobe cabinet", "chest": "chest of drawers cabinet",
    "chair": "chair armchair seat", "armchair": "armchair chair", "sofa": "sofa", "table": "table desk coffee table",
    "console": "table desk", "desk": "desk table", "plant": "plant flower tree", "leaves": "plant tree", "pot": "pot vase plant",
    "painting": "painting poster", "picture": "painting poster", "frame": "painting", "mirror": "mirror",
    "door": "door screen door", "window": "windowpane", "glass": "windowpane door", "lamp": "lamp light sconce",
    "sconce": "sconce lamp light", "chandelier": "chandelier", "mantel": "fireplace", "fireplace": "fireplace",
    "shelf": "shelf bookcase", "vase": "vase pot", "flower": "flower plant", "cushion": "cushion pillow",
}
PERSON_WORDS = ("man_", "woman_", "person", "body", "jacket", "trousers", "skirt", "dress", "hair", "face", "top", "shoes")
DE_MAX, DL_MAX, MIN_PX, PERSON_MIN_PX, LIGHT_AB_MAX = 12.0, 10.0, 150, 3000, 14.0


def classes_for(name: str, people: set) -> set:
    if name in people:
        return {"person"}
    words = re.findall(r"[a-z]+", name.lower())
    out = set()
    for w in words:
        out |= set(KIND.get(w, "").split()) if w in KIND else set()
    # multi-word ADE classes
    return {c for c in out} | ({"chest of drawers"} if "chest" in out else set())


def lab(rgb: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(rgb.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(float) * [100 / 255, 1, 1] - [0, 128, 128]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("blend"); ap.add_argument("film"); ap.add_argument("parts"); ap.add_argument("out")
    ap.add_argument("--frames", default="0,142,295")
    ap.add_argument("--width", type=int, default=320)
    a = ap.parse_args()
    out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    P = np.load(a.parts, allow_pickle=True)
    ids = {int(k): v.strip() for k, v in json.loads(str(P["id_map"])).items()}
    pframes = list(range(len(P["masks"])))
    sampled = json.loads(str(P["meta"])).get("frames")
    film = read_video_rgb(a.film)
    film = film[0] if isinstance(film, tuple) else film
    if sampled is None:  # parts.npz made by stage_make holds the sampled frames in order
        sys.path.insert(0, str(ROOT / "scripts"))
        from stage_make import sampled as smp  # noqa: E402
        sampled = [int(x) for x in smp(len(film))]
    want = [int(x) for x in a.frames.split(",")]
    want = [min(sampled, key=lambda s: abs(s - w)) for w in want]
    hdir = out / "hits"
    if not (hdir / "hits.npz").exists():
        r = subprocess.run([BLENDER, "-b", "--factory-startup", a.blend, "-P", str(ROOT / "src/vrecon/scene/color_hits.py"), "--",
                            str(hdir), ",".join(map(str, want)), str(a.width)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if "HITS_DONE" not in r.stdout:
            print(r.stdout[-1500:], r.stderr[-1500:]); return 1
    Hn = np.load(hdir / "hits.npz")
    names = list(Hn["names"]); hit = Hn["hit"]; T, H, W = hit.shape
    people = {n for n in names if n.startswith(("man_", "woman_", "person_"))}
    acc = {}
    for t, f in enumerate(want):
        fr = cv2.resize(film[f], (W, H), interpolation=cv2.INTER_AREA)
        lbl = cv2.resize(P["masks"][sampled.index(f)].astype(np.int32), (W, H), interpolation=cv2.INTER_NEAREST)
        rd = cv2.imdecode(np.fromfile(str(hdir / f"render_{f:04d}.png"), np.uint8), 1)[:, :, ::-1]
        rd = cv2.resize(rd, (W, H), interpolation=cv2.INTER_AREA)
        cls = np.vectorize(lambda i: ids.get(int(i), ""))(lbl)
        for i, n in enumerate(names):
            m = hit[t] == i
            if m.sum() < 20:
                continue
            want_c = classes_for(n, people)
            if not want_c:
                continue
            m &= np.isin(cls, list(want_c))
            if m.sum() < 20:
                continue
            d = acc.setdefault(n, {"film": [], "render": []})
            d["film"].append(fr[m]); d["render"].append(rd[m])
    rows = []
    for n, d in acc.items():
        f = np.concatenate(d["film"]); r = np.concatenate(d["render"])
        if len(f) < (PERSON_MIN_PX if n in people else MIN_PX):  # parts of a person are small and the bodies do not line up
            continue
        Lf, Lr = lab(f), lab(r)
        fl, rl = np.median(Lf, 0), np.median(Lr, 0)
        de = float(np.linalg.norm(fl - rl))
        # the light part (ground of a print, lit side): a pattern whose ground is the wrong colour hides in the median
        hf, hr = Lf[Lf[:, 0] >= np.percentile(Lf[:, 0], 75)], Lr[Lr[:, 0] >= np.percentile(Lr[:, 0], 75)]
        hde = float(np.linalg.norm(np.median(hf[:, 1:], 0) - np.median(hr[:, 1:], 0)))  # hue/chroma of the light part
        hdl = float(np.median(hr[:, 0]) - np.median(hf[:, 0]))  # lightness of the light part
        rows.append({"object": n, "pixels": int(len(f)), "dE": round(de, 1), "dL": round(float(rl[0] - fl[0]), 1),
                     "light_dAB": round(hde, 1), "light_dL": round(hdl, 1),
                     "film_rgb": [int(x) for x in np.median(f, 0)], "render_rgb": [int(x) for x in np.median(r, 0)],
                     "film_light_rgb": [int(x) for x in np.median(f[Lf[:, 0] >= np.percentile(Lf[:, 0], 75)], 0)],
                     "render_light_rgb": [int(x) for x in np.median(r[Lr[:, 0] >= np.percentile(Lr[:, 0], 75)], 0)],
                     "off": bool(de > DE_MAX or abs(rl[0] - fl[0]) > DL_MAX or hde > LIGHT_AB_MAX or abs(hdl) > DL_MAX + 2)})
    rows.sort(key=lambda x: -x["dE"])
    (out / "color_check.json").write_text(json.dumps(rows, indent=1), "utf-8")
    sw = np.full((28 * max(1, len(rows)), 520, 3), 255, np.uint8)
    for k, x in enumerate(rows):
        y = 28 * k
        sw[y + 2:y + 26, 0:60] = x["film_rgb"][::-1]; sw[y + 2:y + 26, 64:124] = x["render_rgb"][::-1]
        cv2.putText(sw, f"{x['object'][:30]} dE {x['dE']} dL {x['dL']} light {x['light_dAB']}" + ("  OFF" if x["off"] else ""), (130, y + 19),
                    cv2.FONT_HERSHEY_SIMPLEX, .42, (0, 0, 200) if x["off"] else (0, 0, 0), 1)
    cv2.imencode(".png", sw)[1].tofile(str(out / "color_check.png"))
    for x in rows:
        if x["off"]:
            print(f"OFF {x['object']:30s} dE {x['dE']:5.1f} dL {x['dL']:6.1f} lightAB {x['light_dAB']:5.1f} film {x['film_rgb']} render {x['render_rgb']}")
    print(f"{sum(x['off'] for x in rows)} of {len(rows)} objects off")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
