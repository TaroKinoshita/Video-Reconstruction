# Curtain coverage and backlighting in the reading room

Seven new mesh editing articles and fourteen figures were reviewed. Their
flattening, spacing, smoothing and slide controls distinguish point movement
from normal shading. The curtain fixture places mesh coordinates analytically
and does not execute those editing tools.

The four renders cross open and drawn coverage with a Principled/Translucent
mix of 0 and 0.65. The reading room, camera, sunlight and actual lamp remain
fixed. Each panel keeps its rectangular mesh layout while the positions are
recomputed for the new coverage. This is a static shape comparison. Fold
spacing, depth and the drawn width do not model cloth area conservation.

Under the fixed camera, the primary floor patch sample averaged about 85/255
with either open material and 33–35/255 when drawn. With the panels drawn, the
window-shaped sample on the cloth rose from about 51 to 94/255 after adding
the Translucent mix. The visible exterior stayed hidden in the drawn variants.
The lamp-adjacent image sample stayed near 111/255. These are display-referred
means of fixed pixel boxes. The chosen mix is not a measured textile property.

The room reopened in the open diffuse setup with two separate panel meshes,
each with 1,533 vertices and 1,440 faces, and a separate rod. The panel groups
are single surfaces and do not certify sewn thickness, simulation or motion.
The folds look regular in the room render and attachment hardware is minimal.
Four final renders were inspected. The Blender user-thumbnail cache write
failed while project saves and reopening succeeded.
