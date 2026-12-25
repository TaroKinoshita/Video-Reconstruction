# Cloth failures, visual checks and production proposals

Batch 08A. Local static Cloth fixtures, Blender 5.2.0; self-collision not tested.

| Trigger / symptom | Cause to inspect | Repair | Scope |
|---|---|---|---|
| Cloth falls off support | Missing/wrong pin group or weights | Assign current vertex group to `vertex_group_mass`, weight intended vertices | Full-weight edge stayed fixed numerically/rendered |
| Cloth passes through table | Cloth participation/collider physics or time sampling | Check both sides, normals, distance/quality, nonpenetrating start and sequential frames | Enabled/disabled local table controls |
| Cloth looks inflated or floats | Contact margins too large, pose not settled | Separate visual thickness from contact margins; inspect gaps and motion | Documentary tradeoff; no margin sweep |
| Self-folds intersect | Self-collision off or insufficient settings | Evaluate dedicated self-contact setup/quality at required LOD | Settings read; actual self-contact pending |
| Jumped-to frame differs from expected pose | Missing intermediate cache frames | Evaluate sequentially from cache start; inspect skip/status | 1→24 jump flagged inexact and differed |
| Edited setup still shows old result | Protected/stale cache | Free scoped bake, change/reset intended inputs, evaluate from start and re-bake | Checked gravity+mass reset sequence |
| Free Bake leaves memory frames | Protected flag changed before temporary data is discarded | Check state and force intended recalculation; do not assume immediate empty memory | Flags/info + replay numeric control |
| Numeric pose differs from render | Render scene/frame/context not aligned | Render in explicit test-scene context; compare frozen pose and frames | Initial flat trials corrected and retained |
| `is_baked` treated as fresh proof | Baked and outdated can both be true | Associate configuration/mesh/frame provenance and inspect output | Final flags observed; general invalidation pending |
| Refining simulation changes behavior | Mass per vertex and topology changed | Decide total mass/density and mechanical model before comparing resolution | RNA/documentation; no calibrated resolution sweep |
| Static cloth conversion loses future motion | Chosen evaluated pose extracted | Retain source simulation and label output static | Exact vertex/pixel comparison |
| Assuming all shared-cache edit tools work for Cloth | Particle cache behavior/contradictory old guidance | Follow Cloth-specific warning; use recalculation or explicit static mesh | Offline text, not current issue-status claim |

Visual questions, with a repair for each “no”:

1. Do intended attachment vertices remain at the support? If no, inspect pin
   weights/group reference and upstream animation before adjusting fabric stiffness.
2. Is the cloth on the correct side of the supporting surface? If no, inspect
   collider enable/normals, initial penetration, frame evaluation and contact settings.
3. Are gaps and folds plausible at the target view? If no, distinguish margin,
   geometric thickness, mesh density and unsettled dynamics before adding detail.
4. Does the rendered pose match the selected simulated pose? If no, verify scene/
   frame/context/cache and compare an evaluated static extraction.
5. Does freezing retain intended shape and thickness? If no, inspect extraction
   stage, world matrix and post-simulation display stack; retain the simulation source.

Images cannot certify cache freshness, all self-intersections or calibrated
mechanical behavior. Add vertex/pin/contact checks and source/settings/frame/cache
provenance. Pressure/internal springs/animated pins need separate evidence.

Proposals, **not implemented**: importance-based simulation/display mesh budgets;
reusable pin regions and collider inclusion policy; cache provenance keyed by
mesh/settings/frame range; static-pose extraction for editable reconstruction props;
automated render-versus-evaluation pose checks. No automatic drape/garment/collision
solver, persistent cache manager or measured reconstruction-quality gain is claimed.
