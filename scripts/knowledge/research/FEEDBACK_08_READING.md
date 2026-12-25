# Editable bookshelf groups

Seven new articles and seventeen supplied figures were reviewed. Face and
vertex instancing use parent geometry and prototype orientation to control
placement. Top-level Geometry Nodes instance transforms are in the modifier
object's space. The bookshelf uses separately editable Objects with shared
mesh data. It does not evaluate the documented face or vertex methods.

The original room prop has an identical cabinet, camera and lighting in the
first two renders. The uniform control uses 108 equal books. The grouped
variant changes book count, sizes, colors, placement and ceramic accents
together. The comparison demonstrates the resulting arrangement, without
isolating the visual contribution of each change. The closer view makes the
simple covers and page block edges visible. No titles or decorative labels
were added. The ceramics are simple solid accents.

The group layout reserves book and accent intervals. Each upright book seats
on its shelf, retains a named Object and shares one of five reusable meshes.
The saved file reopened with 80 distinct Objects, five book meshes and six
Object colors. A single-user copy and vertex edit left another book using the
original mesh unchanged. This edit probe ran after reopening and the saved
file preserves the shared configuration.

Three final Cycles CPU renders were inspected. The Blender process reported
a user-thumbnail write failure while saving and reopening the local blend
succeeded. Recorded spacing is a test of the upright planned book intervals.
Leaning, collision tests for rotated books and readable lettering remain open.
