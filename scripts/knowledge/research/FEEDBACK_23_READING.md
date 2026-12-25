# Transferring a Hook boundary move through Laplacian Deform

Ten Object editing pages were read. They include navigation pages,
constraints, track operations, deletion scope, asset commands and rigid
body mass. These pages supplied no illustrations. The runtime study uses
the previously reviewed Laplacian Deform and Hook modifier documentation.

A shallow 9 × 7 quad grid used its left and right rails as the anchor
group. A Hook before the Laplacian Deform modifier controlled the right
rail only. The solver was bound at rest with five iterations. Moving the
Hook controller by 0.20 along Z gave two matched evaluations: solver
bypassed and solver enabled. Base mesh positions were retained.

The middle vertex rose by about 0.0994 with the solver, compared to a change
below 0.000001 with the Hook alone. Along the middle row the Z response rose
from about 0.0013 to 0.1988 with the solver, compared to a single moved
column in the Hook-only case. Spatial drift reached 0.00191 on the fixed
rail and 0.00180 relative to the Hook-only positions on the moved rail.
The anchor group in this fixture therefore did not hold mathematically
exact positions. These are local scene coordinates for a unit-scale grid.

The saved project reopened with the modifier bound and all evaluated
positions within 0.000001 of the stored result. Blender reported thumbnail
and extension cache write warnings. No rendering, animation interval or
cross-mesh accuracy benchmark was run.
