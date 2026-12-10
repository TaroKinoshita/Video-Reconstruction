"""Everything r2v needs from a stage scene (scripts/stage_make.py chain), made on this PC: reference crops from the film,
prompts from the scene, and a jobs file for gpu/h3_control/comfy_jobs.py. The clay videos come from
src/vrecon/scene/stage_control.py (one per camera: the film's, or a turned one).

  python scripts/stage_v2v_prep.py --film FILM.mp4 --people PEOPLE.masks.npz --things masks_sam.npz --place place.json \
      --clay source=clay_turn0.mp4 --clay turn30=clay_turn30.mp4 --look look.txt --action action.txt --out DIR

References (at most 8, the model's limit): picture 1 = a full film frame; then each person at the frame where they are
largest and not cut by the border; then the largest film things (SAM outlines), each with 0.6 x its box of context so
the crop shows what it stands on. Prompt = what each picture shows + the clip's look text + how to read the clay
(the same sentence for every clip, scripts/make_prompts.py) + who and what is in the shot (from place.json and the
film's outlines) + the clip's action text. Writes DIR/refs/*.png, DIR/controls/*.mp4 (copies), DIR/jobs.json.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from vrecon.control.core import read_video_rgb  # noqa: E402
from make_prompts import HOW  # noqa: E402

MAX_REFS, CONTEXT = 8, 0.6
# the legend of the semantic clay (src/vrecon/scene/stage_control.py with categories; PLAN v2 P5 wording)
SEMANTIC_HOW = ("<Video 1> is a colour-coded clay 3D render of the shot: follow it for the camera, the position, size and outline "
                "of every object and person, and every motion, frame by frame. Its colours are labels, not looks: orange = a fully "
                "clothed person (a smooth clay mannequin only gives the pose and place; draw the person dressed as in the pictures), "
                "cyan = something a person holds, green = ground, blue-grey = walls, curtains and doors, brown = furniture, "
                "yellow = small objects, darker green = plants. Do not copy its colours or clay look.")
ARTICLE = lambda w: ("an " if w[:1] in "aeiou" else "a ") + w  # noqa: E731


def crop(img, box, ctx=CONTEXT):
    x0, y0, x1, y1 = box
    H, W = img.shape[:2]
    dx, dy = (x1 - x0) * ctx, (y1 - y0) * ctx
    return img[max(0, int(y0 - dy)):min(H, int(y1 + dy)), max(0, int(x0 - dx)):min(W, int(x1 + dx))]


def box_of(m):
    ys, xs = np.where(m)
    return (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1) if len(xs) else None


def touches(box, W, H, pad=3):
    return box[0] <= pad or box[1] <= pad or box[2] >= W - pad or box[3] >= H - pad


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--film", required=True); ap.add_argument("--people", required=True); ap.add_argument("--things", required=True)
    ap.add_argument("--place", required=True); ap.add_argument("--cut", default="0")
    ap.add_argument("--clay", action="append", required=True, help="NAME=video.mp4")
    ap.add_argument("--look", required=True); ap.add_argument("--action", required=True)
    ap.add_argument("--frames", type=int, help="frames of the clay videos (the film window starts at 0)")
    ap.add_argument("--seen", help="hits.npz of src/vrecon/scene/color_hits.py: scene objects the film camera sees; film things "
                    "whose kind none of them names are left out (a film label alone can be wrong: 'television receiver')")
    ap.add_argument("--colours", help="the clay videos have one colour per thing (scripts/stage_colours.py JSON): the prompt "
                    "says so and names each person's colour")
    ap.add_argument("--semantic", action="store_true", help="the clay videos are coloured by category (stage_control.py with categories)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out); (out / "refs").mkdir(parents=True, exist_ok=True); (out / "controls").mkdir(exist_ok=True)
    film = read_video_rgb(a.film)
    T = a.frames or len(film)
    H, W = film.shape[1:3]
    place = json.loads(Path(a.place).read_text("utf-8"))
    who = place["cuts"][int(a.cut)]["people"] if isinstance(place["cuts"], list) else place["cuts"][a.cut]["people"]
    refs = [{"file": "refs/frame_full.png", "says": "a full frame of the original film"}]
    cv2.imencode(".png", film[0][:, :, ::-1])[1].tofile(str(out / refs[0]["file"]))

    P = np.load(a.people, allow_pickle=True)
    pid = {v: int(k) for k, v in json.loads(str(P["id_map"])).items()}
    for obs, kind in who.items():
        if obs not in pid:
            continue
        best = None
        for t in range(0, T, 3):
            m = P["masks"][t] == pid[obs]
            b = box_of(m)
            if b is None or touches(b, W, H):
                continue
            if best is None or m.sum() > best[0]:
                best = (int(m.sum()), t, b)
        if best:
            f = f"refs/person_{obs}.png"
            cv2.imencode(".png", crop(film[best[1]], best[2], .25)[:, :, ::-1])[1].tofile(str(out / f))
            refs.append({"file": f, "says": f"the {kind} (whole figure, face and clothes)", "frame": best[1]})

    S = np.load(a.things)
    ids, lab, uv, fr = list(S["ids"]), S["lab"].astype(int), S["uv"], S["frame"]
    best = {}
    for t in range(len(fr)):
        if fr[t] >= T:
            continue
        for k, name in enumerate(ids):
            m = lab[t] == k + 1
            if m.sum() < 30:
                continue
            p = uv[t][m]
            b = (p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max())
            area = (b[2] - b[0]) * (b[3] - b[1])
            if touches(b, W, H, 6) and name in best:
                continue
            if name not in best or area > best[name][0]:
                best[name] = (area, int(fr[t]), b, touches(b, W, H, 6))
    things = sorted(best.items(), key=lambda x: -x[1][0])
    things = [t for t in things if t[1][0] < .35 * W * H]  # a box over a third of the frame is a wall or a mislabel, not a thing
    if a.seen:
        sys.path.insert(0, str(ROOT / "scripts"))
        from color_check import KIND  # scene word -> film classes
        hn = np.load(a.seen)
        seen_names = {str(hn["names"][i]) for i in np.unique(hn["hit"]) if i >= 0}
        allowed = set()
        for nm in seen_names:
            for w in re.findall(r"[a-z]+", nm.lower()):
                allowed |= set(KIND.get(w, "").split()) | {w}
        things = [t for t in things if re.sub(r"_\d+$", "", t[0]).replace("_", " ") in allowed]
    for name, (area, t, b, cut) in things[:MAX_REFS - len(refs)]:
        cls = re.sub(r"_\d+$", "", name).replace("_", " ")
        f = f"refs/thing_{name}.png"
        ctx = CONTEXT if area < .05 * W * H else .15  # big things need little context
        cv2.imencode(".png", crop(film[t], tuple(int(x) for x in b), ctx)[:, :, ::-1])[1].tofile(str(out / f))
        refs.append({"file": f, "says": ARTICLE(cls) + " with its surroundings" + (" (cut by the frame edge in the film)" if cut else ""),
                     "frame": t})

    pics = "; ".join(f"<Picture {i + 1}> shows {r['says']}" for i, r in enumerate(refs))
    pics += ". Keep the look of every person and object from the pictures."
    n = len(who)
    people = f"Exactly {n} {'person is' if n == 1 else 'people are'} in the shot: " + "; ".join(f"the {k}" for k in who.values()) + \
        ". Do not add any other person."
    others = sorted({re.sub(r"_\d+$", "", nm).replace("_", " ") for nm, _ in things})
    objs = "The room holds " + ", ".join(others) + " (objects, not people). Anything cut by the frame edge continues outside the picture."
    look, action = Path(a.look).read_text("utf-8").strip(), Path(a.action).read_text("utf-8").strip()
    jobs = []
    for spec in a.clay:
        name, path = spec.split("=", 1)
        kind = "idclay" if a.colours else "semantic" if a.semantic else "clay"
        dst = out / "controls" / f"control_{kind}_{name}.mp4"
        shutil.copy(path, dst)
        how = SEMANTIC_HOW if a.semantic else HOW["clay"]
        if a.colours:
            cj = json.loads(Path(a.colours).read_text("utf-8"))["colours"]
            def cname(rgb):
                import colorsys
                h, l, sat = colorsys.rgb_to_hls(*rgb)
                names = ["red", "orange", "yellow", "lime", "green", "teal", "cyan", "blue", "violet", "magenta", "pink", "red"]
                return names[int(round(h * 11))]
            who_col = []
            for obs, kind_ in who.items():
                key = next((k for k in cj if k.startswith(f"person:{kind_}_")), None)
                if key:
                    who_col.append(f"the {cname(cj[key])} figure is the {kind_}")
            how = HOW["idclay"] + (" In it " + ", ".join(who_col) + " (a smooth clay mannequin only gives the pose and place; draw "
                                   "each person dressed as in the pictures)." if who_col else "") + " Do not copy its clay look."
        jobs.append({"id": f"{name}__{kind}", "group": "main", "scene": name, "control": f"controls/{dst.name}", "control_kind": kind,
                     "ref_images": [r["file"] for r in refs],
                     "prompt": "\n".join([pics, look, how, people + " " + objs, action])})
    (out / "jobs.json").write_text(json.dumps({"about": "r2v jobs written by scripts/stage_v2v_prep.py",
                                               "defaults": {"seeds": [43], "num_inference_steps": 30, "guidance_scale": 1.0,
                                                            "control_context_scale": 1.0, "negative_prompt": ""},
                                               "refs": refs, "jobs": jobs}, indent=1, ensure_ascii=False), "utf-8")
    print(len(refs), "references;", len(jobs), "jobs ->", out / "jobs.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
