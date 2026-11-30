#!/bin/bash
# stage the unedited control scenes and score them (exp1_score.sh exp1c)
W="$(cygpath -u "$LOCALAPPDATA")/vrecon/work"; M="$W/exp1c_methods"; rm -rf "$M"
for s in R195 R173 R199 R155 R223 R246 F051 S010 R054 S009; do
  for v in system empty; do
    f="$W/$s/exp1c_${v}_unedited.blend"; [ -f "$f" ] || continue
    m=b_unedited_$v; mkdir -p "$M/$m/$s"; cp "$f" "$M/$m/$s/scene.blend"
  done
done
bash "$W/exp1_score.sh" exp1c
