"""A set nobody draws: first a plan of the things in it and how much each matters, then their shapes, then the rest.

  python scripts/stage_autoset.py STAGE.npz DIR TAG      (DIR, TAG as in scripts/stage_measure.py; writes into STAGE.npz)

Then build the scene with src/vrecon/scene/auto_set.py as the set script and paint it with scripts/stage_skin.py.
plan.json beside STAGE.npz is the plan. Change "importance" there (1 careful, 2 rough, 3 background) and run this again.
DIR/TAG_shotNN.parts.npz (run_mask2former.py --every --frames ...) names the things; without it everything is background.
DIR/TAG_shotNN.sem.npz (gpu/observe/run_mask2former.py) tells the sky; without it there is none.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from multishot_prep import sampled  # noqa: E402
from vrecon.analysis import auto_set, plan_set  # noqa: E402
from vrecon.analysis.from_4d import labels_at_model_pixels, load_4rc  # noqa: E402
from vrecon.control.core import read_video_rgb  # noqa: E402


def main() -> int:
    stage, d, g = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    data = {k: v for k, v in np.load(stage).items() if not k.startswith(("auto_", "thing_"))}
    info = json.loads(str(data["info"]))
    shots = json.loads(str(np.load(d / "shots.npz", allow_pickle=True)["info"]))["shots"]
    light, book = [], stage.with_name("plan.json")
    said = json.loads(book.read_text("utf-8")) if book.exists() else {}
    plans = {}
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
        folk, sky = lab(d / f"{g}_shot{k:02d}.masks.npz") | lab(d / f"{g}_shot{k:02d}.sem.npz", "obs_0"), lab(d / f"{g}_shot{k:02d}.sem.npz", "sky")
        cams, f, kind = data[f"cam_{c}"][fr], q["lens_35mm"] / 36 * W, np.zeros(z.shape, np.uint8)
        parts = d / f"{g}_shot{k:02d}.parts.npz"
        away = folk
        if parts.exists():
            p = np.load(parts)
            names = {int(i): v for i, v in json.loads(str(p["id_map"])).items()}
            uv = np.clip(np.round(m.src_uv).astype(int), 0, [W - 1, H - 1])
            L = p["masks"][:, uv[..., 1], uv[..., 0]].astype(int)
            for j, part in enumerate(("floor", "walls", "ceiling")):
                kind[np.isin(L, [i for i, v in names.items() if plan_set.structure(v) == part])] = j + 1
            ray = np.stack([(m.src_uv[..., 0] - W / 2) / f, -(m.src_uv[..., 1] - H / 2) / f, -np.ones(z.shape[1:])], -1)
            X = np.einsum("nhwj,nkj->nhwk", ray * z[..., None], cams[:, :3, :3]) + cams[:, None, None, :3, 3]
            inv = [auto_set.sharpen((1 / np.maximum(x, 0.05)).astype(np.float32)) for x in z]
            K = [data[f"kp_{pid}"][::5][:, [9, 13, 14, 41, 62]].reshape(-1, 3) for pid in q.get("bodies", {})]
            plan = plan_set.things(X, np.where(folk, 0, L), np.stack([auto_set.jumps(x) for x in inv]), names, cams[:, :3, 3],
                                   np.concatenate(K)[:4000] if K else None)
            for t in plan:
                t["importance"] = {x["id"]: x["importance"] for x in said.get(c, [])}.get(t["id"], t["importance"])
                if t["importance"] > 2:
                    continue
                best = max(t["frames"], key=lambda i: plan_set.worth(t["frames"][i]))
                size_ = sorted(t["size_m"])
                got = plan_set.lowpoly(t["frames"][best], inv[best], m.src_uv, cams[best], f, (W, H), t["importance"], float(np.clip(0.5 * size_[1], 0.03, 0.35)))
                if got is None:
                    t["importance"] = 3
                    continue
                data[f"thing_{c}_{t['id']}_v"], data[f"thing_{c}_{t['id']}_f"] = got
                t["faces"] = len(got[1])
                for i, mask in t["frames"].items():
                    away = away.copy() if away is folk else away
                    away[i] |= mask
            plans[c] = [{a: b for a, b in t.items() if a != "frames"} for t in plan]
            made = [t for t in plan if t["importance"] < 3]
            print(f"cut {c}: plan: " + ", ".join(f"{t['id']} ({t['importance']}, {t['faces']} faces)" for t in made), flush=True)
        out, took = auto_set.build(z, m.src_uv, away, sky, cams, f, (W, H))
        for j, (V, Q, U) in enumerate(out):
            data[f"auto_{c}_{j:02d}_v"], data[f"auto_{c}_{j:02d}_f"], data[f"auto_{c}_{j:02d}_u"] = V, Q, U
            data[f"auto_{c}_{j:02d}_k"] = kind[took[j]]
        print(f"cut {c}: {len(out)} background surfaces, {sum(len(o[1]) for o in out)} faces", flush=True)
    book.write_text(json.dumps(plans, indent=1, ensure_ascii=False), encoding="utf-8")
    data["auto_light"] = np.mean(light, 0)
    np.savez_compressed(stage, **data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
