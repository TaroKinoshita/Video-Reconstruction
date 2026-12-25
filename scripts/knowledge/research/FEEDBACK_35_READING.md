# Gather a clipped curtain with moving pin targets

Nine priority manual pages and four supplied figures were reviewed. Collision
modifier and vertex-group references inform the panel setup. The curve pages
cover rail-related controls, local/global editing, spline ordering and legacy
path animation. For new path motion the manual points to Follow Path Constraint.
The fixture uses straight Empty translations. The curve workflows were read
without running a curved-rail test.
[Per-page notes](feedback_35_readings.json)

The pinned positions are driven by Hooks before Cloth. The manual's cloth
examples establish the broader order for an upstream animated deformer and
describe why abrupt movement can break the simulation. The collision chapter
explains object participation and separate self-collision settings.
[Cloth examples](https://docs.blender.org/manual/en/5.0/physics/cloth/examples.html) ·
[Blender 5.2 Cloth Collisions](https://docs.blender.org/manual/en/5.2/physics/cloth/settings/collisions.html)

## Matched comparison

Both original panels use a 2.12 m-wide quad grid, nine full-weight pins, visible
clips, object and self-collision, the same slight starting perturbation and a
fixed camera. The gathered controls converge between frames 1 and 44. Both
cases are inspected at frame 90 at 24 fps. Only the header motion differs.

| Measure at frame 90 | Fixed-width header | Gathered header |
|---|---:|---:|
| Span between outer pins | 2.120 m | 1.378 m |
| Mid-row depth range | 0.071 m | 0.191 m |
| Minimum sampled base-mesh clearance from wall | 0.188 m | 0.124 m |
| Maximum measured error from pin targets | 0 m | 0 m |

The gathered header produces visible fold shadows and a narrower top in the
640 × 480 diagnostic. The measured clearance is for sampled base-mesh vertices.
Neither run approached the wall closely enough to infer that collision prevented
intersection. Self-intersections were not exhaustively counted. The simulation
was frozen to a separate mesh with the finishing modifiers outside the solver.
The gathered mesh reopened with identical base vertices.

[Fixed header](../../../runs/knowledge_pilot/feedback_35/flat_header.png) ·
[Gathered header](../../../runs/knowledge_pilot/feedback_35/gathered_header.png) ·
[Editable scene](../../../runs/knowledge_pilot/feedback_35/gathered_curtain.blend)

The English symptom `curtain looks like a flat sheet` returned this card first
from local MCP stdio. The separate get returned the same revision and all
three evidence pointers resolved.
[MCP delivery check](evidence/feedback_35_delivery.json)
