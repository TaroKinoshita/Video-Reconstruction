# Pleated curtains that control window coverage

- Begin with a rendered open-window baseline. Choose how much facade and direct sunlight the shot needs.
- Build two editable panel meshes and a separate rod. Anchor the top and place the bottom clear of the floor.
- Create repeated folds along the panel width with a smooth depth profile. Inspect the shape before connecting any fabric shader.
- The test used seven folds per panel, 72 width segments and 20 height segments. Vertices were repositioned to change coverage with the topology held fixed.
- Open or draw the panels relative to the aperture and the incoming Sun direction. Gaps affect the floor patch and the view through the window.
- Use a Principled and Translucent mix for a soft backlit cloth effect. Tune the mix by comparing the same view at fixed light and exposure.
- In the drawn test, a mix factor of 0.65 brightened the window-shaped area on the fabric. The sharp floor patch stayed weak.
- In the open test, the floor patch stayed visible with either mix setting. Inspect exterior detail and lamp light as separate parts of the shot.
- If sharp sunlight is required on the floor, leave a clear path through the opening. Check fabric coverage before changing the lamp, Sun strength or exposure.
- Important LOD. Refine hems, attachment and irregular fold lengths. Ordinary LOD. Keep editable pleats and a readable silhouette. Background LOD. Simplify the number of folds.
- Scope. Blender 5.2.0 LTS and Cycles CPU. These are static single-layer panels with analytic folds. Simulation, physical weave and glass interactions remain untested.
- See `../FEEDBACK_10_READING.md` for render evidence and measurement regions.
