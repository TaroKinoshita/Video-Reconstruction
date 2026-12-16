"""Pictures for the front check (src/vrecon/scene/front_check.py): where a set object hides what the film shows.

  python scripts/stage_front.py FRONT.json VIDEO_PREFIX MOVIE_DIR OUT_DIR

Per flagged thing, the frame with most cells in front: film on the left, our scene (MOVIE_DIR/fNNNN.png, scene frames
from 1) on the right, the cells marked red on both. VIDEO_PREFIX + "NN.mp4" is each cut's film.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vrecon.control.core import read_video_rgb  # noqa: E402


def main() -> int:
    front, prefix, movie, out = json.loads(Path(sys.argv[1]).read_text("utf-8")), sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
    out.mkdir(parents=True, exist_ok=True)
    films = {}
    pics = sorted(movie.glob("f*.png"))
    for r in front["things"]:
        if not r["flagged"]:
            continue
        cells = front["cells"][r["thing"]]
        by = {}
        for c in cells:
            by.setdefault((c[0], c[1]), []).append(c)
        (cut, i), got = max(by.items(), key=lambda kv: len(kv[1]))
        if cut not in films:
            films[cut] = read_video_rgb(Path(f"{prefix}{cut:02d}.mp4"))
        film = films[cut][min(i, len(films[cut]) - 1)][:, :, ::-1].copy()
        k = int(front.get("starts", {}).get(str(cut), 1)) + i - 1  # scene frame of film frame i, from 1
        scene = cv2.imdecode(np.fromfile(pics[k], np.uint8), 1) if k < len(pics) else np.zeros_like(film)
        scene = cv2.resize(scene, film.shape[1::-1])
        for _, _, u, v, _, _ in got:
            for im in (film, scene):
                cv2.circle(im, (int(u), int(v)), 3, (0, 0, 255), -1)
        pic = np.concatenate([film, scene], 1)
        cv2.putText(pic, f"{r['thing']}: {r['share']:.0%} in front of film depth (red), cut {cut} frame {i}", (12, 32),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
        cv2.imencode(".jpg", pic)[1].tofile(str(out / f"front_{r['thing']}.jpg"))
        print("picture:", out / f"front_{r['thing']}.jpg")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
