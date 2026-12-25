# Point groups, order and attribute transfer into curves

Batch 07F, 2026-12-06 JST. Manual 5.2; Blender runtime 5.2.0 LTS.
Read five complete new articles: Points to Curves, Sort Elements, Sample Index,
Set Position, Mesh to Points. All seven supplied rasters inspected. No SVGs.
This file combines detailed findings, pitfalls and review questions; the concise
retrieval card is separate. Exact source/API/probe/summary/render hashes are in
the manifest. No new knowledge server or provider/model evaluation.

## The reusable contract

Use separate attributes for path membership, within-path order and persistent
sample identity. The tested source is six vertices without faces, interleaved as
IDs [102,200,100,202,101,201]. path_id is INT (17 or -3), path_order is FLOAT
(0,1,2), and sample_id is a separate INT. Two three-point paths occupy .8 m spans
with a .25 m middle rise, separated by .8 m. These are local diagnostic coordinates,
not botanical dimensions or a complete leaf/branch model.

Mesh to Points VERTICES -> Points to Curves, with path_id -> Curve Group ID and
path_order -> Weight, produced the intended two ordered paths. Custom attributes
followed their respective points. Source point positions remain editable through
the input Mesh/GN modifier; two splines are not two independent Blender Objects.
Use the existing output/realization policy when separate editable props are needed.

| Actual control | Observation |
|---|---|
| No Group ID/Weight | One six-point path crossed between the intended paths |
| Group ID only | Two paths, but orders [2,0,1] and [0,2,1] backtracked |
| Group ID + Weight | Two paths with [0,1,2] order each |
| Negative Weight | Reversed order [2,1,0] in each path |
| Equal explicit weights | Preserved original relative point order within each group |
| Permuted source, same group/order attributes | Same per-path sample sequence, different output spline numbering |
| Mesh passed directly to Points to Curves | Empty evaluated result; explicit point-cloud conversion mattered |
| Singleton group 99 | One-point spline retained, no extra edge; not a visible tube by itself |
| Sort by groups/weights, then no Curve Group ID | Still one path connecting both groups |
| Sort then explicit Curve Group ID | Correct two paths; sorting is not itself curve grouping |

The actual Group ID socket is INT; tests use finite positive/negative integer
values. Do not treat the article's informal “infinity” wording as a valid Python
infinity input contract. Group ID is membership, not output spline index. Ties
preserve relative source order in the tested cases; they do not supply a meaningful
geometric ordering when input order itself is unsuitable. Choose an intentional
growth/sequence attribute rather than assuming coordinate X sorts every path.

## Sort, identity and Sample Index

Sort Elements changes indices and supports point/edge/face/spline/instance domains.
The point-domain control sorted the fixture into contiguous ID groups; source
component/index order changed. Unselected-index retention, other domains, realized
instances and constant-field exceptions were read but not separately tested.

Sampling the original point cloud using the reordered geometry's Index returned
the wrong sample_id for five of six points. The existing propagated sample_id
remained correctly associated with its point. Sample Index is an index lookup,
not an ID lookup. Carry needed attributes through sorting, or construct an explicit
validated mapping; no general stable-ID lookup tool was implemented here.

Invalid constant Index=99 on the six-point source returned integer zero with Clamp
off. Clamp on returned the final source value 201 for every point. Neither behavior
is validation that the requested correspondence is meaningful. Confirm valid
indices/source topology instead of treating clamp/default values as success.
The source also documents mixed-component Point lookup priority Mesh -> Point
Cloud -> Curve, plus domain/data-type choices and Evaluate at Index for same-
geometry contexts. Mixed-component precedence and other data types/domains remain
documentation-only. Separate an intended source component when ambiguity matters.

## Position and built-in attribute boundaries

Set Position uses an implicit current Position by default. Position and Offset
fields evaluate from the same original input, not sequentially inside one node.
An explicitly linked constant anchor (0,0,.2) plus original Position as Offset
retained x/y and shifted all source z=.1 to z=.3 in the selected control. Instances'
origin behavior, Selection masks, general transforms and modifier stacks were read
but not tested. No implicit-default assignment workaround is assumed.

Points to Curves always generated open curves in these cases even though a cyclic
Boolean was stored on the point cloud. Setting Cyclic explicitly afterwards made
two closed triangles with six edges. Conversely, point-cloud radius values
.02/.03/.04 propagated into the curve radius reader. The source warns about curve
built-ins stored on points; do not broaden that into a claim that every shared
point/curve attribute is discarded. Actual shared radius propagation and closure
are checked separately. For the renders, Curve to Mesh Scale remained 1 and profile
radius was fixed .025 m; surviving radius attributes do not imply implicit scaling
of that node (see 07A). Curve-specific type/handle attributes remain untested here.

## Pitfalls and short review questions

| Failure | Check / repair |
|---|---|
| Paths cross between unrelated branches | Connect membership Group ID as well as ordering Weight |
| Correct groups but path backtracks | Use an intentional within-path order; inspect tied/default weights |
| Sorting appears correct but one curve links all groups | Sorting and curve grouping are separate operations |
| Colors/IDs shift after sort | Propagate attributes with points; Index is not persistent identity |
| Clamp returns data so lookup is assumed valid | Validate index range/correspondence; clamp returned a repeated wrong endpoint value |
| Mesh vertices produce no curve | Convert to a Point Cloud explicitly in the tested workflow |
| One-point path expected to render as tube | Require sufficient points/segments or model an intended point marker |
| Two paths assumed to be separate editable props | Distinguish splines from Objects; apply explicit prop/output boundaries |

- Are unrelated paths separate and ordered in the intended direction? If no,
  inspect Group ID and Weight independently. Three grouping/order renders checked.
- After reordering, do attributes still belong to the intended points? If no,
  inspect persistent IDs and source-index mapping. Numeric-only, no attribute render.
- Does the expected closure appear? If no, set/check cyclic state after assembly;
  the closure case was numeric-only, not a closed-surface certificate.

## Verification and proposed use

Fifteen numeric controls and three final Cycles CPU renders (four threads, 32 fixed
samples, seed 0, CPU OIDN, AgX, 480x400), one inspected triple comparison. All runs
succeeded; no trial renders discarded. Evaluated sweeps copied into independent
temporary Mesh Objects for presentation. They illustrate grouping/order failure,
not leaves, branch junctions, valid hollow tubes or plant reconstruction quality.

Original Scene, empty filepath, three Objects and Linear Rec.709 working space
preserved; no research data remained. No original save/open, downloaded assets,
external model sessions, commits or pushes. The plain-Claude comparison remains
paused. This batch consolidates details/pitfalls and publishes one concise card
instead of duplicating multiple reports/cards for the same mechanism.

Proposal (inference; not implemented): a procedural path record should carry
path_id, sample_id, order, local position and explicit output/closure policy.
Retrieve those conditions with a short construction recipe, then fetch dense node/
point evidence only for debugging. Actual leaf mesh, branching junctions, animated
identity, attributes from mixed sources, performance and a production path builder
or knowledge MCP service remain pending.
