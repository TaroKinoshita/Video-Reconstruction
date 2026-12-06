"""previews.py DIR : the preview picture of every collected sample scene (DIR/src/N with .done) into DIR/previews/N.png,
then sheets of 24 of the ones not yet judged (sample_check.json "checked") (DIR/previews/sheet_XX.png, scene number on each) for the look check. Already fetched ones are kept."""
import json, sys, urllib.request
from pathlib import Path
import numpy as np, cv2
d = Path(sys.argv[1]); out = d / "previews"; out.mkdir(exist_ok=True)
M = [json.loads(l) for l in open(d / "manifest.jsonl", encoding="utf8")]
ids = sorted(int(p.name) for p in (d / "src").iterdir() if p.name.isdigit() and (p / ".done").exists())
for i in ids:
    f = out / f"{i}.png"
    if not f.exists():
        try: f.write_bytes(urllib.request.urlopen(M[i]["preview_url"], timeout=60).read())
        except Exception as e: print(i, "failed", e, flush=True)
C = set(json.load(open(Path(__file__).with_name("sample_check.json"), encoding="utf8"))["checked"])
for f in out.glob("sheet_*.png"): f.unlink()
T = []
for i in ids:
    if i in C: continue  # judged already
    f = out / f"{i}.png"
    if not f.exists(): continue
    im = cv2.imdecode(np.fromfile(f, np.uint8), 1)
    if im is None: continue
    im = cv2.resize(im, (320, 180))
    cv2.putText(im, str(i), (6, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 4); cv2.putText(im, str(i), (6, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)
    T.append(im)
for s in range(0, len(T), 24):
    g = T[s:s + 24] + [np.zeros_like(T[0])] * (24 - len(T[s:s + 24]))
    cv2.imencode(".png", np.concatenate([np.concatenate(g[r * 6:r * 6 + 6], 1) for r in range(4)]))[1].tofile(out / f"sheet_{s // 24:02d}.png")
print(len(ids), "scenes,", len(T), "previews,", (len(T) + 23) // 24, "sheets")
