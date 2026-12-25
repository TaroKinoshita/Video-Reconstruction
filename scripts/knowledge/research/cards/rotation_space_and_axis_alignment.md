# Choose rotation space and align two object axes

- Start by identifying the input coordinate system, the asset's visible front axis and the axis that should set its roll. Probe two known basis vectors after rotation.
- In Rotate Rotation, choose Local for a turn around the already oriented axes and Global for a turn in the enclosing frame of the node evaluation. Map Object and world spaces explicitly when transforms outside the graph matter.
- In the probe, the base orientation was +90° about X and the additional turn was +90° about Z. The asset's +X ended at +Z in Local and +Y in Global. Its +Z ended at -Y in Local and +X in Global.
- For an object mounted to a surface, use Axes to Rotation with the normal as primary and a tangent hint as secondary. The primary axis is aligned first. In the probe, primary Z followed `(0,1,1)` normalized and secondary X corrected the hint `(1,1,1)` to `(1,0,0)`.
- Check the two evaluated axes before instancing or animating. Validate near-parallel directions, mirrored objects and world-space intent separately.
- Scope. Blender 5.2.0 LTS, one Geometry Nodes point, 90° rotations and one nonorthogonal axis pair. Instancer transforms, animation continuity and degenerate pairs were outside the probe.
- See `../FEEDBACK_28_READING.md` for measured axes and the editable graph.
