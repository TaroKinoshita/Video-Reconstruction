# Drivers, armature fundamentals and constraint evaluation

The review covers 29 Blender 5.2 articles and 51 distinct manual figures.
The [source notes](feedback_60_readings.json) preserve the findings by page.
The [figure audit](evidence/feedback_60_figures_5_2_0.json) records the source image hashes.

## Debugging sequence

1. **Driver output appears wrong.** Check the variable type, chosen space and
   units before editing the curve. Use a Transform Channel for evaluated motion
   and Single Property to read the underlying property. Sample a known input
   and compare the driven output to the value expected from the driver curve.
   The worked corrective shape shows a local rotation input and an alternative
   angular comparison to a target pose. Measure the input in radians.
2. **A rig poses but its mesh behaves differently.** Check the rest bones and
   roll, the selected pose controls, and the final bone transforms. Then check
   the Armature modifier and vertex groups. Reparenting with Automatic or
   Envelope Weights can replace existing weights. Use Empty Groups when
   creating missing groups while retaining authored weights.
3. **A copied rotation or bend points the wrong way.** Check owner and target
   spaces independently. To diagnose mismatched bone rest axes, compare the
   bone orientations before switching to Local Space (Owner Orientation).
   Once IK is involved, verify the chain length, endpoint, pole and per-bone
   settings before moving constraints in the stack. A separate copy chain
   can consume the finished IK pose for post-processing.

These are documentation findings. No Blender scene or render was used for
this batch.
