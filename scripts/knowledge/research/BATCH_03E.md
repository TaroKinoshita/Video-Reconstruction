# Batch 03E — cuts, dissolve and mesh-part ownership

Completed 2026-12-06 at bounded scope. Seven new entire articles, all 31 unique
raster figures. Fourteen BMesh/evaluated-modifier controls plus two actual
Separate operator cases; two final Cycles renders/comparison inspected.

Open and capped cube cuts returned the same volume scalar despite different
closure. Dissolve respected material boundaries only with the selected delimiter;
nonplanar quad diagonals changed sampled surface height. Split/Separate and
Loose/Material grouping produced different ownership. Explicit edit_object
context fixed an initial Separate poll error; all temporary data cleaned up.
No failed or excluded render trials.

One concise card/metadata record added; English details, pitfalls, checks and
unimplemented mechanism proposal in `CUTS_READING.md`. Interactive Knife and
advanced caps/attributes remain documentation-only; no production retrieval or
model-quality evaluation was run.

Next: mesh subdivision/loop-cut and edge-flow prerequisites, reserving additional
cut/simplification variants for concrete reconstruction failures.
