# Shutter interval placement at a fixed duration

The Geometry Nodes Matrix Utilities index and its twelve node pages were
reviewed with all twelve supplied figures. The notes cover matrix elements,
transform assembly and decomposition, inversion, determinants, SVD, product,
point projection, direction/point transforms and transpose. These nodes
were documented separately from the shutter comparison.

The saved motion fixture from F25 was loaded at frame 2 with blur enabled
and a shutter duration of 0.75 frames. Start and End were rendered on the
same machine at the recorded 32-sample settings. The verified Center image
from F25 was reused. The camera, animation and deformation flags stayed fixed.

At the same sample bands and display RGB threshold as the original test,
outer spans for the translating patch were columns 267–546 (Start), 181–458
(Center) and 92–369 (End). These span 280, 278 and 278 pixels with midpoints
406.5, 319.5 and 230.5. Small holes in a noisy edge are included when
measuring the first-to-last column span. The deforming patch's left edge
stayed at column 265, and its moving-side edge appeared at columns 565,
524 and 482 respectively. Its physical width changes over the sampled time.

The updated card keeps the original shutter-length and per-object controls
and adds interval placement. Source motion is linear and the camera is fixed.
Rolling shutter, variable-speed motion and live-action tracking accuracy
were outside the comparison. Two new renders were needed.
