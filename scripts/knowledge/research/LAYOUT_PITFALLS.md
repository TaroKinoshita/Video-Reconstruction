# Organization failures, visible checks and proposed automation

Batch 06A. Independent probes use local static data in Blender 5.2.0.

| Trigger or symptom | What to inspect | Repair | Scope |
|---|---|---|---|
| Editing one prop changes its neighbor | Shared `obj.data` | Copy mesh for independently editable prop; decide material sharing separately | Shared/copy vertex probe + renders |
| New mesh still changes color with source | Materials remain shared | Copy intended Material dependency or deliberately retain sharing | Identity/API probe; no independent color render |
| Child jumps on parent assignment | Local/world transforms and Parent Inverse | Preserve world placement with tested inverse/matrix strategy on supported transforms | Ordinary uniform-scale Object parenting only |
| Unparent-and-restore changes shape | Parent nonuniform scale plus child rotation introduces shear | Design clean assembly roots; evaluate a scoped bake if needed | Shear loss numerically reproduced; bake not tested |
| Door moves away from its frame when opening | Origin at center rather than hinge | Rebase unique mesh to hinge while compensating world matrix | Numerical origin + door renders |
| Origin adjustment alters linked replicas | Mesh coordinates shared | Make mesh single-user before one-prop rebasing | Helper guard; no shared-origin destructive trial |
| Object exists in data but does not render | No scene collection path or visibility exclusion | Check membership and visibility separately, link intentionally | Membership probe; visibility modes pending |
| Collection appears twice in Outliner | Multiple memberships, possibly same Object | Check identity; do not delete as though it were a duplicate prop | Same Object/two collections probe |
| Realized prefab still shares mesh edits | Realization creates Objects but preserves mesh data | Make per-prop mesh/material dependencies unique where required | Realization identity/API probe |
| Realized hierarchy differs | Default hierarchy flags false | Set explicit parent/hierarchy options; inspect resulting relationships | Simple local two-object hierarchy only |
| Locked transform changes in generated code | UI locks do not block Python | Validate intended constraints explicitly | Python assignment probe |
| Apply changes too many channels | Transform Apply defaults include Location/Rotation/Scale | Pass every intended flag; use unique data | Unique-mesh Apply Scale probe |
| Schema reader reports missing `users_collection` | Computed Python property outside RNA | Check Python attribute and actual behavior separately | Corrected schema lookup + memberships probe |

Render questions, each with a repair for “no”:

1. Does the opening leaf remain attached at the intended hinge edge? If no,
   inspect origin, mesh coordinates, parent inverse and rotation axis.
2. Do deliberately shared shape edits propagate only to intended replicas? If no,
   inspect mesh identity and make the required meshes single-user.
3. Does reparenting keep assembly parts at intended world positions? If no,
   resolve local/world matrices and check for shear or constraints before retrying.
4. Does realizing a prefab retain its intended appearance and relative placement?
   If no, inspect collection offset, owner transform and hierarchy options.
5. Are all required props visible in the intended view? If no, inspect scene links,
   object/collection/View Layer visibility and camera placement independently.

Images cannot answer whether meshes/materials are independently editable.
Supplement visual checks with identity, users, hierarchy, scene-membership and
matrix checks; do not infer independence from an unchanged render.

Proposals, **not implemented**: generate an assembly Empty for each complex prop;
store sharing policy and stable part IDs; choose unique data for individually
altered parts; validate scene links and world bounds after placement; realize only
required per-prop instances and check data sharing afterward. These are proposed
reconstruction mechanisms, not measured scene-quality or performance improvements.
