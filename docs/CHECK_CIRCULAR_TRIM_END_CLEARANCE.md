# Check round trim footprint spacing

Use a unique prefix for round heads with centred origins and a common
world-space diameter. Specify the normal to the plane of the row and
the minimum world-space gap. Exclude the hidden prototype from the prefix.
The checker finds overlaps across all selected pairs and reports the
closest pair. Measure both arc-end margins separately.

```powershell
blender -b scene.blend --python src/vrecon/scene/check_circular_trim_end_clearance.py -- --prefix "Brass head " --normal 0 1 0 --diameter 0.034 --minimum-gap 0 --output trim.json
```

[Checker](../src/vrecon/scene/check_circular_trim_end_clearance.py)
