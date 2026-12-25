# Motion blur from object transforms and vertex deformation

Seven Cycles pages and the supplied motion-blur figure were reviewed. They
cover rendering devices, baking, OSL shading and custom cameras, Grease
Pencil and Curves rendering, and Motion Blur. The fixture uses standard
Cycles CPU materials and does not exercise OSL, baking or GPU rendering.

A fixed orthographic camera rendered two white patches on black at frame 2.
The upper patch translated at constant speed. The lower patch stayed in
place as a shape key moved its right edge linearly. The four matched cases
set blur off, a center shutter of 0.25 frames, 0.75 frames, and 0.75 frames
with the lower patch's Deformation Motion switched off. Thirty-two CPU
samples and fixed view settings were used.

At a mean display RGB byte threshold above 20, widths for the upper patch
were 110, 165, 278 and 278 pixels. The lower widths were 221, 233, 260 and
221 pixels. For the lower patch the left edge stayed at column 265, and
the right edge moved from 485 in the sharp frame to 524 in the longer
shutter. Switching off deformation blur restored the sharp right edge.
The threshold is a fixture measurement of the displayed trail, not the
physical extent of the shutter kernel.

The blend reopened at frame 2 with blur enabled, centered shutter 0.75 and
deformation blur enabled. Blender emitted user-cache write warnings while
saving successfully. Camera motion, changing topology, moving lights and
physics caches were not exercised.
