#!/bin/bash
# scores staged scenes (<P>_methods/<method>/<shot>/scene.blend) and writes <P>_table.md; P = exp1 (default), exp2, ...
P=${1:-exp1}
W="$(cygpath -u "$LOCALAPPDATA")/vrecon/work"; LOG="$W/$P.log"
REPO="/c/Users/kinos/OneDrive/デスクトップ/MyProject/Video-Reconstruction"
SHOTS="R195 R173 R199 R155 R223 R246 F051 S010 R054 S009"
M="$W/${P}_methods"
# MAVE's evaluator reads GT with cv2 (no non-ASCII paths): go through the ASCII junction vrecon/mave_repo
J="$(cygpath -u "$LOCALAPPDATA")/vrecon/mave_repo"; JW="$(cygpath -w "$J")"
export BLENDER="C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" MAVE_GT="$JW\benchmark\mavebench" MAVE_FILM="$JW\benchmark\film"
args=""; for d in "$M"/*; do args="$args --method $(basename $d)=$(cygpath -w $d)"; done
cd "$J/code/eval"
PYTHONUTF8=1 /c/Users/kinos/AppData/Local/Programs/Python/Python311/python.exe evaluate.py $args --clips $SHOTS --out "$(cygpath -w $W/${P}_eval)" --no-baseline --jobs 2 > "$W/${P}_eval.log" 2>&1 \
  && echo "$(date '+%m-%d %H:%M') SCORED -> ${P}_table.md" >> "$LOG" || { echo "$(date '+%m-%d %H:%M') SCORING FAILED (${P}_eval.log)" >> "$LOG"; exit 1; }
cd "$REPO"; PYTHONUTF8=1 .venv/Scripts/python.exe scripts/exp1_table.py "$W/${P}_eval/summary.json" > "$W/${P}_table.md" 2>&1
