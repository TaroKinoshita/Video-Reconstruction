# Glazing, exterior visibility and daylight

Seven new priority articles and twelve supplied figures were reviewed.
The Fresnel panel shows angle-dependent reflection controls. Portal examples
illustrate a different ray-transport technique, with explicit destination and
direction in the more complex examples. The Holdout example depicts a matte.
The fixture uses ordinary Glass BSDF in a closed slab.

Four main renders compare an open frame, clear and rough glass with normal
shadow visibility, and clear glass with pane shadow visibility disabled.
The scene holds the camera, lamps and exterior fixed. Four separate panes were
saved and reopened at 6 mm thickness, IOR 1.45, zero roughness and normal shadow
visibility. The glossy clear image reveals the broad reflection, the likely
source being the large interior fill. This source attribution was not isolated
by switching off individual reflection sources.

At the fixed floor patch region, mean display RGB changed from 86.08 levels
out of 255 open to 55.36 clear and 55.46 rough. The shadow override measured
105.68. These are display-referred comparisons for the test fixture.

In the matched secondary pair, both versions use the same planar custom
corner normals and no pane bevel. The light, floor and four pane shadow
caustic roles change together. The roles did not recover the sharp patch.
Mean display RGB for the same floor region was 55.36 with the roles off
and 40.71 with the roles on. The roles-off state was confirmed from the saved
file. The initial raw probe looked for the light flag on the light itself and
returned null. The later RNA check located it under `Light.cycles`.
The result does not identify a cause or generalize across light types.

The override is available for art direction. The default saved room retains
ordinary shadow visibility. Six final diagnostic renders were inspected.
One Blender user-thumbnail write failed while the scene save and reopen worked.
