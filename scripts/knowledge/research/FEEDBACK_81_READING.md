# Blender 5.2 manual close reading, batch 81

Reviewed on 2026-12-14 JST. Thirty-seven articles and 27 distinct supplied figures complete the Forces and Rigid Body sections and cover the Physics overview and Simulation Nodes. See the [article findings](feedback_81_readings.json) and [figure manifest](evidence/feedback_81_figures_5_2_0.json).

## Force fields and cloth response

- Verify the local axis, receiving system's Field Weights and cache after changes. Wind points along local Z, Vortex turns around Z, and radial Force acts relative to the origin. Wind Factor at one removes the tangential contribution on a surface.
- Use Drag to damp motion and Turbulence for spatially varying noise. Fluid Flow samples the specified smoke domain. Curve Guide follows a path over particle lifetime, while the snapshot warns that its Kink controls are broken despite the supplied example.
- The manual uses older layer terminology in the common force and Curve Guide pages. Verify filtering in the target runtime when reproducing a scene with collection or view-layer restrictions.

## Rigid bodies and constraints

- A Hinge uses host-local Z and an angular Motor uses host-local X. Their world-space axes must agree when driving the same joint. A Slider moves only on local X, and a Piston can also rotate around it.
- Enable Animated for a keyed Passive collider so that its simulation position follows the visible object. Check scale, collision shape and timestep when small or fast bodies pass through each other. Increase solver iterations for weak joints or unstable stacks.
- Verify body and constraint collections before baking. Preserve the distinction between substeps, solver iterations and playback speed. An object's collision interaction with other simulation systems requires the Collision Modifier.

## Simulation caches

Geometry Nodes Simulation Zones reuse frame state. The supplied timeline shows cached frames and the bake panel shows the cache controls. Disk baking writes simulation data for out-of-order rendering and applies to all simulation modifiers on the selected objects.

Evidence comes from the manual and its supplied examples.
