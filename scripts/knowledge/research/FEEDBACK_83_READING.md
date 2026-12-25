# Blender 5.2 manual close reading, batch 83

Reviewed on 2026-12-14 JST. The remaining 32 Physics articles and 45 distinct supplied figures complete the 120-article chapter. See the [article findings](feedback_83_readings.json) and [figure manifest](evidence/feedback_83_figures_5_2_0.json).

## Dynamic Paint

- Choose Canvas format based on consumption. Vertex uses mesh density and a point cache. Image Sequences use UV layout and file resolution. A Paint surface can store wetness as a shader mask, and Weight output is available in Vertex format.
- Choose Brush source based on contact geometry. Mesh Volume affects the interior, Proximity measures surface distance, and Object Center is cheaper when a spherical influence suffices. The images distinguish projected proximity, negated volume and particle brush falloff.
- Brush alpha can build up over successive frames. Absolute Alpha caps that buildup. Use extra substeps for a fast brush and confirm the named paintmap, wetmap or weight output exists before connecting materials or modifiers.

## Particles and existing hair assets

- Confirm which mesh geometry emits particles. Volume needs a manifold source and Use Modifier Stack follows upstream evaluated geometry. A difference between render and viewport modifiers can change placement.
- Set launch velocity and orientation separately. Normal-Tangent also follows the active UV direction. Keyed motion needs at least two systems, and target time is offset by emission start.
- Parent and child counts serve different roles. Evaluate children separately in viewport and render. For legacy hair collision, check collection membership, Collision physics and solver quality.
- The [Curves (New) review](FEEDBACK_79_READING.md) covers the object type recommended by the manual for new hair. The legacy Particle Edit article flags cached cloth editing as broken. The emitter Render article lists engine restrictions that should be verified before relying on a visualization type.

Evidence comes from the manual and its supplied examples.
