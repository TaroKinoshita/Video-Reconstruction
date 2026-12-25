# Resume after the F32 Claude comparison

F33 reviewed 18 offline Blender 5.2 entries in English. Three were in the
fixed priority denominator: the Cloth index, Cloth Settings and Geometry
Nodes Array. Fifteen Soft Body entries were supplementary. Seventeen distinct
figures were inspected. The two Soft Body interior spring SVGs and external
media remain pending. The notes preserve the distinction between Soft Body
Goal weights and the Cloth Pin Group. Array prepares an assembly comparison:
verify count and orientation with randomization disabled before evaluating
whether parts still read at the target camera distance.
[Per-page notes](feedback_33_readings.json)

## What changed after Claude's report

The shared-parts Phase 4 trials favored the tablecloth technique in the still
life (34.0 vs 26.3). The F32 room and desk-machine trials favored the bare
builder. The film comparison included one exposure/fill application and an
assisted scene with no card applied. Builder variance and unequal small samples
limit attribution. The trials used a frozen version of the same knowledge core
via a shell adapter. Keep render quality, successful card application and
retrieval accuracy as separate measurements.
[Claude comparison](../../../docs/REPORT_TO_GPT_2026-12-08.md)

BlenderGym documents model difficulty on Blender editing tasks. The 3DCodeBench
preprint reports gains from iterative execution feedback and visual refinement
on its procedural modeling benchmark. These results motivate short
build-render-check loops here. The expected benefit of each individual
reconstruction card still needs a controlled Claude probe.
[BlenderGym](https://arxiv.org/abs/2504.01786) ·
[3DCodeBench](https://arxiv.org/html/2606.01057v1)

## Armrest throw evidence

Three matched Cycles CPU renders use the same camera, materials, dimensions,
exposure and resolution (640 × 480). Frame 1 is the flat baseline. At frame 72,
the disabled case visibly emerges below the arm. With Collision enabled after
the arm bevel, the fabric bends over the outer radius with a continuous
silhouette. The measured central test volume contains 239 cloth vertices
without contact and zero with contact. Both frame-72 cases have zero measured
pin drift. The collision-enabled mesh reopened with its exact base positions
and finishing modifier types. The central test volume is a proxy for
penetration in one region. The fixture does not establish global clearance,
repeatability across cloth presets or a blind preference gain.
[Flat](../../../runs/knowledge_pilot/feedback_33/flat.png) ·
[No collision](../../../runs/knowledge_pilot/feedback_33/no_collision.png) ·
[With collision](../../../runs/knowledge_pilot/feedback_33/contact.png) ·
[Editable scene](../../../runs/knowledge_pilot/feedback_33/armrest_throw.blend)

## English retrieval

Pass `scope.lighting_setup` explicitly when known, using `window_daylight`,
`outdoor_daylight`, `studio_key_fill`, or `practical_only`. Omit it or use `unknown` to retain
normal ranking. Scene-specific daylight cards are excluded from conflicting
searches and workflow expansions. Direct lookup keeps the card available for
audit and reports that its lighting requires separate verification.
Generic lighting mechanisms retain their own conditions. This change adds no
studio or practical-only technique evidence. The shell adapter accepts
`--lighting-setup=studio_key_fill`, and the three existing tools retain their
required parameters and the three-ID limit.
[MCP tool schema](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2025-11-25/server/tools.mdx)

The F32 snapshot returned a transparency card first for the symptom
`tablecloth looks like a flat sheet`. Added that English phrase to the
existing `tablecloth_drape` search metadata. The F33 smoke verifies retrieval of
both the tablecloth recipe and the armrest recipe by their distinct symptoms.
[F33 MCP delivery check](evidence/feedback_33_delivery.json)

Use the frozen snapshot during paired evaluations. JSON publication now uses a
same-directory atomic replace. A reader starting during publication ignores
staged source notes until they appear in the ledger. A running server holds its
knowledge index from startup. For a test with reproducible inputs, pin the
entire research tree and run the paired trials against that copy.

Next technique comparisons are named and countable assemblies (a fan cage
first) and pinned or gathered cloth. Continue full reading from the fixed
priority list, using linked supplementary pages when a technique needs them.
The [F34 checkpoint](FEEDBACK_34_READING.md) updates this order using the
expanded Claude probes.
