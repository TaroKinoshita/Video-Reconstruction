# Close the claw-to-ball gap without flattening the carving

- Use when claws float off the ball, small carved parts fail to sit on a curved surface, or full Shrinkwrap flattens the visible relief.
- Shape the part to roughly follow its intended path first. Keep the claw and the ball separate and identify the intended surface and inward contact strip.
- Create a mesh vertex group. Give the contact strip full weight, feather the adjacent flanks, and leave the visible outer surface and root at zero.
- Add Shrinkwrap with Nearest Surface Point and Above Surface. Target the actual ball and use a small offset relative to the object and camera. The 350 mm ball test used 0.7 mm.
- Inspect the evaluated mesh from the shot camera. Compare the signed orientation or intended side where relevant and measure distance to the target in the same space. Check the root and a sample on the outer face. An origin-only placement or a full-vertex wrap answers a different problem.
- In the 640 × 480 fixture, the weighted fit reduced sampled contact clearances from up to 45.0 mm to 0.7 mm. Outer samples kept at least 60.3 mm of relief relative to the target. Unrestricted wrapping reduced that relief to about 0.7 mm and visually flattened the part.
- Scope. Blender 5.2.0 LTS and Cycles CPU. Smooth convex target with a small positive clearance. Check concave targets, folds and overlapping parts from the required views separately.
- See `../FEEDBACK_38_READING.md` for render controls and the editable file.
