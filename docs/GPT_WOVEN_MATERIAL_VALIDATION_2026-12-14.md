# GPT validation of woven material on the Probe B chair

The broad pattern carried the cloth's appearance at 640 × 480. With that pattern held fixed, the woven height field produced faint directional detail in enlarged crops. It made little visible difference to the whole frame in this shot. This was a GPT-directed Blender material comparison on a finished chair scene.

## What changed

The English symptom query `woven throw fabric looks flat weave not visible` returned `woven_textile_appearance` first. The three Cycles CPU renders shared the same saved cloth pose, metre-calibrated rest UVs, broad palette, stripe widths, camera, lights, exposure, seed, and 32 samples. This test removed the original recipe's fine yarn tint from all variants to isolate how height affects the image.

| Variant | Height input | Mean absolute luma difference vs. pattern only |
|---|---|---|
| Pattern only | Bump strength zero | Reference |
| Noise bump | 2D Noise at approximately one repeat unit per 5.6 mm | 0.31 top, 0.40 side |
| Warp and weft bump | Alternating weave height at 5.6 mm pitch | 0.61 top, 0.70 side |

Values use display luma on a 0–255 scale for two selected cloth crops. The noise and weave bumps used the same nominal strength and distance. Their height distributions and slopes differ, so this is not an amplitude-matched model of fibre scatter. The pixel differences measure a change in the image. No blind preference scores were collected.

The saved comparison scene reopened with all three editable materials. The cloth pose hash matched throughout, and the existing checker passed with five crest contacts, drops on both sides, and no vertices detected inside the checked colliders.

## Application

When a throw looks flat at delivery size, check broad colour contrast and pattern scale first. With the broad pattern held fixed, tune fine relief only if it reads in the intended camera. Review close-ups separately if the shot calls for them. The 5.6 mm pitch and 640 × 480 framing are specific to this example. This comparison evaluates a supplied technique and its visual effect, and does not measure a gain in GPT or Claude builder performance from MCP access.

[Comparison](../runs/knowledge_pilot/gpt_woven_validation_2026_12_14/comparison.png) · [Editable scene](../runs/knowledge_pilot/gpt_woven_validation_2026_12_14/material_comparison.blend) · [Measurements](../scripts/knowledge/research/evidence/gpt_woven_material_validation_2026_12_14.json)
