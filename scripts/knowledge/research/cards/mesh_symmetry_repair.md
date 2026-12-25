# Choose Snap to Symmetry or Symmetrize for mesh repair

- Check the object-local symmetry plane and identify the side whose geometry and UVs should be authoritative. Work on an editable copy until the result is checked.
- For small misalignments with matching topology, use `bpy.ops.mesh.symmetry_snap`. The fixture used positional matching, `direction='NEGATIVE_X'`, `use_topology=False` and a threshold in local mesh coordinates.
- Factor 1 kept the negative X coordinates authoritative in the matched pairs. Factor 0.5 moved both sides to mirrored averages. The tighter threshold found no off-plane pairs in this fixture.
- Inspect the resulting pairs even after the operator returns `FINISHED`. At threshold 0.12 the two matchable pairs moved but the unpaired outlier stayed in place. Edges, faces and loop UVs were unchanged in the snap cases.
- Use `bpy.ops.mesh.symmetrize` when the destination topology should be replaced. With `NEGATIVE_X`, the fixture kept the negative half and rebuilt the positive one. The positive-side pentagon became a quad, the extra vertex disappeared and its UVs took the source side values.
- Compare vertex and face counts, seam connectivity, UV attributes and deliberately asymmetric details after the edit. Tolerances depend on local spacing and transforms.
- Scope. Blender 5.2.0 LTS Edit Mode, two-face planar fixtures. Rendering, diverse custom attribute types and production geometry were outside the probe.
- See `../FEEDBACK_18_READING.md` for the four saved cases and before/after data.
