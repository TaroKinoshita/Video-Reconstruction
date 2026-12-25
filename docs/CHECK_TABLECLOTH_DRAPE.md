# Check a settled tablecloth

Use the settled evaluated cloth or the frozen single-layer mesh. Specify
which sides are visible in the shot. Use this check for a rectangular
table aligned with world X and Y. Name any additional closed colliders
such as the apron separately. The checker uses table bounds for the top
and edge reference, tests drop in multiple sections of each selected
side, and counts cloth vertices inside each closed collider.

```powershell
blender -b scene.blend --python src/vrecon/scene/check_tablecloth_drape.py -- --cloth FrozenCloth --table Table --side x- --side y- --output drape.json
```

Set `--min-drop-fraction` from the intended silhouette if the default
fraction of the short table span does not match the reference. For other
world scales, provide the surface tolerance in world units. Inspect the
final smoothed cloth for contact, self-intersections and surface crossings
between vertices.

[Checker](../src/vrecon/scene/check_tablecloth_drape.py)
