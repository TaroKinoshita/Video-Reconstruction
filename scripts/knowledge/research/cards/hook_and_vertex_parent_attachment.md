# Choose a Hook or vertex parenting for a deforming attachment

- Use a Hook to let a separate controller move chosen mesh vertices. Use vertex parenting to let mesh vertices drive a separate attached Object.
- For a scripted Hook, bind the explicit original indices with `vertex_indices_set` and establish the rest transform with `target.matrix_world.inverted() @ mesh.matrix_world`. Read back evaluated vertex positions after controller motion.
- Use `parent_type='VERTEX'` for a new child that should follow one evaluated vertex position. Use `parent_type='VERTEX_3'` and three noncollinear indices when the child should follow a triangle's center and orientation.
- In the tested patch, moving the Hook rotated the bound triangle 45°. The one-vertex child moved without rotating, the three-vertex child tracked the centroid and rotation, and the ordinary Object child stayed fixed because the mesh Object transform stayed fixed.
- Inspect the child at rest and at a moved pose. Keep a noncollinear triangle, avoid dependency cycles, and verify index ownership after topology edits. Use explicit pose checks for existing child offsets and modifier stacks.
- Scope. Blender 5.2.0 LTS, native modifier and parenting API, new Empty children with zero local offsets, one rigidly deformed triangular patch. No animation interval, rendered appearance or topology-changing stack was tested.
- See `../FEEDBACK_22_READING.md` for the two poses and saved editable bindings.
