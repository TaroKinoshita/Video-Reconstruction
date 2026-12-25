# Scatter/identity failures, checks and proposed automation

Batch 06B. Documented and tested conditions remain separate.

| Trigger / symptom | Cause to inspect | Repair | Evidence scope |
|---|---|---|---|
| Remaining props change size after deleting one | Missing ID, Random falls back to reordered Index | Establish IDs before deletion or store required values before topology change | Five of five changed vs zero with IDs/stored values |
| Every prop receives identical variation | Explicit constant ID | Connect/retain intended per-element IDs; use constant ID only deliberately | Constant-ID numeric control |
| Reusing one field changes results downstream | Different consumer geometry/domain | Capture/store at intended stage, then use preserved data | Stored-before-deletion numeric control |
| Density assignment has no intended effect | Wrong active Random/Poisson socket | Set method first; Poisson uses Density Max and Density Factor here | Actual schema + distributions |
| Dense Random props intersect | Random has no minimum spacing | Consider Poisson and separately check bounds/collisions | Random minimum .00672 vs Poisson .34145 fixture |
| Higher Poisson density does not meet requested count | Spacing/candidate limitations | Treat density as density; revise spacing/region or explicit placement policy | 24/31 outcomes, not saturation certification |
| Normal-aligned asset points the wrong way | Asset axes/pivot and unconstrained twist | Set an orientation policy after alignment; validate sloped surfaces | Documentation; only flat alignment rendered |
| False Local Space treated as world space | Inputs actually in modifier-owner space | Account for owner transform or transform coordinates explicitly | Documentation; transformed-owner sweep pending |
| Owner mesh statistics look empty despite visible props | Output contains instances | Inspect depsgraph instances as well as mesh component | 0 mesh vertices with 24 instances |
| Realize node leaves only one editable Object | Node creates geometry inside owner | Use scoped Object extraction if separate prop Objects are required | One 192-vertex mesh Object |
| Object extraction doubles visible geometry | GN modifier continues generating after Make Instances Real | Disable retained generator output, hide emitter and verify instance count | Operator retained 24 generated instances; explicit repair checked |
| Extracted Objects still share shape edits | Mesh datablocks remain shared | Copy required meshes and check identity/users | 24 unique prop meshes after repair |

Visual questions, each with a repair for “no”:

1. Do surviving props keep their intended variation after an edit? If no, inspect
   ID existence, evaluation order and whether Index was reused after topology change.
2. Are spaces between props plausible for their actual shapes? If no, inspect
   center spacing, individual size/rotation and bounds; Poisson is not collision solving.
3. Do repeated assets sit on the intended surface and point in the intended direction?
   If no, inspect source pivot/axes, normal alignment, local space and twist policy.
4. Does conversion retain intended layout without duplicate generated geometry?
   If no, inspect retained GN modifiers, owner visibility and created Object counts.

Images cannot certify stable identity, output domain or independent mesh edits.
Also inspect IDs/attributes, instance counts, matrices and actual datablock identity.
For every required independent prop, distinguish separate Object, unique mesh,
material independence and animation independence rather than one “realized” flag.

Proposals, **not implemented**: stable per-prop identities in generated recipes;
separate placement/size/orientation seeds; geometric exclusion zones for walkways;
importance-based prototype detail; conversion gates that verify generator shutdown
and required unique data; MCP requests by failure symptom with domain/stage limits.
No production scatter, collision/coverage optimizer or model-quality benefit is claimed.
