# Batch 03D — fills, loop bridges and deliberate welding

2026-12-06. Four new entire articles and two complete revisits; all 36 unique
static figures inspected. Eighteen final finite mesh controls plus one isolated
reference-lifetime probe, and three final Cycles renders/comparison inspected.

Hole-aware triangle fill retained an opening; contextual face creation covered
it with overlapping faces. Bridge walls required explicit caps for the selected
solid. Grid Fill needed low-level input preparation. Weld centroid/attribute and
All/Connected controls exposed different policies. Custom-data allocation
invalidated cached BMVert references in the tested setup; creation order fixed
the initial probe error. No excluded render trials.

One concise card/metadata entry added. English details, pitfalls, checks and an
unimplemented builder proposal: `CLOSURE_READING.md`. Source/scene state and
evidence checks recorded separately. No production service or model-quality test.

Next: mesh cutting/dissolve/topology editing prerequisites. Arbitrary join/repair,
UV/custom-normal transfer, UI-only options and hollow construction remain pending.
