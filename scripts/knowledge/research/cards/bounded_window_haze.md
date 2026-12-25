# Test a bounded haze region against a clear room

- Establish readable window light and shadow contrast first. Start with a fixed exposure and one clear comparison frame.
- Place a closed mesh volume where the lit path should pass. Keep the camera and boundary transitions in mind when choosing its extent.
- Connect `ShaderNodeVolumeScatter` to Material Output Volume. Use a material without a Surface closure for the haze container.
- Record scene dimensions, path length, Density, Anisotropy, samples and render time. Compare the same camera and light settings with haze disabled.
- In the 3.3 × 1.6 × 2.45 m test box, Density 0.035 and Anisotropy 0.15 changed the image subtly. A distinct shaft did not emerge.
- In one CPU comparison, the render took 17.48 s with haze and 9.21 s without it. Measure on the target scene before budgeting a sequence.
- If a beam is needed, inspect sightline, incident light and volume bounds before increasing density. Check for washed contrast or visible container edges.
- For background shots, keep the setup only if the atmospheric cue survives final resolution and justifies its cost.
- Scope. Blender 5.2.0 LTS and Cycles CPU, 16 samples with denoising. Other densities, phases, hardware and temporal stability remain untested.
- See `../FEEDBACK_04_READING.md` for evidence.
