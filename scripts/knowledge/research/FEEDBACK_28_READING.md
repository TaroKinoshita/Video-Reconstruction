# Local and Global turn composition with a two-axis alignment probe

Sixteen Vector Utilities pages and their 41 supplied figures were reviewed.
They cover vector math, coordinate conversions, component mapping,
projection, radial tiling and pivoted rotation. The runtime fixture uses
the previously reviewed Rotation Utilities family.

A one-point Geometry Nodes mesh evaluated six named direction attributes.
The base orientation was +90° around X. A second +90° Z turn was applied
with Rotate Rotation in Local and Global modes. Applying the results to
input X and Z gave Local X→Z and Z→-Y, and Global X→Y and Z→X. The node
graph's object transform was identity.

A second branch set Axes to Rotation to primary Z and secondary X. The
directions were (0, 1, 1) and (1, 1, 1), which are not orthogonal. Output
Z aligned with the normalized primary direction. Output X was (1, 0, 0),
the orthogonal projection of the secondary direction onto the primary's
perpendicular plane in this case.

The graph reopened with matching output attributes. Blender reported
thumbnail and extension cache write warnings while saving successfully.
No renderer, instancer composition under transformed objects, degenerate
axis pairs or motion stability were evaluated.
