# Blender 5.2 manual close reading, batch 73

Reviewed on 2026-12-13 JST. This batch covers 27 articles and five supplied figures on Sequencer montage controls, Meta strips and all strip modifiers. The [article findings](feedback_73_readings.json) and [figure manifest](evidence/feedback_73_figures_5_2_0.json) retain the detail behind this summary.

## Preserve timing and framing

- Inspect the overlap mode before moving or extending a strip. Expand can move later content, Overwrite can split or trim what it covers, and Shuffle can change the destination.
- Use Slip Strip Contents to compare another portion of a plate in the same cut. Check Slip Keyframes if the strip has property animation. Retiming keys remap source frames and leave existing animation unchanged. The retiming diagram identifies freezes, transition keys and hidden keys outside the editable region.
- Fit and Fill preserve aspect ratio, with different consequences for borders and cropping. Stretch changes aspect. The Meta strip illustration shows several channels becoming one strip, and its default Replace blend mode can change the result of that grouping.

## Match a reference shot

- Evaluate the source color in the Sequencer color space. For ASC-CDL values copied from elsewhere, account for the difference between the UI Offset and the mathematical offset.
- Set color balance and contrast before comparing finishing effects. Film Grain changes texture and can alter softness, acutance and apparent contrast. Sensor Noise exposes independent luminance and chroma components. Vignette has its own geometric controls.
- The modifier stack is top to bottom with separate Preview and Render toggles. When an animated mask tracks the sequence rather than the clip, select Absolute timing. The Mask Modifier itself affects alpha. The mask on an individual color or lens modifier limits that modifier's influence.

## Reuse a Sequencer effect

Create or select a node group in the Sequencer subtree and use it as a Compositor Modifier on the target strip. Expose compatible controls through the group interface and mark the group as an asset when it needs to be reused. The supplied screenshot shows processing a text strip with chromatic separation. See [the compositor input review](FEEDBACK_71_READING.md) for strip-context outputs and [the compositor utility review](FEEDBACK_72_READING.md) for relative pixel sizing and frame remapping.

Evidence is from the manual and its supplied examples.
