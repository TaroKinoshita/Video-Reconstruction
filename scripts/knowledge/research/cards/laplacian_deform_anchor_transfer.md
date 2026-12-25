# Spread a moving boundary through a mesh with Laplacian Deform

- Use an anchor group containing fixed reference vertices and the vertices that the controller should move. Check that the group is populated before binding.
- Put the Hook before Laplacian Deform and bind at the intended rest pose with the mesh active. `bpy.ops.object.laplaciandeform_bind(modifier=...)` toggles binding. Read `is_bind` before invoking it again.
- Move the controlled anchors and inspect the evaluated mesh. Compare the same pose with the solver bypassed to distinguish a direct Hook move from deformation propagated through the surface.
- In a 9 × 7 grid with two anchor rails, raising one rail by 0.20 moved the center by about 0.099 along Z with the bound solver, compared to approximately zero with only the Hook. The fixed rail nevertheless drifted by up to 0.0019 scene units and the moving rail differed from the Hook-only positions by up to 0.0018.
- Check anchor drift against the shot's tolerance. Revalidate or rebind after changes to the anchor group or mesh topology. Save and reopen a test pose before relying on the binding.
- Scope. Blender 5.2.0 LTS, two anchor rails, one raised pose and five iterations. Strict positional constraints, solver convergence, visual detail retention and animation stability need independent verification.
- See `../FEEDBACK_23_READING.md` for the evaluation and saved fixture.
