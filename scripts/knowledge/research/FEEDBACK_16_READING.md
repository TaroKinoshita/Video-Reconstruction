# Glazing and curtain coverage in one reading room

Seven face-editing pages and all thirteen figures were reviewed. These
cover the face index, face data, intersect tools, Poke, Weld Edges into
Faces and Wireframe. The pane test uses closed box meshes and analytic
curtain positions. It does not execute the newly reviewed face operators.

Four fixed-camera Cycles CPU comparisons use 8 samples with denoising,
four diffuse bounces and twelve transmission bounces. The open-curtain
cases compare an unglazed aperture, clear panes and a deliberate pane
shadow-visibility override. The last case draws the curtains with that
override held fixed, keeping the cloth material at its existing mix.

The floor-box RGB mean was approximately 85, 50, 105 and 40 across those
four cases. With the override, the open curtains allowed a brighter broad
patch than the unglazed baseline. Drawn curtains removed most of that
patch, with a narrow streak near the gap and bright folds remaining.
The clear and override open cases both had a visible pane reflection
over the facade. The near-lamp wall stayed near 146. RGB figures are
display-referred byte means for fixed image regions, not light readings.

The file reopened with four independent 6 mm panes, open curtains and
standard pane shadow visibility. Blender logged a thumbnail cache error
and successfully saved and reopened the file. The matched cases confirm
the order of checks in this fixture. They leave different glass roughness,
caustic setups, more sightlines and the drawn case with normal glass
shadows outside this comparison.

In English MCP stdio, `pane shadow override with drawn curtains` returned
the complete combined card first, and its measurement reference resolved.
A broader floor-sunlight query put the curtain-only card first and the
combined card second. For cross-material symptoms, include the pane-shadow
setting in the query or inspect the first few candidates.
