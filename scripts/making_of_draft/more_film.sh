#!/bin/bash
# the film pictures that belong to more_all.sh (same frame numbers), from the largest copies
W="$(cygpath -m "$LOCALAPPDATA")/vrecon/work"; O=runs/making_of_draft/more; R=$(cygpath -m "$PWD")
one(){ n=$1; a=$2; b=$3; shift 3; mkdir -p $O/${n}_film; : > $O/${n}_film.txt; for f in "$@"; do echo "file '$f'" >> $O/${n}_film.txt; done
 ffmpeg -y -v error -f concat -safe 0 -i $O/${n}_film.txt -vf "select=between(n\,$((a-1))\,$((b-1)))" -fps_mode passthrough -start_number $a -q:v 2 $O/${n}_film/f%04d.jpg; echo "$n $(ls $O/${n}_film | wc -l)"; }
one F062 5 181 "$W/F062/F062_shot00.mp4" & one F076 48 200 "$W/st_F076/F076_shot00.mp4" & one F012 84 213 "$W/st_F012/F012_shot00.mp4" & one S056 96 213 "$W/st_S056/S056_shot00.mp4" &
one A 134 251 "$R"/runs/movie/A_pipe/A_shot0{0,1,2,3,4,5,6,7}.mp4 & one B 187 304 $(ls "$W"/B_set/B_shot??.mp4) & wait
