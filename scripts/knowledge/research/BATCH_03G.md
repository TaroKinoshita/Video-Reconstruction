# Batch 03G — normals, sharpness, creases and application conditions

2026-12-06. Six new complete articles and one Editing Normals revisit; all
16 static figures. Fifteen initial cube controls plus one explicit-normal
follow-up, seven retained Cycles renders and comparison. No excluded render trials.

Key discrepancy: marked-Sharp queried normals changed, but Smooth/Sharp PNG RGB
were identical, even after explicit refresh. Flat faces and explicit face-corner
normals produced the intended flat-face appearance for the whole-cube control.
Cause remains unresolved. Edge Split broke welded topology; crease domains and
use_creases controlled geometry differently. Installed Smooth By Angle asset
was tested numerically only; loop-selection operators documentation-only.

One concise card/metadata entry added. Details, pitfalls, checks and a proposed
builder: NORMAL_POLICY_READING.md. The new APPLICATION_CONDITION_CHECKLIST.md
uses the measured/render discrepancy to refine the earlier retrieval/application
design. No search/server/harness or model evaluation was implemented.

Next: UV/seam/attribute propagation prerequisites for reusable editable surfaces;
advanced normals/selection and renderer-cause investigation remain pending.
