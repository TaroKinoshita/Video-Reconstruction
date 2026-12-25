# Claude and Blender MCP verification

The local Blender and MCP integration passed a fresh scripted smoke test on Blender 5.2.0 LTS. The matched Claude trial is pending authentication. Claude Code 2.1.289 reported no active login and a minimal invocation returned an expired OAuth session error before model generation.

## English retrieval

The lookup probes used Blender 5.2.0 and Cycles scope. Corpus revision: `a0b808ebeb1fedce236b4f480e4c3cd15fcc173bc564af9585cd203ad262a3b1`.

| Query | Expected card | Rank |
|---|---|---:|
| weave not visible | woven_textile_appearance | 1 |
| gingham | woven_textile_appearance | 1 |
| woven throw looks like a plain sheet | woven_textile_appearance | 1 |
| tablecloth floats like a board | tablecloth_drape | 1 |
| green paint worn through on fan vent edges | painted_metal_edge_chips | 1 |
| through-cut motor vents | through_cut_motor_vents | 2 |
| texture pattern stretches on mesh | uv_mapped_surface | Outside top 5 |
| stretched UV texture coordinates | uv_mapped_surface | 1 |

These are targeted regression queries. The last two show that providing UV terminology can change retrieval for the same symptom. The fan vent query returned a stitching card first.

## Executed on Blender

The stdio smoke passed all 12 checks, including fetching a complete card, resolving a registered evidence reference, building three editable meshes, rendering with Cycles, saving and reopening, and returning the PNG as MCP image content. A detached launch expired before the first connection. Running the isolated pilot and smoke test in one process tree resolved the connection, and the owned pilot was stopped afterward. [Smoke report](../runs/knowledge_pilot/verification_2026_12_14/smoke_report.json) · [Render](../runs/knowledge_pilot/verification_2026_12_14/smoke.png)

A separate Blender background process ran the tablecloth checker against three synthetic meshes on the same closed table. It rejected the flat cloth for insufficient drop, accepted the cloth with a 0.27 m drop on each side, and rejected the draped mesh with three vertices inside the table. These fixtures verify the checker for the supplied shapes. [Checker output](../runs/knowledge_pilot/verification_2026_12_14/tablecloth_checks.json)

## Matched Claude trial

After signing in to Claude Code, use the existing pilot launch profiles and the matched-pair and blind-review protocol. Start with the chair-arm throw, since the prior trial left surface appearance unresolved and the current corpus adds a woven textile card. Use fresh sessions with the same model, effort, scene, camera, lights, and render cap. Record card discovery, the actual edit, the check result, blind scores, and cost for both arms. One pair is a development check; repeat before making a stability claim. [Retest protocol](CLAUDE_MCP_RETEST_2026-12-09.md) · [Prior card-use results](REPORT_KUSE_RETEST.md)
