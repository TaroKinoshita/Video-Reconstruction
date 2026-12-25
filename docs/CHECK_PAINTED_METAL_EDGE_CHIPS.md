# Check painted metal chip coverage

Run on a lossless diagnostic PNG from the current shot camera, at final
resolution. On a disposable copy, replace the housing shader's output with
unlit emission. Connect the actual final chip mask driving the shader mix
to red, the independently identified bevel eligibility to green, and set
blue to one on the housing. Keep the background and other objects black or
transparent. Keep camera, mesh and output size fixed. Use Standard view,
neutral look and exposure, and disable denoising. Preserve the final material
in the delivery scene. The fixture script shows this diagnostic on the
original two-slot graph.

```powershell
blender -b scene.blend --python src/vrecon/scene/check_painted_metal_edge_chips.py -- --mask chip_mask.png --min-edge-chip 0.05 --max-edge-chip 0.65 --output chips.json
```

By default the checker expects at least 98% paint on broad faces, at most
0.5% chip leak there, and 5–65% chips on the bevel. Calibrate edge bounds to
the reference. Border pixels with ambiguous region labels are ignored.
Pass checks regional coverage. Inspect continuity, wear shape, colour and
reflectance in the beauty render. Regenerate the diagnostic after changing
the geometry, material or camera.

[Checker](../src/vrecon/scene/check_painted_metal_edge_chips.py) · [Fixture adapter](../src/vrecon/scene/manual_card_checker_controls.py)
