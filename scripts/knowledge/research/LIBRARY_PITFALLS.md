# Library pitfalls and review questions

Evidence: `LIBRARY_READING.md`, `evidence/library_probe_5_2_0.json`.

| Failure | Check and repair |
|---|---|
| Separate Objects unexpectedly change together | Compare `Object.data` identities; copy Mesh for independent shape edits |
| Unique Mesh still changes both materials | Compare Material IDs; copy/remap required slots, not merely the Mesh |
| Movable prop cannot edit vertices | Inspect instance source and Mesh `library`; local owner is only a transform boundary |
| Local override Object still refuses Edit Mode | Inspect linked Mesh and supported override scope; choose local geometry when arbitrary edits are required |
| `make_local()` called but ID stays linked | Inspect returned ID and dependencies; indirect linked usage can constrain localization |
| Reuse flag unexpectedly couples imports | Inspect Mesh/Material identities; tested reuse kept these shared despite distinct Collections/Objects |
| Asset missing from saved library | Marking does not publish/move/save it; inspect actual file location and catalog definitions |
| `mode_set.poll()` passes but Edit Mode fails | Requested mode has additional checks; record actual operator result/error |
| Object import lacks physics/world behavior | Scene-level systems are outside the Object import boundary; rebuild intentionally or choose scene import |
| Source paths moved or overrides lose edits | Diagnose library/ID relocation and hierarchy; source-described repair/resync was not tested here |

## Visual yes/no checks with repairs

These are proposed production checks, not render-validated by this batch.

- Is each repeated prop at the intended scale, origin and orientation? If no,
  inspect source transforms, instance owner and parent transforms before reshaping.
- After a deliberate hero shape change, do background copies keep their intended
  shape? If no, inspect Mesh identity and break sharing at the needed boundary.
- After changing one hero finish, do other props keep their intended finish? If
  no, copy/remap the shared Material; copying only the Mesh is insufficient.
- Are all imported parts present in an alternate view? If no, inspect linked
  collection hierarchy, visibility and omitted dependencies before adding detail.

A yes cannot prove independent editability, external-file availability, override
persistence or complete packaging. Pair visual checks with identity/path inspection
and a separate save/reopen audit. Nested references, images, modifiers, drivers,
nodes and scene systems require additional dependency traversal beyond this fixture.
