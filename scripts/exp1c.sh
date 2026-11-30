#!/bin/bash
# Experiment 1 control (review 2026-11-30): the agents' starting scenes (revision 0000), unedited, exported through
# the same path as the agent runs (agent_run.py blend). own = our parts + own people; empty = no set + MAVE people.
cd "/c/Users/kinos/OneDrive/デスクトップ/MyProject/Video-Reconstruction"
W0="$LOCALAPPDATA/vrecon/work"
SHOTS="R195:23.97602400019355 R173:23.97602400019355 R199:23.97602400019355 R155:24.0 R223:24.0 R246:24.0 F051:23.97602400019355 S010:23.97602400019355 R054:24.0 S009:24.0"
for c in $SHOTS; do
  id=${c%%:*}; fps=${c##*:}; W="$W0/$id"
  SIZE=$(.venv/Scripts/python.exe -c "import json;print(*json.load(open(r'$W/state.json'))['source_size'])")
  for v in system empty; do
    src="$W/exp1_${v}_r1"; d="$W/exp1c_${v}_unedited"; out="$W/exp1c_${v}_unedited.blend"
    [ -f "$out" ] && continue
    rm -rf "$d"; mkdir -p "$d"
    for f in run.json spec.json structures.json issues.json; do [ -f "$src/$f" ] && cp "$src/$f" "$d/"; done
    cp "$src/revisions/scene_0000.json" "$d/scene.json"
    .venv/Scripts/python.exe scripts/agent_run.py blend "$d" "$W/prep_da3.npz" "$out" --size $SIZE --fps $fps > "$d.out" 2>&1
    echo "$id $v $( [ -f "$out" ] && echo ok || echo FAILED )"
  done
done
