# Check through-cut vent slots

Supply the exterior mouth centre of every slot in world coordinates and
name the evaluated plate and backing meshes. The shot camera can be
orthographic or perspective. The checker verifies oriented closed plate
topology, and rays through the listed points must reach the backing without
hitting the plate first. The command illustrates two slots. Add one
`--centre X Y Z` per additional slot.

```powershell
blender -b scene.blend --python src/vrecon/scene/check_through_cut_motor_vents.py -- --plate Plate --backing Baffle --centre 0 -0.2 0.165 --centre 0 -0.2 0.199 --output vents.json
```

Check intervening unrelated geometry and side-angle lip depth separately.
One ray per slot does not measure slot width or total open area.

[Checker](../src/vrecon/scene/check_through_cut_motor_vents.py)
