#!/bin/bash
# Experiment 2 (2026-11-30): experiment 1 again after the phase-1 fixes: sky check (sky_px in the evidence),
# person-hiding structures may be explained, furniture boxes ("prop") in our parts. Same shots, same DA3 run.
cd "/c/Users/kinos/OneDrive/デスクトップ/MyProject/Video-Reconstruction"
L="$LOCALAPPDATA/vrecon"; LOG="$L/work/exp2.log"
SHOTS="R195:23.97602400019355 R173:23.97602400019355 R199:23.97602400019355 R155:24.0 R223:24.0 R246:24.0 F051:23.97602400019355 S010:23.97602400019355 R054:24.0 S009:24.0"
agent() {  # shot fps mode people rep
  W="$L/work/$1"; n="exp2_$3_r$5"
  SIZE=$(.venv/Scripts/python.exe -c "import json;print(*json.load(open(r'$W/state.json'))['source_size'])" 2>/dev/null)
  for try in $(seq 1 30); do
    [ -f "$W/$n.blend" ] && return
    rm -rf "$W/$n"
    .venv/Scripts/python.exe scripts/agent_run.py init "$W/$n" "$W/evidence_da3_m2f.npz" "$W/people_$4_da3.npz" "$W/parts2_da3.npz" --video "$W/video.mp4" --mode $3 --fps $2 > /dev/null 2>&1
    PYTHONUTF8=1 .venv/Scripts/python.exe scripts/agent_run.py run "$W/$n" --model claude-sonnet-5-5 > "$W/$n.out" 2>&1
    if grep -q "usage limit" "$W/$n/agent_summary.json" 2>/dev/null; then
      echo "$(date '+%m-%d %H:%M') $1 $n usage limit, waiting 30 min" >> "$LOG"; sleep 1800; continue
    fi
    .venv/Scripts/python.exe scripts/agent_run.py blend "$W/$n" "$W/prep_da3.npz" "$W/$n.blend" --size $SIZE --fps $2 >> "$W/$n.out" 2>&1
    echo "$(date '+%m-%d %H:%M') $1 $n $(grep -o '"why": "[^"]*"' $W/$n/agent_summary.json) submitted=$(grep -o '"submitted": [a-z]*' $W/$n/agent_summary.json)" >> "$LOG"
  done
}
for c in $SHOTS; do
  id=${c%%:*}; fps=${c##*:}; W="$L/work/$id"; RC="$W/rc"
  SIZE=$(.venv/Scripts/python.exe -c "import json;print(*json.load(open(r'$W/state.json'))['source_size'])" 2>/dev/null)
  if [ ! -f "$RC/props.masks.npz" ]; then
    args=""; for s_ in table bench chair desk counter sofa bed cabinet shelf crate barrel car; do args="$args --set $s_=prop"; done
    PYTHONUTF8=1 "$L/envs/observe/Scripts/python.exe" gpu/observe/run_sam3.py "$RC/rc_frames.mp4" "$RC/props.masks.npz" --movers person --max-objects 4 $args > "$W/props.log" 2>&1
  fi
  if [ ! -f "$W/parts2_da3.npz" ]; then
    KF=$(.venv/Scripts/python.exe -c "import json;print(*json.load(open(r'$W/frames.json'))['keyframes'])")
    PYTHONUTF8=1 .venv/Scripts/python.exe scripts/v11_parts.py "$W/prep_da3.npz" "$RC/da3.npz" "$RC/frames.json" "$RC/rc_frames.mp4" "$W/parts2_da3.npz" --labels "$RC/sem.masks.npz=ground,trunk,beam,foliage,post" "$RC/props.masks.npz=prop" --people "$W/people.masks.npz" --keyframes $KF --ground-masks "$RC/sem.masks.npz" > "$W/parts2.log" 2>&1
  fi
  [ -f "$W/exp2_noagent.blend" ] || "/c/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b --factory-startup -P src/vrecon/scene/mave_blend.py -- "$W/prep_da3.npz" "$W/exp2_noagent.blend" --size $SIZE --fps $fps --people-anim "$W/people_own_da3.npz" --parts "$W/parts2_da3.npz" > "$W/exp2_noagent.out" 2>&1
  echo "$(date '+%m-%d %H:%M') $id measured props=$(grep -o '"props": [0-9]*' $W/parts2.log) noagent=$(ls $W/exp2_noagent.blend 2>/dev/null | wc -l)" >> "$LOG"
  ( for r in 1 2 3; do agent $id $fps system own $r & agent $id $fps empty mave $r & wait; done; echo "$(date '+%m-%d %H:%M') $id AGENTS DONE" >> "$LOG" ) &
done
wait
echo "$(date '+%m-%d %H:%M') ALL DONE" >> "$LOG"
# stage and score
M="$L/work/exp2_methods"; rm -rf "$M"
for c in $SHOTS; do id=${c%%:*}; for v in noagent system_r1 system_r2 system_r3 empty_r1 empty_r2 empty_r3; do
  f="$L/work/$id/exp2_$v.blend"; [ -f "$f" ] || continue
  case $v in noagent) m=b_noagent;; system*) m=b_agent_system_${v#system_};; empty*) m=b_agent_empty_${v#empty_};; esac
  mkdir -p "$M/$m/$id"; cp "$f" "$M/$m/$id/scene.blend"
done; done
bash "$L/work/exp1_score.sh" exp2
