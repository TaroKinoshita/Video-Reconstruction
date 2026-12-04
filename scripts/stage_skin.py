"""Put the film's own colours on a finished scene: every part of the set, and the sky. Works for any clip, no settings.

  python scripts/stage_skin.py STAGE.npz SCENE.blend VIDEO_PREFIX OUT.blend [--movie DIR] [--frames 60]

VIDEO_PREFIX + "00.mp4", "00.masks.npz": the cuts and their people masks. Cuts whose camera was not measured are not used.
"""
import argparse
import json
import os
import subprocess
import sys
import zlib
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vrecon.control.core import read_video_rgb  # noqa: E402

BLENDER = os.environ.get("VRECON_BLENDER", r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe")
LOCAL = Path(os.environ["LOCALAPPDATA"]) / "vrecon"


def call(cmd, want):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env=dict(os.environ, PYTHONUTF8="1"), cwd=ROOT)
    log = r.stdout + r.stderr
    if not Path(want).exists():
        raise SystemExit(log[-2500:])
    return log


def read(p):
    return cv2.imdecode(np.fromfile(p, np.uint8), 1)[:, :, ::-1]


def settle(ours, film, ok, folk, off):
    """The film frame, bent by a few pixels so that it lies on our picture."""
    h, w = film.shape[:2]
    ours = cv2.resize(ours, (w, h), interpolation=cv2.INTER_AREA)

    def plain(x):  # light and dark from far around taken out
        g = cv2.cvtColor(x.copy(), cv2.COLOR_RGB2GRAY).astype(np.float32)
        m = cv2.GaussianBlur(g, (0, 0), w / 60)
        s = np.sqrt(cv2.GaussianBlur((g - m) ** 2, (0, 0), w / 60)) + 6
        return np.clip(128 + 45 * (g - m) / s, 0, 255).astype(np.uint8)

    a, b = plain(ours), plain(film)
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    u, back = dis.calc(a, b, None), dis.calc(b, a, None)
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    r = cv2.remap(back, gx + u[..., 0], gy + u[..., 1], cv2.INTER_LINEAR)
    n = np.linalg.norm(u, axis=2) * 1280 / w
    good = ((np.linalg.norm(u + r, axis=2) < 1.5 * w / 1280 + 0.5) & (n < 16)).astype(np.float32)
    off.append(float(np.median(n[good > 0])) if good.any() else 99.0)
    k = w / 320
    u = cv2.GaussianBlur(u * good[..., None], (0, 0), k) / (cv2.GaussianBlur(good, (0, 0), k)[..., None] + 0.05)
    mx, my = gx + u[..., 0], gy + u[..., 1]
    bent = cv2.remap(film, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    far = np.abs(cv2.GaussianBlur(bent, (0, 0), w / 160).astype(np.float32) - cv2.GaussianBlur(ours, (0, 0), w / 160)).mean(2)
    off[-1] = (off[-1], float(np.median(far[ok])) if ok.any() else 0.0)
    return (bent, cv2.remap(ok.astype(np.uint8), mx, my, cv2.INTER_NEAREST) > 0, cv2.remap(folk.astype(np.uint8), mx, my, cv2.INTER_NEAREST) > 0)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", type=Path)
    ap.add_argument("scene", type=Path)
    ap.add_argument("video")
    ap.add_argument("out", type=Path)
    ap.add_argument("--movie", type=Path)
    ap.add_argument("--turn", nargs="*", default=[], help="FRAME:DEGREES:DISTANCE, stills beside the film's camera (needs --movie)")
    ap.add_argument("--frames", type=int, default=60)
    ap.add_argument("--rounds", type=int, default=1, help="how often the film is laid on the painted scene and painted again")
    a = ap.parse_args()
    work = LOCAL / "work" / ("skin_" + str(zlib.crc32(str(a.out.resolve()).encode())))
    work.mkdir(parents=True, exist_ok=True)
    for f in ("dump.npz", "skins.json"):
        (work / f).unlink(missing_ok=True)
    d = np.load(a.stage)
    cuts = json.loads(str(d["info"]))["cuts"]
    first, n = {}, 1
    for c in sorted(cuts, key=int):
        first[c], n = n, n + cuts[c]["frames"]
    good = [c for c in first if f"pts_{c}" in d.files and Path(f"{a.video}{int(c):02d}.mp4").exists()]
    total = sum(cuts[c]["frames"] for c in good)
    pick = [(c, int(t)) for c in good for t in np.linspace(0, cuts[c]["frames"] - 1, max(5, round(a.frames * cuts[c]["frames"] / total))).round()]
    call([BLENDER, "-b", a.scene.resolve(), "-P", ROOT / "src/vrecon/scene/stage_skin.py", "--", "dump", work, *[first[c] + t for c, t in pick]],
         work / "dump.npz")
    rgb, ok, folk = [], [], []
    for c in good:
        v = read_video_rgb(f"{a.video}{int(c):02d}.mp4")
        m = Path(f"{a.video}{int(c):02d}.masks.npz")
        m = np.load(m)["masks"] if m.exists() else None
        more = Path(f"{a.video}{int(c):02d}.sem.npz")  # people nobody follows (far away, too many) are no background either
        if more.exists():
            more = np.load(more)
            me = next((int(k) for k, x in json.loads(str(more["id_map"])).items() if x == "obs_0"), -1)
            more = more["masks"] == me
        else:
            more = None
        for t in [t for k, t in pick if k == c]:
            im = v[min(t, len(v) - 1)]
            h, w = im.shape[:2]
            free, p = np.ones((h, w), bool), np.zeros((h, w), np.uint8)
            if m is not None:
                p = cv2.resize((m[min(t, len(m) - 1)] > 0).astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
                free = cv2.dilate(p, np.ones((2 * round(w / 120) + 1,) * 2, np.uint8)) == 0
            if more is not None:
                q = cv2.resize(more[min(t, len(more) - 1)].astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
                free &= cv2.dilate(q, np.ones((2 * round(w / 120) + 1,) * 2, np.uint8)) == 0
            b = round(w / 200)  # the rim of the picture is dark or soft
            free[:b], free[-b:], free[:, :b], free[:, -b:] = False, False, False, False
            rgb.append(im)
            ok.append(free)
            folk.append(cv2.erode(p, np.ones((2 * round(w / 640) + 1,) * 2, np.uint8)) > 0)
    frames = [first[c] + t for c, t in pick]
    z = np.load(work / "dump.npz")
    if "zp" in z.files:  # a person who stands elsewhere than in the film gets no colours from that frame
        hit = []
        for p, a0, b0 in zip(folk, z["z"], z["zp"]):
            o = cv2.resize((b0 < 0.995 * a0).astype(np.uint8), p.shape[::-1], interpolation=cv2.INTER_NEAREST) > 0
            hit.append((o & p).sum() / max((o | p).sum(), 1))
        need = min(0.55, float(np.median(hit)))
        folk = [p & (h >= need) for p, h in zip(folk, hit)]
        print(f"people: {sum(h >= need for h in hit)} of {len(hit)} frames used")
    for k in range(a.rounds + 1):
        x = [rgb, ok, folk]
        if k:  # the film's frames are laid on what they painted together, so that they agree to the pixel
            off = []
            x = [list(q) for q in zip(*(settle(read(work / f"r{f:04d}.png"), *q, off) for f, q in zip(frames, zip(rgb, ok, folk))))]
            px, tone = np.array(off).T
            good_ = (px <= max(4, np.median(px))) & (tone <= max(20, np.median(tone)))  # the others do not fit the scene
            x[1] = [o & g for o, g in zip(x[1], good_)]
            print(f"round {k}: film and scene {np.median(px):.1f} px apart (1280 wide), {good_.sum()} of {len(px)} frames used")
        np.savez(work / "film.npz", rgb=np.stack(x[0]), ok=np.stack(x[1]), folk=np.stack(x[2]))
        (work / "skins.json").unlink(missing_ok=True)
        log = call([LOCAL / "envs/match/Scripts/python.exe", "gpu/match/paint.py", work], work / "skins.json")
        if k < a.rounds:
            (work / f"r{frames[-1]:04d}.png").unlink(missing_ok=True)
            call([BLENDER, "-b", work / "mapped.blend", "-P", ROOT / "src/vrecon/scene/stage_skin.py", "--", "wear", work, work / "round.blend",
                  "--again", *frames], work / f"r{frames[-1]:04d}.png")
    print(log[-3000:])
    more = []
    if a.movie:
        a.movie.mkdir(parents=True, exist_ok=True)
        for f in a.movie.glob("f*.png"):
            f.unlink()
        more = ["--movie", a.movie.resolve()]
    if a.turn and a.movie:
        more += ["--turn", a.movie.resolve(), *a.turn]
    log = call([BLENDER, "-b", work / "mapped.blend", "-P", ROOT / "src/vrecon/scene/stage_skin.py", "--", "wear", work, a.out.resolve(), *more], a.out)
    print("\n".join(x for x in log.splitlines() if "painted" in x or "Error" in x))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
