# Make a woven throw read at camera distance

- Use when weave is not visible, a throw looks like a plain sheet, gingham looks flat, a woven blanket lacks texture, or a fabric pattern washes out.
- **Required for this workflow.** Use UVs carried by the rest cloth, calibrated in metres. Even when the finished throw is folded, keep this coordinate field so the yarn pitch follows the material across folds.
- Build separate warp and weft ridges along U and V. Alternate which ridge sits higher at each crossing to suggest over-and-under yarns. Feed their combined relief to Bump, and keep it independent of the broad colour pattern.
- Build stripe or check colours at a larger repeat than the yarn pitch. Under the intended neutral interior lighting and view transform, compare the light and dark bands at final resolution before adding more relief. If the pattern is pale, restore base-colour contrast first.
- Start the Bump distance near one tenth of the physical yarn pitch, with moderate strength, then judge highlights at output size. Reduce bump if the cloth looks embossed. If crossings are subpixel, soften the fine pattern and keep the larger stripe contrast to avoid shimmer.
- Optional hem or fringe. Use a narrow border aligned to the cloth's UV and reserve strand geometry for edges visible in silhouette. Check its weight in the image at final framing.
- Example fixture at 640 × 480. The 0.57 × 0.43 m swatch used a 3.2 mm yarn pitch, 0.42 mm Bump distance and 0.34 strength. Treat these as shot-scale examples.
- **Required before approving the material.** Inspect the intended camera at output size with the final light and exposure held fixed. A zoomed node preview can show weave detail that disappears in the shot.
- For a striped or checked target, run the [band contrast check](../../../../docs/CHECK_WOVEN_CONTRAST.md). Pick nearby light and dark bands on the same fold. The chair test measured a 40.62 display luma gap across bands and 1.07 within one band. Derive your threshold from the target.
- The same chair passed band contrast but had local UV distortion. Check rest and evaluated surfaces separately if yarn spacing changes at folds or thickness edges. Preserve intended textile deformation.
- On the 640 × 480 chair throw, alternating yarn height added slight directional texture in enlarged crops, with little visible change in the whole frame once the broad pattern matched. Check stripe contrast and scale before spending a render on yarn relief.
- Scope. Blender 5.2.0 LTS, Cycles CPU. Fixed-camera swatch comparison. Apply separately from cloth physics.
- [Fixture and comparison](../FEEDBACK_63_WOVEN_TEXTILE.md)
