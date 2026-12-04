"""Surfaces for a set nobody draws: measured depth of a few frames per cut, put into the stage.

  python scripts/stage_autoset.py STAGE.npz DIR TAG      (DIR, TAG as in scripts/stage_measure.py; writes into STAGE.npz)

Then build the scene with src/vrecon/scene/auto_set.py as the set script and paint it with scripts/stage_skin.py.
DIR/TAG_shotNN.sem.npz (gpu/observe/run_mask2former.py) tells the sky; without it there is none.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from multishot_prep import sampled  # noqa: E402
from vrecon.analysis import auto_set  # noqa: E402
from vrecon.analysis.from_4d import labels_at_model_pixels, load_4rc  # noqa: E402
from vrecon.control.core import read_video_rgb  # noqa: E402


def main() -> int:
    stage, d, g = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    data = {k: v for k, v in np.load(stage).items() if not k.startswith("auto_")}
    info = json.loads(str(data["info"]))
    shots = json.loads(str(np.load(d / "shots.npz", allow_pickle=True)["info"]))["shots"]
    light = []
    for c, q in info["cuts"].items():
        k = int(c)
        if f"pts_{c}" not in data:
            continue
        rgb = read_video_rgb(d / f"{g}_shot{k:02d}.mp4")
        n, H, W = rgb.shape[:3]
        light.append(((rgb[::10] / 255.0) ** 2.2).mean((0, 1, 2)))
        fr = sampled(n)
        m = load_4rc(d / f"rc_{g}{k:02d}" / "4rc.npz", W, H, fr)

        def lab(p, name=None):
            if not p.exists():
                return np.zeros(m.pts.shape[:3], bool)
            z = np.load(p)
            x = z["masks"]
            if x.shape[1:] != (H, W):
                x = x[:, np.arange(H) * x.shape[1] // H][:, :, np.arange(W) * x.shape[2] // W]
            x = labels_at_model_pixels(m, x)
            ids = {v: int(i) for i, v in json.loads(str(z["id_map"])).items()}
            return x > 0 if name is None else x == ids.get(name, -1)
        w2c = np.linalg.inv(m.c2w)
        z = np.einsum("nj,nhwj->nhw", w2c[:, 2, :3], m.pts) + w2c[:, 2, 3][:, None, None]
        z = z * shots[k]["scale"] * q.get("scale", 1.0)
        out, took = auto_set.build(z, m.src_uv, lab(d / f"{g}_shot{k:02d}.masks.npz") | lab(d / f"{g}_shot{k:02d}.sem.npz", "obs_0"),
                                   lab(d / f"{g}_shot{k:02d}.sem.npz", "sky"), data[f"cam_{c}"][fr], q["lens_35mm"] / 36 * W, (W, H))
        for j, (V, Q, U) in enumerate(out):
            data[f"auto_{c}_{j:02d}_v"], data[f"auto_{c}_{j:02d}_f"], data[f"auto_{c}_{j:02d}_u"] = V, Q, U
        print(f"cut {c}: {len(out)} surfaces from frames {[fr[t] for t in took]}, {sum(len(o[1]) for o in out)} faces", flush=True)
    data["auto_light"] = np.mean(light, 0)
    np.savez_compressed(stage, **data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
