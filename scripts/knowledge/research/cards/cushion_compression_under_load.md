# Compress a pressure cushion under a moving load proxy

- Use when a cushion stays flat under weight, the seat does not sink, or the prop clips through the cushion.
- Start with a closed, consistently wound cushion shell. Add Cloth Pressure and pin only the stable side seam. Leave the top surface free to deform.
- Give the seat base and a rounded load proxy Collision. Put the proxy's bevel before Collision and keep the Cloth object's object collisions enabled. Start clear of the fabric and lower the proxy gradually.
- In the checked fixture, Cloth pressure was 0.6 with scale 0.10, quality 12, collision quality 8 and cloth collision distance 4 mm. The proxy had 3 mm outer thickness. These numbers belong to a 0.80 × 0.60 m seam-pinned shell and need scaling and verification in other shots.
- Evaluate each frame from the cache start. The proxy was held above the fabric through frame 20, lowered through frame 59, then held to frame 75 at 24 fps. Clear stale results after changing the setup.
- Compare unloaded, control without proxy collision, and loaded poses from the same camera. Check the center height, visible support and intrusion under the proxy. At the sampled pose the center fell 57 mm and no measured vertices remained inside the proxy test region.
- Check the margin as well as penetration. The pressed cushion stayed about 10.5 mm below the proxy underside in the measured region. Adjust the setup when this gap is visible in the shot.
- Freeze a separate editable mesh at the chosen pose. Keep the simulation source, hide it in the final shot and add matching display smoothing to the frozen mesh.
- Scope. Blender 5.2.0 LTS and Cycles CPU at 640 × 480. The proxy follows authored motion with zero gravity in the cloth rig. This establishes a compression pose, not coupled rigid-body dynamics or calibrated foam response.
- See `../FEEDBACK_40_READING.md` for render controls and the editable file.
