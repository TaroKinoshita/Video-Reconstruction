# Blender scene reconstruction comparison

The [whole-corpus evaluation plan](BLENDER_FULL_KNOWLEDGE_EVALUATION.md) defines complete coverage. This scene plan is its final integration exercise.

The [final scene brief](BLENDER_FINAL_SCENE_BRIEF.md) records the lighthouse blockout,
the integrated radio service hatch and the corresponding scoring weights.

## What to build

**Primary scene. A lighthouse maintenance room in overcast daylight.** Frame a worn painted cabinet with a shallow drawer, an unbranded checked canvas tool roll partly draped over its edge, and a glazed window looking onto layered rock and water. Include a small practical lamp with a readable shade. Give builders an original main reference image, an oblique reference, a simple floor plan and a few anchor dimensions. Prepare a common Blender file with blockout geometry, a matched camera, neutral starter lighting and named collections. Let both builders revise lighting and materials and refine the blockout. Fix the main camera and delivery resolution.

This image depends on several interacting choices. The canvas should rest on the cabinet and keep its pattern legible across folds. Wear should follow plausible contact points. The exterior should have visible depth through glazing. The room still needs to read as a coherent shot when those details compete for time.

**Second scene. A marine radio on a repair bench.** Provide a new original reference and a common blockout of an unbranded radio. Require a bent metal enclosure with real cut-through louvers, thermoplastic knobs, an inset meter under transparent cover, worn movable edges, and readable calibration markings. Frame it from three quarters and provide an oblique detail angle. The object provides an independent test of closures, openings, material wear, UVs and editable construction. Use a fresh layout, proportions and materials with no prior probe scene or finished asset in the starting file.

These shapes and surfaces give the full knowledge corpus multiple chances to help without requiring an arbitrary number of tool calls. Animation and rigging can be evaluated in a separate task, for example by asking both arms to reproduce a short camera move around the completed radio or a hinged access panel with measured pivots and contact timing. Choose that task only if motion is part of the production decision.

## Match the builders and the work

1. Prepare references, blockouts, scene criteria and scores before the builders see them. Record input hashes. Keep target source scenes, answer assets, expected retrieval terms and card IDs outside both builder contexts. Use English descriptions of visible outcomes.
2. Start a fresh session per build. Use the same model version, effort, Blender version, rendering engine, edit tools, time cap and render cap. Both arms can inspect local Blender state, run scripts, use built-in help and query actual results. Keep external lookup access identical. Only the assisted arm receives the full frozen knowledge MCP and its application guidance. Keep the research corpus, shell adapters, previous output and repo history inaccessible to the bare arm as inputs. Log this isolation.
3. Give both arms the same preflight on the starting file. Fix camera, resolution and grading view transform. Let both refine the lighting to match the reference, with final lighting recorded. Use 960 × 540 and the same sampling configuration. Allow up to four full renders per build, including the final frame, with the same low-resolution diagnostic allowance.
4. Require the editable blend, main PNG, prescribed auxiliary view and a short change log. Log total input and output tokens including retrieved context, elapsed time, queries and renders consumed. In assisted builds record rank, actual applied step, checker status and why a candidate was skipped or adapted.
5. First verify the harness with a disposable scene. Then use three independent pairs per evaluation scene for a total of twelve builds on one model. Vary arm order and use isolated output directories. Keep the scenes, corpus and scoring frozen during those pairs. Repeat the study independently when comparing another model. A candidate improvement during a frozen study belongs in the next revision.

This estimates the effect of the deployed knowledge access and application guidance together. If a positive result warrants attribution, run a later comparison that varies access to the cards and use of the application gate independently.

## Score the delivery

Ask two judges outside the builder sessions to score anonymous image pairs using the same references. Randomize left and right per pair. Collect a preference or tie and a brief visible reason before revealing the arms. Measure differences per paired build. Multiple judges on one pair provide multiple ratings of the same pair.

| Visual criterion | Weight | What to inspect |
|---|---:|---|
| Whole-frame fidelity | 35 | Framing within the fixed camera, silhouette, proportions, placement and visual hierarchy |
| Lighting and depth | 20 | Reference exposure, shadow and reflection behavior, separation of planes and exterior depth |
| Materials | 20 | Fabric band readability, surface roughness, plausible wear and undistorted markings |
| Contact and construction | 15 | Cloth contact, opening depth, bevel scale and evidence from the auxiliary view |
| Delivery-size artifacts | 10 | Clipping, visible interpenetration, distracting aliasing and unreadable reference details |

Use the same coordinator checks for both arms. Log cloth support and penetration, verified paths through louvers, UV distortion on designated visible surfaces, contrast of selected bands, and whether the file reopens with editable parts. Record each as pass, fail or needs inspection. Set thresholds from the reference and scene scale. Evaluate visibly meaningful failures even if a narrow checker passes. Do not rank a build by cards used or checker count.

Report all paired scores, wins, ties, losses, geometry failures and costs. Look for an assisted advantage on both scenes with an acceptable actual cost. A win in one material alongside a worse overall frame warrants targeted use. Six pairs support a pilot decision. Reserve other claims, including transfer to arbitrary scenes or motion, until measured.

## Prior evidence

The fan improved in the card-use retest, while the throw stayed near a tie. Model, preflight and usage protocol changed together in that comparison. Current unfamiliar-scene evidence tests retrieval, and the chair material study isolates a material intervention. The new comparison tests full-scene reconstruction quality under matched conditions. [Card-use retest](REPORT_KUSE_RETEST.md) · [Unfamiliar scene transfer](BLENDER_TRANSFER_2026-12-14.md) · [Chair material comparison](GPT_WOVEN_MATERIAL_VALIDATION_2026-12-14.md)
