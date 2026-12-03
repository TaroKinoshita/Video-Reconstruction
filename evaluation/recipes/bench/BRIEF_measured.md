MEASURED for you and already in the scene: the camera (moving as in the film) and the people as animated bodies, floor at z = 0.
Do not move them. `h.d` (npz) has `cam_0` [frames,4,4] (Blender camera matrices), `pts_0`/`col_0` (the still surroundings as
points, same axes: use them for positions and sizes), `kp_<id>` / `body_<id>_t` (70 keypoints per sample; 9/10 hips, 13/14 ankles,
41/62 right/left wrist). You can load `stage.npz` in your folder after the first render, or make it with
`PYTHONUTF8=1 .venv/Scripts/python.exe scripts/stage_prep.py <work>/shots.npz <your folder>/place.json <work>/body_ x <your folder>/stage.npz`
(<work> is in info.json; that folder's shots.npz and masks may be read).
`place.json` (in your folder, edit it): per person "top","legs","shoes","skin","hair" colours (linear rgb), "boots","belt" colours,
"glasses": true, "jacket": true with "coat_colour", "shirt"/"tie" colours (suit). One person may be tracked under two labels: drop
the doubles from "people" of the cut. "airborne": true in the cut when the people do not stand on the z = 0 floor.
Props in hands: `h.in_hand(ob, 0, "r" or "l", pid="0" / "0p1" ..)` (ob's +y points ahead).
`"coat": 1.2` hangs a long cloth (metres) from the waist, simulated: robes, skirts, coats; takes some minutes the first time.
