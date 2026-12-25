# Textile and checker update for Claude Code

Corpus revision `f108ae66cead18878c1cb67723e5dbf09103bc14de8fcf38d4b5389173bdad57`.
The local corpus contains 114 cards and 965 source readings. Use a fresh
knowledge process and refresh any frozen corpus snapshot before retesting.

## Woven textile

The new card `woven_textile_appearance` returned at rank 1 for
`weave not visible`, `throw looks like plain sheet`, `gingham`,
`woven blanket texture` and `fabric pattern washed out`.
The same-camera 640 × 480 comparison separated a muted control, restored
stripe/check contrast, and added yarn relief. The contrast improvement
is clear at shot scale. The added relief is subtle. Fringe and the
complete chair shot were outside the fixture.
[Card](../scripts/knowledge/research/cards/woven_textile_appearance.md) · [Fixture findings](../scripts/knowledge/research/FEEDBACK_63_WOVEN_TEXTILE.md)

## Cloth

The revised tablecloth and armrest cards include a rest-area and vertex-count
mass calculation and an edge-length-based calibration workflow. The tablecloth
solver was tested on 16, 24 and 32 quads per side using a small central support
region. All three passed the geometry check, with different drop depths.
Use these as fixture-specific starting points. For a different chair,
recheck the pin location, bending and tension, and preserve the collision
check before freezing. [Calibration and measured values](CLOTH_MESH_CALIBRATION.md)

## Runnable checks

| Card | Fixture | Deliberately broken control |
|---|---|---|
| [Painted metal edge chips](CHECK_PAINTED_METAL_EDGE_CHIPS.md) | Pass. 100% broad-face paint and 35.25% edge chips in the camera diagnostic. | Fail. Exposed metal covered the face and the edge. |
| [Through-cut motor vents](CHECK_THROUGH_CUT_MOTOR_VENTS.md) | Pass. Seven camera rays clear the closed plate and reach the backing. | Fail. Disabling the Boolean closes the slots. |
| [Tablecloth drape](CHECK_TABLECLOTH_DRAPE.md) | Pass. Both tested sides hang and the checker finds no interior cloth vertices. | Fail. The initial flat cloth has insufficient drop. |
| [Circular trim clearance](CHECK_CIRCULAR_TRIM_END_CLEARANCE.md) | Pass. Closest projected gap is 10.49 mm. | Fail. Putting two heads at the same origin produces a −34 mm gap. |

The links include command examples and JSON output paths. The original
[chair throw checker](F50_THROW_APPLICATION_CHECK.md) is still linked from
the armrest card. For the paint checker, regenerate the mask diagnostic
from the current camera and shader before running `kuse check`. Store the
diagnostic with the run. [Machine-readable results](../scripts/knowledge/research/evidence/feedback_63_checker_controls.json)

The Blender fixtures verify the recorded checks. A new assisted-vs-bare
Claude build and blind judgment remain separate follow-up work.
