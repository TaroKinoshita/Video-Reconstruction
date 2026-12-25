#!/bin/bash
# all six other scenes at 1280 wide, one Blender at a time; goes on where it stopped. Usage: more_all.sh [NAME ...]
BL="/c/Program Files/Blender Foundation/Blender 4.5/blender.exe"; R=$(cygpath -m "$PWD"); O="$R/runs/making_of_draft/more"
one(){ mkdir -p "$O/$1"; "$BL" -b "$R/$2" -P scripts/making_of_draft/more3d.py -- "$O/$1" $3 $4 > "$O/$1.log" 2>&1; echo "$1 $(ls "$O/$1" | wc -l) of $(($4-$3+1))"; }
for n in ${@:-B A F012 S056 F076 F062}; do case $n in
 F062) one F062 runs/auto/F062/scene.blend 5 181;; F076) one F076 runs/bench/F076/measured/scene_steady.blend 48 200;;
 F012) one F012 runs/bench/F012/measured/scene_steady.blend 84 213;; S056) one S056 runs/bench/S056/measured/scene_steady.blend 96 213;;
 A) one A runs/movie/stageA/scene.blend 134 251;; B) one B runs/movie/stageB/scene.blend 187 304;; esac; done
