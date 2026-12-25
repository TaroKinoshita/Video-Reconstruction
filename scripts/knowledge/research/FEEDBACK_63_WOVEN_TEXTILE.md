# Woven textile at a fixed shot scale

A 0.57 × 0.43 m swatch was framed at 640 × 480 with a fixed orthographic
camera and neutral interior lighting. The fixture uses rest UVs that
represent metres. A broad stripe and weaker cross stripe carry colour.
The height field combines two ridge trains whose relative heights
alternate at the crossings.

The three renders hold geometry, framing, exposure and lighting fixed.
The muted flat control compresses the colour contrast. The contrast flat
control restores the bands and keeps the yarn tint while leaving bump
disabled. The final image adds the bump. At output size, broad-band colour
makes the most visible difference. Yarn relief is subtle, and easier to
see at native pixel size along lit folds. The render is a diagnostic
swatch. Fringe, temporal shimmer and a chair-shot quality gain remain
unmeasured.

The later chair-shot comparison holds the broad pattern fixed and varies only
the height input. The weave is faintly visible in enlarged crops, while the
whole frame changes little at 640 × 480. [GPT chair validation](../../../docs/GPT_WOVEN_MATERIAL_VALIDATION_2026-12-14.md)

[Comparison](../../../runs/knowledge_pilot/feedback_63/woven_comparison.png) ·
[Fixture source](../../../src/vrecon/scene/manual_woven_textile.py) ·
[Evidence](evidence/feedback_63_woven_textile.json)
