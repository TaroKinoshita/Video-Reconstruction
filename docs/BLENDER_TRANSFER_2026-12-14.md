# Applying Blender knowledge to unfamiliar scenes

## What Claude and GPT should do

1. Identify the visible failure at delivery size. Describe the affected object, material, support, and symptom in English. Split a complicated shot into individual faults.
2. Request `include_recipe` and optionally `include_workflow`. Check the candidate's assumptions. For example, a kiln grille can suggest through-cut geometry while the fan paint workflow requires a relevant housing. A scarf can use a woven shader independently of chair geometry.
3. If the response includes `transfer_check`, resolve the uncertainty before following a recipe. Check scale, texture coordinates, lighting, viewpoint, contact and material binding as relevant. Retry with a Blender term or inspect the corresponding manual entry. When the evidence does not fit, test a single reversible change on a copy. Mark unresolved checks explicitly.
4. Choose tolerances and inspection regions from the scene or reference. Save the current scene and final PNG together. Record the observed inputs, card revision, changed variable, checker result, alternate view and remaining uncertainty. Review exit code 2 requires further inspection. An empty plan supplies no evidence.
5. Promote a finding into a card only with its scope, evidence pointer, failure condition and concrete next action. Recompute the card hash, restart the server, and run `.venv/Scripts/python.exe -X utf8 scripts/knowledge/audit_delivery.py`.

## Retrieval scope

The [English routing vocabulary](../scripts/knowledge/research/symptom_routes.json) covers six techniques. Each rule requires a term from each of its groups. This heuristic can miss synonyms or misunderstand a negated symptom. It cannot determine whether a new asset actually meets a technique's prerequisites.

The six earlier paraphrases now ranked first on replay. Six new English probes combined the vocabulary with a station scarf, ferry couch, kiln grille, shipping container, surfboard decal and countertop runner. Each returned the intended candidate first over stdio. These six inputs are now regression cases alongside the previous sixteen. They test retrieval. They do not measure production quality or independent generalization.

## New checks and recorded failures

The [UV checker](CHECK_UV_STRETCH.md) detected stretched, collapsed and missing maps, passed a matching image aspect and returned review for missing geometry. The [contrast checker](CHECK_WOVEN_CONTRAST.md) passed adjacent chair bands at a fixture minimum of 25, failed two samples from the same band and returned review for an out-of-frame sample.

Both checkers also ran through the card-use tool on a copy of the saved chair. The selected display luma gap was 40.62. The evaluated throw exceeded the local UV ratio limit of 1.2 on 8,781 of 44,880 triangles. Disabling subdivision exposed 420 collapsed UV triangles. With both subdivision and thickness disabled, 313 of 5,400 triangles still exceeded the limit. Counts refer to different mesh populations. Preserve the source and inspect visible distorted regions before editing. A physical fold can stretch fabric, and the checker includes hidden surfaces.

The gate records the PNG hash for the contrast check and flags changed files. Confirm that the chosen PNG actually came from the saved scene. The two artifacts can be independently valid yet unrelated.

[Blender 5.2.0 measurements](../scripts/knowledge/research/evidence/transfer_checks_2026_12_14.json) · [Earlier review](BLENDER_KNOWLEDGE_REVIEW_2026-12-14.md)
