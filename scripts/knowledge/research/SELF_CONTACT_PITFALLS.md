# Self-contact and physics-mask failures

Batch 08B. One connected static-fold fixture, Blender 5.2.0.

| Symptom / trigger | Inspect | Repair | Evidence scope |
|---|---|---|---|
| Upper layer ends below lower layer | Self-contact disabled or excluded | Enable intended self-contact regions and recalculate | Off vs On folded strip |
| Self-contact enabled yet behaves exactly Off | Exclusion group covers the surface | Audit assignment/weights and consumer's exclusion rules | Full-weight whole-mesh exclusion matched Off exactly |
| Fold lifts/crumples strongly | Distance large relative to mesh/fold scale | Reduce appropriate contact distance and recheck geometry; do not treat it as visible thickness | .015/.060 single-variable controls |
| Small crossings despite plausible image | Combined temporal/collision budget and actual geometry | Check both budgets with geometric diagnostics, not only a beauty render | 2/1 control: 4 sampled vertices below, 13 edge hits |
| Single-budget comparison used as universal tuning rule | Other budget/topology/pose changes interact | Keep both settings plus exact test scope; evaluate target pose | 2/8 and 8/1 passed sampled frame, 2/1 did not |
| Zero final edge hits interpreted as no failure | Entire flap can lie below plane | Combine ordering/signed samples with intersection checks and temporal inspection | Off had 0 final edge hits but 93 below-plane samples |
| Lock assumed to protect generated weights | UI lock differs from data-API behavior | Validate/guard intended mutations explicitly | Direct add changed locked group's stored weight |
| Physics pins/exclusions weakened by normalization | Unrelated roles treated as bone-weight partition | Normalize only intended deform influences; preserve independent physics masks | Sum 2 accepted across independent groups |
| Zero weight mistaken for no membership | Stored zero is still a data assignment | Check membership and consuming feature semantics separately | Zero readback vs absent lookup error |
| Group deletion assumed to delete geometry | Assignment container and mesh differ | Remove intended memberships/groups only | Three vertices remained after group deletion |

Questions with a repair for each “no”:

1. Do intended layers remain in plausible order where they overlap? If no,
   inspect self-contact enable/exclusions, start shape, distance and both budgets.
2. Is the fold shape plausible rather than strongly lifted or bloated? If no,
   compare contact distance with mesh/fold scales and re-evaluate from cache start.
3. Do geometric checks agree with the render? If no, inspect raw geometry, camera
   coverage and display thickness; a visually smooth fold may still cross.
4. Are physics group roles and memberships correct after edits? If no, audit
   actual weights/names/consumer settings; do not rely on UI lock or group name alone.

Do not treat these simple plane/edge checks as a universal collision validator.
No all-triangle/continuous-time/animated-garment clearance certificate is provided.

Proposals, **not implemented**: store explicit pin/exclusion roles in recipes;
check group references after mutations; choose contact scale alongside mesh detail;
perform cheap raw-geometry checks before high-cost renders; retrieve budget/scale/
exclusion conditions together through MCP. No automatic contact optimizer or
production physics-mask validation system is claimed.
