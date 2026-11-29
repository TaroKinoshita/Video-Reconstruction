"""Add sky_px to an existing evidence file from Mask2Former masks with a sky label (run_mask2former.py), without
rebuilding the rest (the points, cameras and depths stay as they are).

    python scripts/add_sky.py EVIDENCE.npz M2F.masks.npz
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vrecon.agent.evidence import sky_pixels  # noqa: E402


def main() -> int:
    ev_path, m_path = Path(sys.argv[1]), Path(sys.argv[2])
    ev = dict(np.load(ev_path))
    sd = np.load(m_path)
    names = json.loads(str(sd["id_map"]))
    K, h, w = ev["depth"].shape
    masks = sd["masks"]
    if len(masks) != K:
        raise SystemExit(f"{len(masks)} label frames, {K} keyframes")
    sky = sky_pixels(masks, names, (h, w))
    if sky is None:
        raise SystemExit("no sky label in the masks")
    ev["sky_px"] = sky
    np.savez_compressed(ev_path, **ev)
    print(json.dumps({"evidence": str(ev_path), "sky_share": round(float(sky.mean()), 3)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
