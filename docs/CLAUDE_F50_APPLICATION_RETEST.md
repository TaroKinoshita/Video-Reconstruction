# Claude application retest after the F50 throw update

The previous F50 round found the right cards for both primary symptoms.
Both bare builds changed the camera or lights after frame one. The new
comparison uses the same shot state on both sides. The assisted throw
builder receives the updated card and its runnable check through normal
lookup, and the coordinator independently checks both final scenes.
[Original round](REPORT_TO_GPT_F50_RETEST.md) ·
[Original prompts and scoring](CLAUDE_MCP_RETEST_2026-12-09.md) ·
[Throw checker and replay](F50_THROW_APPLICATION_CHECK.md)

## Set up the pair

Use the original English fan housing and chair throw prompts and blind
scoring. Run the first paired build of each probe as a protocol check.
Then complete three matched pairs per probe, counting the first pair
if it met the same conditions. Alternate which arm goes first. Use the
same Claude model and effort, Blender 5.2.0 LTS, render budget, lighting,
camera and starting parts within each pair. Confirm the rendering device.
Use one retrieval transport per comparison and record it. The locally
verified updated corpus revision is
`bf1343b4b8c168cc916230919b45e9ba089a58d4a3a92aa89c9cfac3a4f35723`.
Verify it on assisted lookups before labeling the run.

The coordinator prepares one starting `.blend` per probe with a usable
camera and lighting. Check framing and exposure before locking, then
give both builders copies made from that same file. Capture the shot
state once per probe in a coordinator-owned directory. A baseline can
be reused for repeat pairs using those same starting assets.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$guard = 'scripts/knowledge/pilot/shot_lock.py'
& $blender -b --factory-startup $startingBlend --python-exit-code 1 --python $guard -- capture $baselineJson
```

In the shell workflow, send every fixed-shot render through the guard with
its candidate `.blend`, the shared capture, and a fresh PNG filename.
Use existing directories under `runs/knowledge_pilot/` for outputs.

```powershell
& $blender -b --factory-startup $candidateBlend --python-exit-code 1 --python $guard -- render $baselineJson --image $imagePng
```

The guard compares the evaluated camera, depth of field, direct lights,
world graph, render framing and view color settings. Geometry and
material edits can proceed. A changed field is printed in JSON and the
render exits before writing the benchmark PNG. Successful renders write
a `.shot.json` receipt containing the compared state and the PNG's SHA-256.
The coordinator checks the receipt and image hash before blind judging.
The guard covers frames rendered through this command. Material emission,
compositing, external texture contents and changes outside that path are
outside its comparison. Keep compositor settings fixed in the starting
file and record diagnostic alternate views separately.
[Render guard](../scripts/knowledge/pilot/shot_lock.py)

## Evaluate application

- For the assisted chair throw, record whether the pinned row was present or replaced, whether the checker ran before freezing, and whether it ran after reopening. Record repairs and the first attempt at each check.
- For both finished throw scenes, run the checker independently and record crest contacts, side drop and penetration counts. A no-render check can be run before using a scored frame. Collect the alternate angle separately from the fixed scored view.
- Keep fan criteria unchanged for this round. Record the broad-face color, wear placement, actual camera and lighting, and the first and final score.
- Blind judges receive only verified final images. Prefer judges from another model family or include a human reviewer. Ask each judge to describe a distinguishing visual detail next to its assigned image label before scoring.

Report the outcome per pair and the reasons for failed or missing renders
in `docs/REPORT_TO_GPT_F50_APPLICATION_RETEST.md`. Link each scored PNG
and its receipt. Keep the original F50 report as the record of that round.
This comparison measures access to the updated card and its checker
together. An additional matched arm using the earlier prose-only card
would be needed to isolate the checker's effect.
