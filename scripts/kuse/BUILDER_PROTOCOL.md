# Builder protocol (both arms), with the card-use rules for the assisted arm

Paste this into every builder prompt after the probe brief. Replace OUT, REPO and the snapshot path.

## Both arms

1. Build the shot with bpy scripts:
   `blender -b --factory-startup [OUT/scene.blend] --python OUT/stepN.py`
2. **Before frame 1**, save the scene and run the shot preflight. It does not count as a frame.
   `blender -b --factory-startup OUT/scene.blend --python REPO/src/vrecon/scene/shot_check.py -- --target OBJ [--target OBJ] --output OUT/shot_check.json`
   - Fix every warning first: framing that crops the object or fills more than 65 % of the frame, exposure, clipping, washed-out colour.
   - Run the preflight again, then render frame 1.
3. Frame 1 is the first full render, whatever it shows.
   - Dump the camera and lights right after it with `camlights.py` to `OUT/camlights_frame1.json`.
   - Camera, lens, lights, world and view transform are frozen from then on.
   - There are at most 4 full frames, and each frame file is written once.
4. Before the final frame, reopen the saved scene and record what is there in `OUT/notes.md`.

## Assisted arm only: using a card

Use the `kuse.py` commands, run from REPO with `VRECON_KNOWLEDGE_SNAPSHOT=SNAPSHOT`:

1. `kuse.py search "the visible fault in plain words"`. You get at most two searches.
2. `kuse.py brief CARD --out OUT`. Read the whole brief. It contains:
   - the card;
   - its REQUIRED steps;
   - the documents it links to;
   - the runnable checker, if the card has one.
3. Close every step with `kuse.py mark OUT CARD Sn done|replaced|na "how or why"`.
   - A REQUIRED step cannot be `na`.
   - If the brief seems to conflict with a required step, look for a way to satisfy both. Example: a pin used only during the simulation, then frozen, leaves a throw that "rests freely".
   - If you replace a step, say with what. The card's checker must pass after the change.
   - Every step that uses numbers must say `--value-from-card` or `--value-own`.
   - Card numbers come from the card's own fixture. Try them on a small probe render before a full frame.
4. If the brief lists a checker, run it on the saved scene with `kuse.py check OUT CARD -- ARGS`. Fix failures, then save and check again.
5. Before the final frame, `kuse.py gate OUT` must pass. Record its output in `notes.md`.
   - If it cannot pass within the budget, say so plainly.
   - A gate failure is reported as such, not hidden.
