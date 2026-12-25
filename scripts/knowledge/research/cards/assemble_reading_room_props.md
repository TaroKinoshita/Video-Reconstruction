# Assemble editable props and check them at room scale

- Start with a furnished baseline containing the room shell, matched camera and primary light. Save its render before additions.
- Append selected Object data from the tested prop files using `bpy.data.libraries.load(..., link=False)`. Select actual object names and dependency roles from the source.
- Put each assembly in a separate collection. Add a placement Empty and parent the source parts at their original offsets before moving or rotating the assembly.
- Validate the source assumptions. This example used unparented source objects in metre-scale scenes.
- Check floor contact, wall clearance and camera coverage. Keep the Sun and fill fixed while checking the additions.
- Reuse book meshes where dimensions match. Preserve separate book transforms and independent foliage meshes. Give the rug its named UV map and keep the original atlas packed.
- In the tested room, 80 books used five meshes, 24 leaves retained individual meshes, and the packed rug reopened as a local object.
- Inspect an alternate view for hidden gaps, overlaps and changes in pattern readability. The primary view needed a wider frame to show all three additions.
- Keep fewer large props for background shots. Add detail only where it resolves at the intended output size.
- Related recipes are `editable_bookshelf_arrangement`, `ornamental_rug` and `broadleaf_houseplant`.
- Scope. Blender 5.2.0 LTS and Cycles CPU. These are original development props in an unglazed diagnostic room. Reuse across arbitrary camera positions needs further validation.
- Evidence is in `../FEEDBACK_09_READING.md`.
