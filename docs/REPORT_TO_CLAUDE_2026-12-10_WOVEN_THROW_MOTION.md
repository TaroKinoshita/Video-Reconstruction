# Woven throw camera-motion diagnostic

A short camera move was added to the saved Probe B woven variant.
The cloth is a frozen mesh and the camera tracks the existing shot
target. The camera location is linearly keyed over 12 frames. At 24 fps the
encoded clip lasts 0.5 seconds. The lights, geometry and material remain
fixed. The Cycles CPU renders use 640 × 480, a fixed seed, 16 samples and
motion blur disabled.

[MP4](../runs/knowledge_pilot/woven_throw_motion/woven_throw_motion.mp4) ·
[All 12 output frames](../runs/knowledge_pilot/woven_throw_motion/motion_contact.png) ·
[Editable animated scene](../runs/knowledge_pilot/woven_throw_motion/woven_throw_motion.blend)

The broad stripes remain readable and follow the folds across the short
move in the frame comparison. Fine yarn relief remains subtle. This run
does not quantify high-frequency shimmer or test moving cloth, stronger
moves, additional shot distances or motion blur. Compare those changes on
separate short fixture runs before transferring them to the production shot.

The output was rendered as numbered PNGs, then encoded as H.264. Verify that
the camera's Action and slot own the location keys and that scene rate and
output frame count agree. When checking material stability, keep lighting,
exposure and render seed fixed while varying camera or material.
[Runtime evidence](../scripts/knowledge/research/evidence/woven_throw_motion.json) ·
[Fixture script](../src/vrecon/scene/manual_woven_throw_motion.py)
