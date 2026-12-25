"""The rendered frames as movies: render_movie.py DIR OUT   (any python; ffmpeg) -> runs/dance/OUT.mp4 and runs/dance/OUT_side.mp4 (film | render)"""
import os, subprocess, sys
from pathlib import Path
D = Path("runs/dance").resolve(); d, out = sys.argv[1:3]; miss = [f for f in range(1, 297) if not (D / d / f"{f:04d}.png").exists()]
if miss: print("MOVIE frames missing:", len(miss), miss[:12]); sys.exit(1) if "--partial" not in sys.argv else None
film = Path(os.environ["LOCALAPPDATA"]) / "vrecon/work/F062/F062_shot00.mp4"; n = 296 if not miss else next(f for f in range(1, 298) if f in miss) - 1
E = ["-frames:v", str(n), "-an", "-c:v", "libx264", "-crf", "15", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]; R = ["-framerate", "24000/1001", "-i", f"{d}/%04d.png"]; run = lambda *c: subprocess.run(["ffmpeg", "-y", "-v", "error", *c], cwd=D, check=True)
run(*R, "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2,setsar=1", *E, f"{out}.mp4")
run("-i", str(film), *R, "-filter_complex", "[0:v]setpts=N/(24000/1001)/TB,scale=1280:934,setsar=1[a];[1:v]setpts=N/(24000/1001)/TB,scale=1280:934,setsar=1[b];[a][b]hstack,settb=1001/24000,setpts=N[o]", "-map", "[o]", "-r", "24000/1001", "-map_metadata", "-1", "-write_tmcd", "0", *E, f"{out}_side.mp4")
for f in (f"{out}.mp4", f"{out}_side.mp4"): print("MOVIE", f, subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries", "stream=codec_type,width,height,nb_read_frames,r_frame_rate", "-of", "csv=p=0", f], cwd=D, capture_output=True, text=True, encoding="utf-8").stdout.strip())
