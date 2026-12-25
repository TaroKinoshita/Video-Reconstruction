# Lower-cost lighting previews with matched Cycles controls

Seven mesh editing pages and all 30 supplied figures were reviewed. They
cover the edge index, edge extrusion, offset slide, edge rotation, Screw,
Beautify Faces and Triangles to Quads. The preview study uses the previously
reviewed Cycles Light Paths and Sampling documentation. No mesh operators
were executed by this lighting study.

The saved room was rendered at 32 samples and four diffuse bounces, then at
8 samples with four, one and zero diffuse bounces. Total bounces stayed at
12. Adaptive sampling and denoising stayed enabled, with fixed camera, scene
lighting, exposure and seed. All four images were visually inspected.

In render order the image-to-baseline RGB mean absolute differences were
0, 0.9, 2.7 and 9.5 levels on a 0–255 scale. At 8 samples and four diffuse
bounces the distant wall remained near 66, and the practical wall pool
near 146. At zero diffuse bounces those samples fell to 55 and 135. The
ceiling and shadowed areas were visibly darker. The other bounce caps
remained set, so zero diffuse bounces is not a direct-only total setting.

The four mixed render-and-write times were approximately 12.7, 4.6, 4.4
and 3.6 seconds in a single CPU run. Cold setup, case order and denoising
may affect the timings. The observed benefit supports the lower sample cap
for this lighting preview. Fine textures, temporal stability, other devices
and a converged reference are outside this comparison.
