# Fill an editable bookshelf with book groups and gaps

- Measure the shelf interior width, depth and clearance above each board. Record each shelf top in world or cabinet-local coordinates.
- Build a few book meshes to actual thickness, depth and height. The test used five hardback sizes and separate material slots for cover and page faces.
- Set each book origin on its bottom plane. In the fixture, local -Y faces the viewer with the spine at the front.
- Reserve groups of adjacent books and intentional gaps. Choose dimensions before placing each item. Advance a cursor by the measured width plus a small gap.
- Keep book intervals inside each group. Vary depth offset within the shelf bounds. Inspect contact and headroom after any rotation or stack placement.
- Share meshes between upright books of the same size. Create a distinct Object for each copy and use Object Info Color for separate covers.
- The fixture reopened as 80 distinct books using five mesh datablocks and six Object colors. Copy a mesh before a shape edit that should affect one book only.
- Compare at room scale, then inspect one closer view. The grouped fixture shows varied heights and negative space. Its unlettered spines remain plain up close.
- Add a few distinct objects in reserved gaps. Check that they do not intersect neighboring books or the next shelf.
- Important LOD. Add original spine designs and finer page edges. Ordinary LOD. Keep cover and page colors, group spacing and shelf contact. Background LOD. Reduce the number of prototypes and remove unreadable graphics.
- Scope. Blender 5.2.0 LTS and Cycles CPU. These static fixtures use upright books. Tilted books, stacks and readable lettering were not tested.
- See `../FEEDBACK_08_READING.md` for render and reopen evidence.
