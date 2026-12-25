# bash scripts/dance/suit_view.sh CLOTH.npz OUT.jpg COLS DEG FRAME ...
C=$1; O=$2; N=$3; S=$4; shift 4
.venv/Scripts/python.exe -X utf8 scripts/dance/suit_view.py $C "$@" --side $S 2>&1 | grep -E "Error|line "
E=$(for f in "$@"; do printf "eq(n\\\\,%d)+" $((f-1)); done); rm -f runs/dance/pv_suit/f*.jpg
[ "$S" = 0 ] && ffmpeg -y -v error -i "$LOCALAPPDATA/vrecon/work/F062/F062_shot00.mp4" -vf "select=${E%+}" -fps_mode passthrough -q:v 3 runs/dance/pv_suit/f%03d.jpg
../Film_rebuild/.venv/Scripts/python.exe -B - $O $N $S "$@" <<'P'
import sys, os
from PIL import Image, ImageDraw
o, n, side, *f = sys.argv[1:]; n = int(n); b = list(map(int, open("runs/dance/pv_suit/box.txt").read().split())); I = []; order = sorted(map(int, f))
for i, q in enumerate(f):
    if side == "0": I.append(Image.open(f"runs/dance/pv_suit/f{order.index(int(q)) + 1:03d}.jpg").crop((b[i], 0, b[i] + 600, 934)))
    I.append(Image.open(f"runs/dance/pv_suit/v{i:03d}.jpg").crop((b[i], 0, b[i] + 600, 934))); ImageDraw.Draw(I[-1]).text((8, 6), q, fill="yellow", font_size=34)
w, h = 450, 700; S = Image.new("RGB", (n * w, -(-len(I) // n) * h)); [S.paste(p.resize((w, h)), (i % n * w, i // n * h)) for i, p in enumerate(I)]; S.save(o, quality=86)
P
