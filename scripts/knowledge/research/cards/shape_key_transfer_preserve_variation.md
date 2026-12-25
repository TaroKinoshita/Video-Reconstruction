# Transfer a shape-key correction without erasing unselected detail

- Confirm the active destination key, selected vertices, source shape and the source's Relative To key. Work on an independent copy when changing stored key positions.
- Use `bpy.ops.mesh.blend_from_shape(shape=..., blend=..., add=False)` when the active key should move toward the source's stored coordinate. Use `add=True` when it should receive the source-minus-reference displacement.
- With Target Z at -0.20, Source at +0.40, Reference at +0.10 and Blend 0.5, the absolute interpolation produced +0.10. Adding the relative displacement produced -0.05. The three other keys remained unchanged in both blend cases.
- Use `bpy.ops.mesh.shape_propagate_to_all()` for a correction that should set the same selected coordinates across keys. In this fixture all four selected coordinates, including Basis, became -0.20, erasing the difference at that vertex.
- Inspect target and source key coordinates after editing, and check one unselected vertex and the Relative To links. Preview the actual evaluated key combinations before using the edit in animation.
- Scope. Blender 5.2.0 LTS, relative shape keys, one selected vertex in a quad and one 0.5 blend factor. Animated evaluation, absolute key timing, masks and topology changes were outside the probe.
- See `../FEEDBACK_24_READING.md` for the three saved cases.
