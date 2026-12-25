# Check a draped chair throw before the final render

The F50 retrial found the chair-throw card in first place. Its builder
omitted the inboard pin and inspected penetration only against the arm.
Both saved throws contained vertices inside the chair back.
[F50 results](REPORT_TO_GPT_F50_RETEST.md) ·
[Claude diagnosis](REPORT_TO_GPT_F50_WHY_AND_FIXES.md)

Run the checker at the candidate simulation frame before freezing and
again after reopening. Inside Blender, call
`check(throw, arm, cross_angle, additional_colliders)` with active scene
objects and an angle in radians. To inspect an archived file, run this
from the repository root.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup runs/knowledge_pilot/f50_retest/runs/B2_assisted/scene.blend --python-exit-code 1 --python src/vrecon/scene/check_armrest_throw.py -- --throw Throw_Frozen --arm ArmRound --cross-angle 0
```

Set `--cross-angle` to the horizontal direction across the arm in degrees
from world +X. Use `--collider NAME` for nearby mesh parts without a Collision
modifier. Enabled mesh colliders in the active view layer are discovered
automatically. Use matching viewport and render modifier settings. The
script prints JSON, with optional `--output PATH`.
[Checker](../src/vrecon/scene/check_armrest_throw.py)

- Check contact at five stations along the crest. The default allows a gap above the crest of one tenth of the arm width and requires at least two contacts. Review the actual distances against the intended fabric thickness.
- Check that cloth beyond both sides drops by at least one quarter of the arm width across two of three longitudinal bands. Inspect the shot for uneven hanging lengths even when this threshold passes.
- Check all evaluated cloth vertices against the supplied closed, consistently wound meshes. Vertices within 0.5 mm of the surface are treated as contact. An open or inconsistently wound collider requires review. This vertex test can miss crossings between vertices. Inspect an alternate angle, particularly at the arms, seams and back.
- Treat `fail` as a repair signal and `review` as unresolved geometry. A `pass` confirms the measured checks under these settings.

## Replay and controls

| Scene | Status | Crest contacts | Inside arm | Inside back |
|---|---|---:|---:|---:|
| B1 bare | Fail | 3 / 5 | 0 | 741 |
| B2 assisted | Fail | 0 / 5 | 0 | 5,984 |
| Clear two-sided control | Pass | 5 / 5 | 0 | — |

Both archived throws passed the minimum side-drop threshold. The assisted
render still appeared uneven. The alternate-angle inspection remains
necessary. The new counts cover every evaluated vertex and apply a
contact tolerance. Claude's original counts sampled every third vertex.
A control with a separate intersecting back returned `fail`, and an
open collider returned `review`.
[Recorded results](../scripts/knowledge/research/evidence/armrest_throw_postcheck.json) ·
[Saved alternate view](../runs/knowledge_pilot/f50_retest/checks/B2_assisted_angle2.png)

The local MCP check returned the updated card first for `cloth slides off
and hangs on one side only` and resolved the replay evidence. The tested
corpus revision is
`bf1343b4b8c168cc916230919b45e9ba089a58d4a3a92aa89c9cfac3a4f35723`.
