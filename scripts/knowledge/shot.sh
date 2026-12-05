#!/bin/bash
# shot.sh DIR : builds DIR/build.py in Blender and renders DIR/shot_N.jpg; 4 pictures at most, errors are free. One render at a time on this machine.
D="$(cd "$1" && pwd)"; T="$(cd "$(dirname "$0")" && pwd)"; n=$(ls "$D"/shot_*.jpg 2>/dev/null | wc -l)
[ $n -ge 4 ] && echo "all 4 pictures used" && exit 1
until mkdir "$T/lock" 2>/dev/null; do sleep 3; done; trap 'rmdir "$T/lock"' EXIT
timeout 420 "/c/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b --factory-startup -P "$(cygpath -m "$T/shot.py")" -- "$(cygpath -m "$D/build.py")" "$(cygpath -m "$D")/shot_$((n+1)).jpg" 2>&1 | grep -vE "^(Fra:|Blender|Saved| Time|$)" | tail -15
ls "$D"/shot_$((n+1)).jpg 2>/dev/null || echo "no picture (error above)"
