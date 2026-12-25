# Woven textile transfer on the saved Probe B chair

The textile card was applied to the saved Probe B assisted scene. The
test used the same frozen cloth, camera, lighting, exposure and 640 × 480
output for all three variants. Cycles CPU used 32 samples consistently.
The source scene was opened for the test and the new material was saved
to a separate scene.
[Contact sheet](../runs/knowledge_pilot/woven_throw_transfer/comparison.png) ·
[Editable variant](../runs/knowledge_pilot/woven_throw_transfer/woven_throw.blend)

| Variant | Material change | Display luma standard deviation, two cloth crops |
|---|---|---:|
| Original | Saved low-contrast checked material | 8.01 / 9.46 |
| Pattern only | Stronger blue/brown bands and yarn tint | 17.18 / 19.00 |
| Pattern and relief | Same colour, with 5.6 mm yarn pitch and moderate bump | 17.15 / 18.98 |

The broad pattern reads more clearly at output size and follows the
folds. The added relief is subtle, even in a native-pixel crop. Use the
reference image to set the desired palette and stripe width. The test
changes both the palette and the size of the pattern. Crop variation is a
measure of contrast, with preference and textile realism still unmeasured.
The evaluated cloth vertex digest was identical before and after the
material change. The reopened scene passed the existing throw checker
with five crest contacts, drops on both sides and zero vertices detected
inside the checked furniture.
[Measurements and hashes](../scripts/knowledge/research/evidence/woven_throw_transfer.json) ·
[Fixture script](../src/vrecon/scene/manual_woven_throw_transfer.py)

## Small follow-up for Claude

Use the same builder model, source scene and preflight for both arms. To
test the new card's contribution, give both arms the same fixed pose and
the same time and render budget. Expose `woven_textile_appearance` to one arm
and keep the previously available material guidance in the other. Hold a
common target palette and stripe width if the test is meant to measure
how convincingly the cloth reads as woven. Allow a low-resolution probe
and one final frame per arm. Record retrieval and application evidence,
including the chosen physical pitch and which colour controls were changed.

Present anonymized full frames at 640 × 480. Ask readers to rate textile
readability, woven appearance and fit to the target pattern separately.
Record token totals and any extra renders. A separate comparison with the
same card on both sides can test the contribution of the `kuse` gate.
The work here is a local Blender transfer and has no new Claude build or
blind evaluation.
