# Verify spherical elevation in Blender 5.2

The previous review found conflicting wording about the reference axis for
Theta. The bundled Blender 5.2.0 LTS Essentials assets use signed elevation
from the local XY plane. The separate node group's results round-trip
through the combine group. The shader version puts a brass band at the
intended elevation when the angle convention is converted.
[Prior reading](FEEDBACK_46_READING.md)

## Manual review

Read 25 priority articles and inspected all 39 distinct figures. The
articles cover mesh topology queries, cost-weighted edge paths, curve
filling, guide interpolation and conversion of curves to Grease Pencil.
The mesh examples distinguish open borders, authored face groups and
actual UV splits. [Per-page notes](feedback_47_readings.json)

The 5.2 Combine Spherical extract describes Theta from the ground plane,
while the Separate Spherical extract describes it from the Z axis. For
these bundled 5.2 assets the measured zero is the local XY plane.
[Combine extract](../../../runs/manual_5_2/pages/render/shader_nodes/utilities/vector/combine_spherical.json) ·
[Separate extract](../../../runs/manual_5_2/pages/render/shader_nodes/utilities/vector/separate_spherical.json) ·
[Online Combine Spherical documentation](https://docs.blender.org/manual/en/5.1/modeling/geometry_nodes/utilities/vector/combine_spherical.html)

## Runtime measurement

| Input vector | Theta |
|---|---:|
| +X and +Y | 0° |
| (1, 0, 1) | +45° |
| (1, 0, −1) | −45° |
| +Z | +90° |
| −Z | −90° |

Across all seven vectors, including an off-axis negative-XY vector, the
largest round-trip distance was 3.38 × 10⁻⁷ Blender units or less. The
geometry probe reads named output attributes from the evaluated mesh. It
checks elevation and reconstruction, with no azimuth convention assumed
at the poles.

## Matched renders at 640 × 480

The original design calls for an inlay 70° down from +Z. Feeding 70°
directly moves the inlay close to the top of the finial. Subtracting that
angle from 90° gives the intended elevation of 20°. The same material,
geometry, camera, light and 3.5° angular half-width are used in each render.
The editable file reopened with its shader threshold set to 20°.

[70° sent directly](../../../runs/knowledge_pilot/feedback_47/colatitude_sent_as_elevation.png) ·
[20° converted elevation](../../../runs/knowledge_pilot/feedback_47/converted_to_elevation.png) ·
[Editable finial and geometry probe](../../../runs/knowledge_pilot/feedback_47/spherical_finial.blend) ·
[Technique](cards/spherical_elevation_band.md)

## Knowledge retrieval

The local MCP server returned the technique first for both `spherical
band climbs toward the pole` and `latitude stripe is too high`. The
direct lookup matched the search revision and all three evidence
references resolved. [MCP verification](evidence/feedback_47_delivery.json)
